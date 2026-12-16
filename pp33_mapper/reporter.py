"""Output formatters (JSON, Markdown, CSV, and terminal table) for PP 33/2026 reports."""

from __future__ import annotations

import csv
import io
import json

from .compliance import ComplianceReport


def format_json(report: ComplianceReport) -> str:
    """Serialize ComplianceReport as formatted JSON."""
    return json.dumps(report.to_dict(), indent=2, ensure_ascii=False)


def format_csv(report: ComplianceReport) -> str:
    """Serialize detected processor inventory as CSV for ROPA / audit spreadsheets."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "provider_id",
            "provider_name",
            "category",
            "jurisdiction",
            "is_cross_border",
            "highest_risk",
            "occurrences",
            "transfer_basis",
            "dpa_signed",
            "no_training_verified",
            "pii_signals",
            "redaction_detected",
            "files",
            "recommended_alternative",
        ]
    )
    for proc in report.processor_summary:
        writer.writerow(
            [
                proc["provider_id"],
                proc["provider_name"],
                proc["category"],
                proc["jurisdiction"],
                proc["is_cross_border"],
                proc["highest_risk"],
                proc["occurrences"],
                proc["transfer_basis"],
                proc["dpa_signed"],
                proc["no_training_verified"],
                ";".join(proc["pii_signals"]),
                proc["redaction_detected"],
                ";".join(proc["files"]),
                proc["recommended_alternative"],
            ]
        )
    return buffer.getvalue()


def format_markdown(report: ComplianceReport) -> str:
    """Generate a human-readable PP 33/2026 Markdown compliance & ROPA report."""
    deadline_note = (
        f"{report.days_until_deadline} days remaining until {report.enforcement_deadline}"
        if report.days_until_deadline >= 0
        else f"{abs(report.days_until_deadline)} days past enforcement date ({report.enforcement_deadline})"
    )
    lines: list[str] = [
        "# PP 33/2026 Cross-Border Data & Processor Compliance Report",
        "",
        f"- **Target Path:** `{report.scan.target_path}`",
        f"- **Files Scanned:** {report.scan.files_scanned}",
        f"- **Reference Date:** {report.reference_date} ({deadline_note})",
        f"- **Readiness Score:** **{report.readiness_score}/100** (`{report.overall_status}`)",
        f"- **Manifest Loaded:** {'Yes' if report.manifest_loaded else 'No (code-only scan)'}",
        "",
        "## 1. Cross-Border Processor Map",
        "",
    ]

    if not report.processor_summary:
        lines.append("No third-party LLM/API processors detected.")
    else:
        lines.extend(
            [
                "| Processor | Jurisdiction | Cross-Border | Risk | Transfer Basis | DPA | Files |",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for p in report.processor_summary:
            cb = "Yes" if p["is_cross_border"] else "No (Domestic)"
            dpa = "Signed" if p["dpa_signed"] else "Missing"
            files = ", ".join(f"`{f}`" for f in p["files"][:3])
            if len(p["files"]) > 3:
                files += f" (+{len(p['files']) - 3})"
            lines.append(
                f"| {p['provider_name']} | {p['jurisdiction']} | {cb} | {p['highest_risk'].upper()} | "
                f"{p['transfer_basis']} | {dpa} | {files} |"
            )

    lines.extend(["", "## 2. 8-Point PP 33/2026 Obligation Checklist", ""])
    for ob in report.obligations:
        badge = {"pass": "PASS", "warning": "WARN", "fail": "FAIL"}.get(ob.status, ob.status.upper())
        lines.extend(
            [
                f"### [{badge}] {ob.number}. {ob.title_id}",
                f"*{ob.title_en}* — Score: **{ob.score}/{ob.max_score}**",
                f"- **Finding:** {ob.summary}",
                f"- **Remediation:** {ob.remediation}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def format_table(report: ComplianceReport) -> str:
    """Format a compact terminal summary using ASCII/UTF-8 text."""
    lines: list[str] = [
        "=" * 78,
        "PP 33/2026 CROSS-BORDER DATA & PROCESSOR MAPPER",
        "=" * 78,
        f"Target          : {report.scan.target_path}",
        f"Files Scanned   : {report.scan.files_scanned}",
        f"Deadline        : {report.enforcement_deadline} ({report.days_until_deadline} days from {report.reference_date})",
        f"Readiness Score : {report.readiness_score}/100 [{report.overall_status.upper()}]",
        f"PII Signals     : {', '.join(report.scan.pii_signals_in_codebase) or 'None detected'}",
        f"PII Redaction   : {'Detected' if report.scan.redaction_mechanisms_found else 'Not detected'}",
        "-" * 78,
        "DETECTED PROCESSORS:",
    ]

    if not report.processor_summary:
        lines.append("  (none)")
    else:
        for p in report.processor_summary:
            cb_tag = "CROSS-BORDER" if p["is_cross_border"] else "DOMESTIC"
            lines.append(
                f"  - {p['provider_name']} [{p['jurisdiction']} | {cb_tag} | risk={p['highest_risk'].upper()} | "
                f"hits={p['occurrences']} | basis={p['transfer_basis']}]"
            )
            lines.append(f"    Files: {', '.join(p['files'])}")
            lines.append(f"    Mitigation: {p['recommended_alternative']}")

    lines.extend(["-" * 78, "8-POINT PP 33/2026 OBLIGATIONS:"])
    for ob in report.obligations:
        tag = {"pass": "PASS", "warning": "WARN", "fail": "FAIL"}.get(ob.status, ob.status.upper())
        lines.append(f"  [{tag:4}] {ob.number}. {ob.title_id} ({ob.score}/{ob.max_score})")
        lines.append(f"         {ob.summary}")
        if ob.status != "pass":
            lines.append(f"         -> Action: {ob.remediation}")

    lines.append("=" * 78)
    return "\n".join(lines)
