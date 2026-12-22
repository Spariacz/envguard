import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from envguard.cli import main, parse_env_file


class RegressionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.example = Path(directory.name, ".env.example")
        self.env = Path(directory.name, ".env")
        self.example.write_text("A=", encoding="utf-8")
        self.env.write_text("A=value", encoding="utf-8")

    def cli(self, expected, *args):
        output = io.StringIO()
        argv = ["envguard", "--env", str(self.env), "--example", str(self.example), *args]
        with patch("sys.argv", argv), redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(main(), expected, output.getvalue())
        result = output.getvalue()
        self.assertEqual("[OK]" in result, expected == 0, result)
        return result

    def test_bom_export_and_comments(self):
        self.env.write_text("\ufeffexport\tA=abc#def # note", encoding="utf-8")
        self.assertEqual(parse_env_file(self.env), {"A": "abc#def"})
        self.cli(0)

    def test_multiline_and_escaped_quote(self):
        self.env.write_text('A="a\\"#b\nc=d" # note', encoding="utf-8")
        self.assertEqual(parse_env_file(self.env), {"A": 'a\\"#b\nc=d'})

    def test_empty_with_comment(self):
        for value in [" # note", '"" # note', "''# note"]:
            with self.subTest(value=value):
                self.env.write_text("A=" + value, encoding="utf-8")
                self.cli(1)
                self.cli(0, "--allow-empty")

    def test_syntax_errors(self):
        for line in ["BROKEN", "A=2", "=no", "BAD NAME=no", 'B="oops', "B='x'y"]:
            with self.subTest(line=line):
                self.env.write_text("A=ok\n" + line, encoding="utf-8")
                self.assertIn(":2", self.cli(1, "--allow-empty"))

    def test_extra_key(self):
        self.env.write_text("A=ok\nB=other", encoding="utf-8")
        self.assertIn("Undocumented", self.cli(1))

    def test_invalid_reference(self):
        self.example.write_text("broken", encoding="utf-8")
        self.cli(1)
        self.cli(1, "--scan-example")

    def test_invalid_encoding(self):
        self.example.write_bytes(b"\xff")
        self.assertIn("UTF-8", self.cli(1, "--scan-example"))
        self.cli(1)

    def test_missing_and_directory(self):
        self.example.unlink()
        self.cli(1)
        self.cli(1, "--scan-example")
        self.example.mkdir()
        self.cli(1)
        self.cli(1, "--scan-example")

    def test_read_failure(self):
        with patch.object(Path, "read_text", side_effect=PermissionError(13, "Denied")):
            self.assertIn("Denied", self.cli(1, "--scan-example"))

    def test_scan_without_target(self):
        self.env.unlink()
        self.example.write_text("A=your_key_here\n# nothing", encoding="utf-8")
        self.cli(0, "--scan-example")

    def test_raw_scan_and_redaction(self):
        for token in [
            "sk-proj-" + "x_" * 24,
            "sk_live_" + "Z" * 24,
            "rk_test_" + "Z" * 24,
            "ghp_" + "a" * 36,
            "github_pat_" + "a" * 82,
            "AKIA" + "Z" * 16,
            "-----BEGIN OPENSSH PRIVATE KEY-----",
        ]:
            for template in ["# A={}", "A={}\nA=", "BROKEN {}", "A={}"]:
                with self.subTest(prefix=token[:4], template=template):
                    self.example.write_text(template.format(token), encoding="utf-8")
                    result = self.cli(1, "--scan-example")
                    self.assertIn("[SECURITY]", result)
                    self.assertIn(":1", result)
                    self.assertNotIn(token, result)
