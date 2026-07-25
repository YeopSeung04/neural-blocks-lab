#!/usr/bin/env python3
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from lms_interop import check_identity_provider


class LmsInteropTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/jwks":
                    payload = {
                        "keys": [
                            {
                                "kty": "RSA",
                                "kid": "canvas-key",
                                "n": "test-modulus",
                                "e": "AQAB",
                            }
                        ]
                    }
                    self.send_json(200, payload)
                    return
                if self.path == "/empty-jwks":
                    self.send_json(200, {"keys": []})
                    return
                if self.path == "/.well-known/openid-configuration":
                    port = self.server.server_address[1]
                    self.send_json(
                        200,
                        {"issuer": f"http://127.0.0.1:{port}"},
                    )
                    return
                self.send_json(404, {"error": "not_found"})

            def send_json(self, status, payload):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format_string, *args):
                return

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(
            target=cls.server.serve_forever,
            daemon=True,
        )
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def provider(self, jwks_path="/jwks"):
        port = self.server.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        return {
            "id": "provider_canvas",
            "kind": "lti",
            "name": "Canvas LMS",
            "issuer": base_url,
            "client_id": "canvas-client",
            "authorization_endpoint": f"{base_url}/authorize",
            "token_endpoint": f"{base_url}/token",
            "jwks_uri": f"{base_url}{jwks_path}",
            "client_secret_env": "NBL_CANVAS_TEST_SECRET",
            "service_token_auth_method": "client_secret_basic",
            "private_key_env": None,
            "private_key_kid": None,
        }

    def test_canvas_provider_readiness_and_tool_urls(self):
        with patch.dict(
            os.environ,
            {"NBL_CANVAS_TEST_SECRET": "canvas-secret"},
            clear=False,
        ):
            report = check_identity_provider(
                self.provider(),
                "https://neural.example.edu",
            )
        self.assertTrue(report["ready"])
        self.assertEqual(report["platform"], "Canvas")
        self.assertEqual(
            report["toolConfiguration"]["launchRedirectUri"],
            "https://neural.example.edu/api/auth/lti/launch",
        )
        self.assertIn(
            "JWKS fetch",
            {item["name"] for item in report["checks"]},
        )

    def test_empty_jwks_marks_provider_not_ready(self):
        with patch.dict(
            os.environ,
            {"NBL_CANVAS_TEST_SECRET": "canvas-secret"},
            clear=False,
        ):
            report = check_identity_provider(
                self.provider("/empty-jwks"),
                "https://neural.example.edu",
            )
        self.assertFalse(report["ready"])
        failed = {
            item["name"]
            for item in report["checks"]
            if item["status"] == "fail"
        }
        self.assertIn("JWKS fetch", failed)


if __name__ == "__main__":
    unittest.main()
