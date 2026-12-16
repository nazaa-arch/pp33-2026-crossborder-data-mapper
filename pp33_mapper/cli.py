"""Command-line interface for PP 33/2026 Cross-Border Data & Processor Mapper."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Sequence

from .compliance import (
    ENFORCEMENT_DEADLINE,
    default_manifest_template,
    evaluate_compliance,
    load_manifest,
)
from .registry import list_providers
from .reporter import format_csv, format_json, format_markdown, format_table
from .scanner import scan_directory


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _cmd_scan(args: argparse.Namespace) -> int:
    scan_result = scan_directory(args.path)
    manifest, loaded = load_manifest(args.manifest)
    ref_date = _parse_date(args.date)
    report = evaluate_compliance(
        scan_result,
        manifest=manifest,
        manifest_loaded=loaded,
        reference_date=ref_date,
    )

    fmt = args.format
    if fmt == "json":
        rendered = format_json(report)
    elif fmt == "markdown":
        rendered = format_markdown(report)
    elif fmt == "csv":
        rendered = format_csv(report)
    else:
        rendered = format_table(report)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print(f"Report written to {out_path}")
    else:
        print(rendered)

    if args.fail_on_critical and report.overall_status == "critical_gap":
        return 2
    if args.min_score is not None and report.readiness_score < args.min_score:
        return 3
    return 0


def _cmd_init_manifest(args: argparse.Namespace) -> int:
    scan_result = scan_directory(args.path) if args.path else None
    template = default_manifest_template(scan_result)
    out_path = Path(args.output)
    if out_path.exists() and not args.force:
        print(f"Error: {out_path} already exists (use --force to overwrite).", file=sys.stderr)
        return 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(template, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Starter PP 33/2026 manifest written to {out_path}")
    return 0


def _cmd_list_providers(args: argparse.Namespace) -> int:
    providers = list_providers()
    if args.json:
        print(json.dumps([p.to_dict() for p in providers], indent=2))
        return 0

    for p in providers:
        cb = "CROSS-BORDER" if p.is_cross_border else "DOMESTIC"
        print(f"{p.id:15} | {p.name:28} | {p.primary_jurisdiction:6} | {cb:12} | risk={p.default_risk}")
    return 0


def _cmd_check_deadline(args: argparse.Namespace) -> int:
    ref = _parse_date(args.date) or date.today()
    days = (ENFORCEMENT_DEADLINE - ref).days
    if days >= 0:
        print(f"PP 33/2026 enforcement deadline: {ENFORCEMENT_DEADLINE.isoformat()} ({days} days remaining from {ref.isoformat()})")
    else:
        print(f"PP 33/2026 enforcement deadline: {ENFORCEMENT_DEADLINE.isoformat()} ({abs(days)} days elapsed since {ref.isoformat()})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pp33_mapper",
        description="PP 33/2026 Cross-Border Data & Processor Mapper for LLM/API endpoints.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    scan_p = sub.add_parser("scan", help="Scan a codebase for third-party LLM/API endpoints and evaluate PP 33/2026 readiness.")
    scan_p.add_argument("path", help="Directory or file path to scan.")
    scan_p.add_argument("--manifest", "-m", help="Optional path to pp33.manifest.json governance file.")
    scan_p.add_argument("--format", "-f", choices=["table", "json", "markdown", "csv"], default="table", help="Output format.")
    scan_p.add_argument("--output", "-o", help="Write report to a file instead of stdout.")
    scan_p.add_argument("--date", help="Reference date (YYYY-MM-DD) for 16 Jan 2027 deadline calculation.")
    scan_p.add_argument("--fail-on-critical", action="store_true", help="Exit with code 2 if overall status is critical_gap.")
    scan_p.add_argument("--min-score", type=int, default=None, help="Exit with code 3 if readiness score is below threshold.")
    scan_p.set_defaults(func=_cmd_scan)

    init_p = sub.add_parser("init-manifest", help="Generate a starter pp33.manifest.json pre-populated from a scan.")
    init_p.add_argument("--path", "-p", help="Optional codebase path to pre-populate detected processors.")
    init_p.add_argument("--output", "-o", default="pp33.manifest.json", help="Output manifest file path.")
    init_p.add_argument("--force", action="store_true", help="Overwrite existing manifest file.")
    init_p.set_defaults(func=_cmd_init_manifest)

    list_p = sub.add_parser("list-providers", help="List all built-in third-party LLM/API processor profiles.")
    list_p.add_argument("--json", action="store_true", help="Print provider registry as JSON.")
    list_p.set_defaults(func=_cmd_list_providers)

    dead_p = sub.add_parser("check-deadline", help="Show days remaining until PP 33/2026 enforcement (2027-01-16).")
    dead_p.add_argument("--date", help="Reference date (YYYY-MM-DD).")
    dead_p.set_defaults(func=_cmd_check_deadline)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
