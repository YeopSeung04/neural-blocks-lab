#!/usr/bin/env python3
import json
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

from job_worker import WorkerState, start_health_server


class WorkerHealthTest(unittest.TestCase):
    def setUp(self):
        self.state = WorkerState()
        self.server = start_health_server(
            self.state,
            port=0,
            host="127.0.0.1",
        )
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, path):
        with urlopen(self.base_url + path, timeout=2) as response:
            return response.status, json.loads(response.read())

    def test_health_and_readiness_state(self):
        status, health = self.request("/healthz")
        self.assertEqual(status, 200)
        self.assertFalse(health["initialized"])

        with self.assertRaises(HTTPError) as unavailable:
            self.request("/readyz")
        self.assertEqual(unavailable.exception.code, 503)

        self.state.mark_ready(2)
        status, ready = self.request("/readyz")
        self.assertEqual(status, 200)
        self.assertEqual(ready["status"], "ready")
        self.assertEqual(ready["recovered"], 2)

        for _ in range(5):
            self.state.mark_error(ConnectionError("temporary"))
        with self.assertRaises(HTTPError) as degraded:
            self.request("/readyz")
        self.assertEqual(degraded.exception.code, 503)

        self.state.mark_job({
            "id": "job_test",
            "status": "succeeded",
        })
        status, recovered = self.request("/readyz")
        self.assertEqual(status, 200)
        self.assertEqual(recovered["lastJobId"], "job_test")


if __name__ == "__main__":
    unittest.main()
