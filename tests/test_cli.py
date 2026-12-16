"""Tests for the pp33_mapper CLI entrypoint."""

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from pp33_mapper.cli import main


class TestCLI(unittest.TestCase):
    def test_cli_scan_json_and_fail_on_critical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sample = root / "app.py"
            sample.write_text("OPENAI_API_KEY='x'\n", encoding="utf-8")
            out_file = root / "report.json"

            buf = StringIO()
            with redirect_stdout(buf):
                code = main(["scan", str(root), "--format", "json", "--output", str(out_file), "--date", "2026-12-17"])
            self.assertEqual(code, 0)
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data["days_until_deadline"], 30)

            with redirect_stdout(StringIO()):
                fail_code = main(["scan", str(root), "--fail-on-critical"])
            self.assertEqual(fail_code, 2)

    def test_cli_init_manifest_and_list_providers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("import groq\n", encoding="utf-8")
            manifest_path = root / "pp33.manifest.json"

            with redirect_stdout(StringIO()):
                code = main(["init-manifest", "--path", str(root), "--output", str(manifest_path)])
            self.assertEqual(code, 0)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertIn("groq", manifest["processors"])

            buf = StringIO()
            with redirect_stdout(buf):
                list_code = main(["list-providers", "--json"])
            self.assertEqual(list_code, 0)
            providers = json.loads(buf.getvalue())
            self.assertGreaterEqual(len(providers), 15)

    def test_cli_check_deadline(self) -> None:
        buf = StringIO()
        with redirect_stdout(buf):
            code = main(["check-deadline", "--date", "2027-01-01"])
        self.assertEqual(code, 0)
        self.assertIn("15 days remaining", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
