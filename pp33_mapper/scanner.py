"""Static source-code and configuration scanner for cross-border API/LLM endpoints."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .registry import PROVIDER_REGISTRY, ProviderProfile

SCANNABLE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".go",
        ".java",
        ".rb",
        ".php",
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".env",
        ".example",
        ".ini",
        ".cfg",
    }
)

IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        "__pycache__",
        "node_modules",
        ".next",
        ".venv",
        "venv",
        "dist",
        "build",
        "out",
        ".pytest_cache",
        ".mypy_cache",
    }
)

# Indonesian & general Personal Data (Data Pribadi) field indicators under UU PDP / PP 33/2026
PII_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("nik_ktp", re.compile(r"\b(nik|no_ktp|ktp_number|nomor_induk)\b", re.IGNORECASE)),
    ("npwp", re.compile(r"\b(npwp|tax_id)\b", re.IGNORECASE)),
    ("phone_number", re.compile(r"\b(no_hp|no_telp|phone_number|msisdn|whatsapp)\b", re.IGNORECASE)),
    ("email", re.compile(r"\b(email|user_email|customer_email)\b", re.IGNORECASE)),
    ("full_name", re.compile(r"\b(nama_lengkap|full_name|customer_name|patient_name)\b", re.IGNORECASE)),
    ("address", re.compile(r"\b(alamat|home_address|domisili)\b", re.IGNORECASE)),
    ("birth_date", re.compile(r"\b(tanggal_lahir|dob|date_of_birth)\b", re.IGNORECASE)),
    ("financial", re.compile(r"\b(no_rekening|bank_account|salary|gaji|credit_card)\b", re.IGNORECASE)),
    ("health_biometric", re.compile(r"\b(rekam_medis|diagnosis|biometric|face_encoding)\b", re.IGNORECASE)),
)

# Redaction / masking indicators suggesting data minimization is implemented
REDACTION_PATTERN = re.compile(
    r"\b(redact|mask_pii|anonymize|pseudonymize|scrub_pii|presidio|hash_nik)\b",
    re.IGNORECASE,
)

# Generic external HTTPS endpoint regex for unknown third-party APIs
URL_PATTERN = re.compile(r"https?://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?::\d+)?)")
SAFE_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "example.com", "schema.org", "json-schema.org", "w3.org"})


@dataclass
class Finding:
    """Single detected third-party endpoint, SDK, or environment key reference."""

    provider_id: str
    provider_name: str
    category: str
    file_path: str
    line_number: int
    match_type: str  # "endpoint_url" | "sdk_import" | "env_var"
    matched_text: str
    jurisdiction: str
    is_cross_border: bool
    risk_level: str  # "critical" | "high" | "medium" | "low"
    pii_signals: list[str] = field(default_factory=list)
    redaction_detected: bool = False
    transfer_note: str = ""
    recommended_alternative: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "category": self.category,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "match_type": self.match_type,
            "matched_text": self.matched_text,
            "jurisdiction": self.jurisdiction,
            "is_cross_border": self.is_cross_border,
            "risk_level": self.risk_level,
            "pii_signals": list(self.pii_signals),
            "redaction_detected": self.redaction_detected,
            "transfer_note": self.transfer_note,
            "recommended_alternative": self.recommended_alternative,
        }


@dataclass
class ScanResult:
    """Aggregated findings across a scanned directory."""

    target_path: str
    files_scanned: int
    findings: list[Finding] = field(default_factory=list)
    pii_signals_in_codebase: list[str] = field(default_factory=list)
    redaction_mechanisms_found: bool = False

    @property
    def unique_processors(self) -> list[str]:
        seen: list[str] = []
        for f in self.findings:
            if f.provider_id not in seen:
                seen.append(f.provider_id)
        return seen

    @property
    def cross_border_processors(self) -> list[str]:
        seen: list[str] = []
        for f in self.findings:
            if f.is_cross_border and f.provider_id not in seen:
                seen.append(f.provider_id)
        return seen

    @property
    def jurisdictions(self) -> list[str]:
        seen: list[str] = []
        for f in self.findings:
            if f.jurisdiction not in seen:
                seen.append(f.jurisdiction)
        return seen

    def to_dict(self) -> dict[str, object]:
        return {
            "target_path": self.target_path,
            "files_scanned": self.files_scanned,
            "total_findings": len(self.findings),
            "unique_processors": self.unique_processors,
            "cross_border_processors": self.cross_border_processors,
            "jurisdictions": self.jurisdictions,
            "pii_signals_in_codebase": self.pii_signals_in_codebase,
            "redaction_mechanisms_found": self.redaction_mechanisms_found,
            "findings": [f.to_dict() for f in self.findings],
        }


def _is_scannable_file(path: Path) -> bool:
    if path.name.startswith(".env"):
        return True
    return path.suffix.lower() in SCANNABLE_EXTENSIONS


def _escalate_risk(base_risk: str, pii_signals: list[str], is_cross_border: bool, redaction_found: bool) -> str:
    if not is_cross_border:
        return "low"
    order = ["low", "medium", "high", "critical"]
    idx = order.index(base_risk) if base_risk in order else 2
    if pii_signals and not redaction_found:
        idx = min(len(order) - 1, idx + 1)
    elif redaction_found and idx > 1:
        idx -= 1
    return order[idx]


def _detect_file_pii_and_redaction(lines: list[str]) -> tuple[list[str], bool]:
    full_text = "\n".join(lines)
    signals: list[str] = []
    for label, pattern in PII_PATTERNS:
        if pattern.search(full_text):
            signals.append(label)
    redaction_found = bool(REDACTION_PATTERN.search(full_text))
    return signals, redaction_found


def _match_provider_on_line(
    line: str,
    rel_path: str,
    line_num: int,
    file_pii: list[str],
    redaction_found: bool,
) -> list[Finding]:
    matches: list[Finding] = []
    matched_provider_ids: set[str] = set()

    for profile in PROVIDER_REGISTRY:
        match_type: str | None = None
        matched_text: str | None = None

        for domain in profile.domains:
            if domain.lower() in line.lower():
                match_type = "endpoint_url"
                matched_text = domain
                break

        if not match_type:
            for sdk in profile.sdk_patterns:
                if sdk in line:
                    match_type = "sdk_import"
                    matched_text = sdk
                    break

        if not match_type:
            for env_var in profile.env_vars:
                if re.search(rf"\b{re.escape(env_var)}\b", line):
                    match_type = "env_var"
                    matched_text = env_var
                    break

        if match_type and matched_text and profile.id not in matched_provider_ids:
            matched_provider_ids.add(profile.id)
            risk = _escalate_risk(
                profile.default_risk,
                file_pii,
                profile.is_cross_border,
                redaction_found,
            )
            matches.append(
                Finding(
                    provider_id=profile.id,
                    provider_name=profile.name,
                    category=profile.category,
                    file_path=rel_path,
                    line_number=line_num,
                    match_type=match_type,
                    matched_text=matched_text,
                    jurisdiction=profile.primary_jurisdiction,
                    is_cross_border=profile.is_cross_border,
                    risk_level=risk,
                    pii_signals=list(file_pii),
                    redaction_detected=redaction_found,
                    transfer_note=profile.transfer_mechanism_note,
                    recommended_alternative=profile.recommended_alternative,
                )
            )

    # Check for uncatalogued external AI/API URLs if no known domain matched
    if not matches:
        for url_match in URL_PATTERN.finditer(line):
            host = url_match.group(1).split(":")[0].lower()
            if host in SAFE_LOCAL_HOSTS or host.endswith(".local"):
                continue
            if any(kw in host for kw in ("ai", "llm", "ml", "inference", "vector", "embed", "openai", "gpt")):
                risk = _escalate_risk("high", file_pii, True, redaction_found)
                matches.append(
                    Finding(
                        provider_id=f"custom:{host}",
                        provider_name=f"Uncatalogued Endpoint ({host})",
                        category="custom_external_api",
                        file_path=rel_path,
                        line_number=line_num,
                        match_type="endpoint_url",
                        matched_text=url_match.group(0),
                        jurisdiction="UNKNOWN",
                        is_cross_border=True,
                        risk_level=risk,
                        pii_signals=list(file_pii),
                        redaction_detected=redaction_found,
                        transfer_note="Uncatalogued external AI/API host. Verify processor identity, jurisdiction, and DPA.",
                        recommended_alternative="Audit host residency and add to pp33.manifest.json.",
                    )
                )
                break

    return matches


def scan_directory(target: str | Path, max_file_bytes: int = 512_000) -> ScanResult:
    """Recursively scan a directory or single file for third-party LLM/API transfers."""
    root = Path(target).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Target path does not exist: {target}")

    files_to_scan: list[Path] = []
    if root.is_file():
        files_to_scan.append(root)
        base_dir = root.parent
    else:
        base_dir = root
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
            for fname in sorted(filenames):
                candidate = Path(dirpath) / fname
                if _is_scannable_file(candidate):
                    files_to_scan.append(candidate)

    findings: list[Finding] = []
    all_pii: set[str] = set()
    any_redaction = False
    scanned_count = 0

    for file_path in files_to_scan:
        try:
            if file_path.stat().st_size > max_file_bytes:
                continue
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        scanned_count += 1
        lines = content.splitlines()
        file_pii, redaction_found = _detect_file_pii_and_redaction(lines)
        all_pii.update(file_pii)
        if redaction_found:
            any_redaction = True

        rel_path = file_path.relative_to(base_dir).as_posix()
        for line_num, line in enumerate(lines, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            line_findings = _match_provider_on_line(
                line=line,
                rel_path=rel_path,
                line_num=line_num,
                file_pii=file_pii,
                redaction_found=redaction_found,
            )
            findings.extend(line_findings)

    return ScanResult(
        target_path=str(root),
        files_scanned=scanned_count,
        findings=findings,
        pii_signals_in_codebase=sorted(all_pii),
        redaction_mechanisms_found=any_redaction,
    )
