"""Tests for PP 33/2026 8-point compliance evaluation and reporting."""

import csv
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from pp33_mapper.compliance import (
    ENFORCEMENT_DEADLINE,
    PP33_OBLIGATIONS,
    default_manifest_template,
    evaluate_compliance,
)
from pp33_mapper.reporter import format_csv, format_json, format_markdown, format_table
from pp33_mapper.scanner import scan_directory


class TestCompliance(unittest.TestCase):
    def test_eight_obligations_defined(self) -> None:
        self.assertEqual(len(PP33_OBLIGATIONS), 8)
        self.assertEqual(sum(o.weight for o in PP33_OBLIGATIONS), 100)

    def test_code_only_scan_flags_critical_gaps_and_deadline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "service.py").write_text(
                "from openai import OpenAI\n"
                "def handle(nik):\n"
                "    return nik\n",
                encoding="utf-8",
            )
            scan = scan_directory(root)
            report = evaluate_compliance(scan, reference_date=date(2026, 12, 17))
            self.assertEqual(report.enforcement_deadline, ENFORCEMENT_DEADLINE.isoformat())
            self.assertEqual(report.days_until_deadline, 30)
            self.assertEqual(report.overall_status, "critical_gap")
            self.assertLess(report.readiness_score, 50)
            self.assertEqual(len(report.obligations), 8)

    def test_full_manifest_achieves_compliant_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "service.py").write_text(
                "from openai import OpenAI\n"
                "def handle(prompt):\n"
                "    return prompt\n",
                encoding="utf-8",
            )
            scan = scan_directory(root)
            manifest = default_manifest_template(scan)
            manifest["dpo"]["appointed"] = True
            manifest["dpo"]["email"] = "dpo@company.co.id"
            manifest["lawful_basis_documented"] = True
            manifest["explicit_consent_for_cross_border"] = True
            manifest["dpia_completed"] = True
            manifest["breach_notification_runbook_72h"] = True
            manifest["data_subject_deletion_supported"] = True
            manifest["processors"]["openai"]["dpa_signed"] = True
            manifest["processors"]["openai"]["no_training_verified"] = True
            manifest["processors"]["openai"]["transfer_basis"] = "scc"

            report = evaluate_compliance(
                scan,
                manifest=manifest,
                manifest_loaded=True,
                reference_date=date(2026, 12, 17),
            )
            self.assertEqual(report.readiness_score, 100)
            self.assertEqual(report.overall_status, "compliant")
            self.assertTrue(all(o.status == "pass" for o in report.obligations))

    def test_reporters_produce_valid_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bot.py").write_text("import anthropic\n", encoding="utf-8")
            scan = scan_directory(root)
            report = evaluate_compliance(scan, reference_date=date(2026, 12, 17))

            parsed_json = json.loads(format_json(report))
            self.assertEqual(parsed_json["days_until_deadline"], 30)
            self.assertEqual(len(parsed_json["obligations"]), 8)

            md = format_markdown(report)
            self.assertIn("PP 33/2026 Cross-Border Data & Processor Compliance Report", md)
            self.assertIn("Anthropic Claude API", md)

            csv_text = format_csv(report)
            rows = list(csv.reader(io.StringIO(csv_text)))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[1][0], "anthropic")

            table = format_table(report)
            self.assertIn("DETECTED PROCESSORS", table)
            self.assertIn("8-POINT PP 33/2026 OBLIGATIONS", table)


if __name__ == "__main__":
    unittest.main()
