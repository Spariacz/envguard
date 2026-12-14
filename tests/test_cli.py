import tempfile
import unittest
from pathlib import Path

from envguard.cli import check_secrets, parse_env_file, validate_env


class TestEnvGuard(unittest.TestCase):
    def test_valid_env_matches_example(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            env_file = tmp / ".env"
            example_file = tmp / ".env.example"

            example_file.write_text("API_KEY=\nDB_PORT=5432\n", encoding="utf-8")
            env_file.write_text("API_KEY=my_secret_value\nDB_PORT=5432\n", encoding="utf-8")

            valid, errors = validate_env(env_file, example_file)
            self.assertTrue(valid)
            self.assertEqual(errors, [])

    def test_missing_and_empty_variables(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            env_file = tmp / ".env"
            example_file = tmp / ".env.example"

            example_file.write_text("API_KEY=\nDB_URL=\n", encoding="utf-8")
            env_file.write_text("API_KEY=\n", encoding="utf-8")

            valid, errors = validate_env(env_file, example_file)
            self.assertFalse(valid)
            self.assertEqual(len(errors), 2)

    def test_secret_detection(self):
        vars_dict = {
            "OPENAI_API_KEY": "sk-1234567890abcdefghijklmnop",
            "SAFE_VAR": "localhost",
        }
        findings = check_secrets(vars_dict)
        self.assertEqual(len(findings), 1)
        self.assertIn("OPENAI_API_KEY", findings[0])


if __name__ == "__main__":
    unittest.main()
