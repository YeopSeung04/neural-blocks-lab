#!/usr/bin/env python3
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from config_secrets import (
    SecretConfigurationError,
    config_value,
    local_fernet_key,
)


class ConfigSecretsTest(unittest.TestCase):
    def test_direct_value_precedes_file_and_file_fallback_works(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            secret_file = Path(temp_dir) / "secret.txt"
            secret_file.write_text("from-file\n", encoding="utf-8")
            with patch.dict(
                os.environ,
                {
                    "NBL_TEST_SECRET": "from-env",
                    "NBL_TEST_SECRET_FILE": str(secret_file),
                },
                clear=False,
            ):
                self.assertEqual(
                    config_value("NBL_TEST_SECRET"),
                    "from-env",
                )
            with patch.dict(
                os.environ,
                {"NBL_TEST_SECRET_FILE": str(secret_file)},
                clear=False,
            ):
                os.environ.pop("NBL_TEST_SECRET", None)
                self.assertEqual(
                    config_value("NBL_TEST_SECRET"),
                    "from-file",
                )

    def test_missing_secret_file_fails_without_exposing_path(self):
        with patch.dict(
            os.environ,
            {"NBL_MISSING_SECRET_FILE": "/missing/private/secret"},
            clear=False,
        ):
            with self.assertRaises(SecretConfigurationError) as error:
                config_value("NBL_MISSING_SECRET")
        self.assertNotIn("/missing/private/secret", str(error.exception))

    def test_local_fernet_key_is_persistent(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            key_path = Path(temp_dir) / "mfa.key"
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop("NBL_LOCAL_KEY", None)
                os.environ.pop("NBL_LOCAL_KEY_FILE", None)
                first = local_fernet_key("NBL_LOCAL_KEY", key_path)
                second = local_fernet_key("NBL_LOCAL_KEY", key_path)
            self.assertEqual(first, second)
            self.assertEqual(key_path.read_text(encoding="ascii").strip(), first)


if __name__ == "__main__":
    unittest.main()
