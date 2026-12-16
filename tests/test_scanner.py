"""Tests for source-code and config scanning."""

import tempfile
import unittest
from pathlib import Path

from pp33_mapper.scanner import scan_directory


class TestScanner(unittest.TestCase):
    def test_scans_endpoints_sdks_env_and_pii_signals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text(
                "from openai import OpenAI\n"
                "URL = 'https://api.anthropic.com/v1/messages'\n"
                "def run(nik, email):\n"
                "    return nik, email\n",
                encoding="utf-8",
            )
            (root / ".env").write_text("DEEPSEEK_API_KEY=demo\n", encoding="utf-8")

            # Ignored directories must not be scanned
            ignored = root / "node_modules" / "pkg"
            ignored.mkdir(parents=True)
            (ignored / "index.js").write_text("GROQ_API_KEY=ignored\n", encoding="utf-8")

            result = scan_directory(root)
            self.assertEqual(result.files_scanned, 2)
            self.assertIn("openai", result.unique_processors)
            self.assertIn("anthropic", result.unique_processors)
            self.assertIn("deepseek", result.unique_processors)
            self.assertNotIn("groq", result.unique_processors)

            self.assertIn("nik_ktp", result.pii_signals_in_codebase)
            self.assertIn("email", result.pii_signals_in_codebase)
            self.assertFalse(result.redaction_mechanisms_found)

            openai_finding = next(f for f in result.findings if f.provider_id == "openai")
            # Cross-border + PII without redaction escalates high -> critical
            self.assertEqual(openai_finding.risk_level, "critical")

    def test_redaction_mitigates_risk_escalation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "safe_client.py").write_text(
                "from openai import OpenAI\n"
                "def call(nik):\n"
                "    clean = mask_pii(nik)\n"
                "    return clean\n",
                encoding="utf-8",
            )
            result = scan_directory(root)
            self.assertTrue(result.redaction_mechanisms_found)
            finding = result.findings[0]
            self.assertTrue(finding.redaction_detected)
            self.assertEqual(finding.risk_level, "medium")

    def test_detects_uncatalogued_external_ai_endpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "client.ts").write_text(
                "const endpoint = 'https://inference.vendor-llm.example.io/v1/chat';\n",
                encoding="utf-8",
            )
            result = scan_directory(root)
            self.assertEqual(len(result.findings), 1)
            self.assertTrue(result.findings[0].provider_id.startswith("custom:"))
            self.assertEqual(result.findings[0].jurisdiction, "UNKNOWN")

    def test_domestic_ollama_stays_low_risk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "local.py").write_text(
                "import ollama\n"
                "OLLAMA_HOST = 'http://127.0.0.1:11434'\n",
                encoding="utf-8",
            )
            result = scan_directory(root)
            self.assertEqual(result.cross_border_processors, [])
            self.assertTrue(all(f.risk_level == "low" for f in result.findings))

    def test_missing_target_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            scan_directory("/nonexistent/path/for/pp33")


if __name__ == "__main__":
    unittest.main()
