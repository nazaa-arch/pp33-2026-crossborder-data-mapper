"""PP 33/2026 8-Point Compliance Evaluator and Transfer Risk Analyzer."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .scanner import ScanResult

# PP 33/2026 enforcement deadline: 16 January 2027
ENFORCEMENT_DEADLINE = date(2027, 1, 16)


@dataclass(frozen=True)
class ObligationDefinition:
    """One of the 8 core compliance obligations under Indonesia PP 33/2026."""

    number: int
    code: str
    title_id: str
    title_en: str
    description: str
    weight: int


PP33_OBLIGATIONS: tuple[ObligationDefinition, ...] = (
    ObligationDefinition(
        number=1,
        code="ROPA_INVENTORY",
        title_id="Pencatatan Aktivitas Pemrosesan (ROPA)",
        title_en="Record of Processing Activities & Processor Inventory",
        description="Maintain an accurate inventory of all third-party LLM/API processors, endpoints, and data categories.",
        weight=15,
    ),
    ObligationDefinition(
        number=2,
        code="LAWFUL_BASIS_CONSENT",
        title_id="Dasar Hukum & Persetujuan Eksplisit",
        title_en="Lawful Basis & Explicit Data Subject Consent",
        description="Establish a valid legal basis and explicit consent notice when personal data is processed by external AI APIs.",
        weight=15,
    ),
    ObligationDefinition(
        number=3,
        code="CROSS_BORDER_SAFEGUARDS",
        title_id="Penilaian Kesetaraan & Safeguards Transfer Lintas Negara",
        title_en="Cross-Border Transfer Safeguards (Equivalency / SCC / BCR)",
        description="Document adequacy assessment, Standard Contractual Clauses (SCC), Binding Corporate Rules (BCR), or explicit transfer consent for every non-ID endpoint.",
        weight=15,
    ),
    ObligationDefinition(
        number=4,
        code="DPA_NO_TRAINING",
        title_id="Perjanjian Pemrosesan Data (DPA) & No-Training",
        title_en="Executed DPA & Zero-Retention / No-Training Commitments",
        description="Execute a Data Processing Agreement (DPA) with each third-party processor confirming prompts/PII are not used for model training.",
        weight=15,
    ),
    ObligationDefinition(
        number=5,
        code="DPIA_ASSESSMENT",
        title_id="Penilaian Dampak Pelindungan Data (DPIA)",
        title_en="Data Protection Impact Assessment (DPIA)",
        description="Conduct a DPIA for high-risk automated AI processing or cross-border transfer involving specific/sensitive personal data.",
        weight=10,
    ),
    ObligationDefinition(
        number=6,
        code="DATA_MINIMIZATION_PII",
        title_id="Minimalisasi Data & Anonimisasi/Pseudonimisasi",
        title_en="Data Minimization & PII Redaction Before Transfer",
        description="Mask, redact, or pseudonymize personal data (NIK, email, phone, financial/health data) prior to outbound LLM API calls.",
        weight=10,
    ),
    ObligationDefinition(
        number=7,
        code="DPO_GOVERNANCE",
        title_id="Penunjukan Pejabat PDP (DPO) & Tata Kelola",
        title_en="Data Protection Officer (DPO) & Governance Contact",
        description="Designate a Data Protection Officer (Pejabat PDP) or privacy governance lead for supervisory coordination.",
        weight=10,
    ),
    ObligationDefinition(
        number=8,
        code="INCIDENT_72H_RIGHTS",
        title_id="Kesiapan Notifikasi Insiden 3x24 Jam & Hak Subjek Data",
        title_en="72-Hour Breach Notification & Data Subject Rights SLA",
        description="Ensure subprocessor breach SLAs support Indonesia's 3x24 hour notification mandate and data deletion/opt-out workflows.",
        weight=10,
    ),
)


@dataclass
class ObligationResult:
    """Evaluation outcome for a single PP 33/2026 obligation."""

    number: int
    code: str
    title_id: str
    title_en: str
    status: str  # "pass" | "warning" | "fail"
    score: int
    max_score: int
    summary: str
    remediation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "number": self.number,
            "code": self.code,
            "title_id": self.title_id,
            "title_en": self.title_en,
            "status": self.status,
            "score": self.score,
            "max_score": self.max_score,
            "summary": self.summary,
            "remediation": self.remediation,
        }


@dataclass
class ComplianceReport:
    """Complete PP 33/2026 compliance evaluation report."""

    scan: ScanResult
    reference_date: str
    enforcement_deadline: str
    days_until_deadline: int
    readiness_score: int
    overall_status: str  # "compliant" | "action_required" | "critical_gap"
    manifest_loaded: bool
    obligations: list[ObligationResult] = field(default_factory=list)
    processor_summary: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "reference_date": self.reference_date,
            "enforcement_deadline": self.enforcement_deadline,
            "days_until_deadline": self.days_until_deadline,
            "readiness_score": self.readiness_score,
            "overall_status": self.overall_status,
            "manifest_loaded": self.manifest_loaded,
            "scan": self.scan.to_dict(),
            "processor_summary": self.processor_summary,
            "obligations": [o.to_dict() for o in self.obligations],
        }


def default_manifest_template(scan: ScanResult | None = None) -> dict[str, Any]:
    """Generate a starter pp33.manifest.json structure."""
    processors: dict[str, dict[str, Any]] = {}
    if scan:
        for f in scan.findings:
            if f.provider_id not in processors:
                processors[f.provider_id] = {
                    "name": f.provider_name,
                    "jurisdiction": f.jurisdiction,
                    "is_cross_border": f.is_cross_border,
                    "purpose": "AI/LLM inference",
                    "transfer_basis": "scc" if f.is_cross_border else "domestic",
                    "dpa_signed": False,
                    "no_training_verified": False,
                    "breach_sla_hours": 72,
                }
    return {
        "organization": "Example Tech Indonesia",
        "system_name": "AI Customer & Document Assistant",
        "dpo": {
            "appointed": False,
            "name": "",
            "email": "dpo@example.co.id",
        },
        "lawful_basis_documented": False,
        "explicit_consent_for_cross_border": False,
        "dpia_completed": False,
        "breach_notification_runbook_72h": False,
        "data_subject_deletion_supported": False,
        "processors": processors,
    }


def load_manifest(manifest_path: str | Path | None) -> tuple[dict[str, Any], bool]:
    """Load optional pp33.manifest.json file."""
    if not manifest_path:
        return {}, False
    path = Path(manifest_path)
    if not path.exists():
        raise FileNotFoundError(f"Manifest file not found: {manifest_path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Manifest JSON root must be an object.")
    return data, True


def _build_processor_summary(scan: ScanResult, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    manifest_processors = manifest.get("processors", {})
    if not isinstance(manifest_processors, dict):
        manifest_processors = {}

    grouped: dict[str, dict[str, Any]] = {}
    risk_order = {"low": 0, "medium": 1, "high": 2, "critical": 3}

    for f in scan.findings:
        entry = grouped.get(f.provider_id)
        m_proc = manifest_processors.get(f.provider_id, {})
        if not isinstance(m_proc, dict):
            m_proc = {}

        if entry is None:
            grouped[f.provider_id] = {
                "provider_id": f.provider_id,
                "provider_name": f.provider_name,
                "category": f.category,
                "jurisdiction": f.jurisdiction,
                "is_cross_border": f.is_cross_border,
                "highest_risk": f.risk_level,
                "occurrences": 1,
                "files": [f.file_path],
                "pii_signals": list(f.pii_signals),
                "redaction_detected": f.redaction_detected,
                "dpa_signed": bool(m_proc.get("dpa_signed", False)),
                "no_training_verified": bool(m_proc.get("no_training_verified", False)),
                "transfer_basis": str(m_proc.get("transfer_basis", "undocumented" if f.is_cross_border else "domestic")),
                "transfer_note": f.transfer_note,
                "recommended_alternative": f.recommended_alternative,
            }
        else:
            entry["occurrences"] += 1
            if f.file_path not in entry["files"]:
                entry["files"].append(f.file_path)
            if risk_order.get(f.risk_level, 0) > risk_order.get(entry["highest_risk"], 0):
                entry["highest_risk"] = f.risk_level
            for sig in f.pii_signals:
                if sig not in entry["pii_signals"]:
                    entry["pii_signals"].append(sig)
            entry["redaction_detected"] = entry["redaction_detected"] or f.redaction_detected

    return list(grouped.values())


def evaluate_compliance(
    scan: ScanResult,
    manifest: dict[str, Any] | None = None,
    manifest_loaded: bool = False,
    reference_date: date | None = None,
) -> ComplianceReport:
    """Evaluate scan findings and optional governance manifest against PP 33/2026."""
    ref = reference_date or date.today()
    days_remaining = (ENFORCEMENT_DEADLINE - ref).days
    meta = manifest or {}

    processor_summary = _build_processor_summary(scan, meta)
    cross_border_procs = [p for p in processor_summary if p["is_cross_border"]]
    uncatalogued_procs = [p for p in processor_summary if str(p["provider_id"]).startswith("custom:")]
    manifest_procs = meta.get("processors", {}) if isinstance(meta.get("processors"), dict) else {}

    obligations: list[ObligationResult] = []

    # 1. ROPA Inventory
    ob1 = PP33_OBLIGATIONS[0]
    if not processor_summary:
        obligations.append(
            ObligationResult(
                ob1.number, ob1.code, ob1.title_id, ob1.title_en,
                "pass", ob1.weight, ob1.weight,
                "No third-party LLM/API processors detected in the scanned codebase.",
                "Continue periodic scans before adding new AI integrations.",
            )
        )
    elif manifest_loaded and all(p["provider_id"] in manifest_procs for p in processor_summary) and not uncatalogued_procs:
        obligations.append(
            ObligationResult(
                ob1.number, ob1.code, ob1.title_id, ob1.title_en,
                "pass", ob1.weight, ob1.weight,
                f"All {len(processor_summary)} detected processor(s) are catalogued in the ROPA manifest.",
                "Keep pp33.manifest.json synchronized in CI/CD.",
            )
        )
    else:
        partial = ob1.weight // 2 if manifest_loaded else 4
        obligations.append(
            ObligationResult(
                ob1.number, ob1.code, ob1.title_id, ob1.title_en,
                "warning" if manifest_loaded else "fail",
                partial, ob1.weight,
                f"Detected {len(processor_summary)} processor(s) ({len(cross_border_procs)} cross-border); not all are formally recorded in pp33.manifest.json.",
                "Run `python -m pp33_mapper init-manifest` and document purpose & data categories for every endpoint.",
            )
        )

    # 2. Lawful Basis & Explicit Consent
    ob2 = PP33_OBLIGATIONS[1]
    lawful_ok = bool(meta.get("lawful_basis_documented", False))
    consent_ok = bool(meta.get("explicit_consent_for_cross_border", False))
    if not cross_border_procs or (lawful_ok and consent_ok):
        obligations.append(
            ObligationResult(
                ob2.number, ob2.code, ob2.title_id, ob2.title_en,
                "pass", ob2.weight, ob2.weight,
                "Lawful basis and explicit cross-border consent are documented.",
                "Archive consent timestamps and privacy notice versions.",
            )
        )
    elif lawful_ok or consent_ok:
        obligations.append(
            ObligationResult(
                ob2.number, ob2.code, ob2.title_id, ob2.title_en,
                "warning", ob2.weight // 2, ob2.weight,
                "Partial legal basis: either lawful_basis_documented or explicit_consent_for_cross_border is missing.",
                "Ensure privacy policy and UI consent explicitly disclose AI subprocessor countries.",
            )
        )
    else:
        obligations.append(
            ObligationResult(
                ob2.number, ob2.code, ob2.title_id, ob2.title_en,
                "fail", 0, ob2.weight,
                "No documented lawful basis or explicit consent for cross-border AI processing.",
                "Update privacy notice and collect explicit consent before sending user data to non-ID APIs.",
            )
        )

    # 3. Cross-Border Safeguards (Equivalency / SCC / BCR)
    ob3 = PP33_OBLIGATIONS[2]
    if not cross_border_procs:
        obligations.append(
            ObligationResult(
                ob3.number, ob3.code, ob3.title_id, ob3.title_en,
                "pass", ob3.weight, ob3.weight,
                "All detected endpoints operate domestically (ID/local).",
                "None required unless external processors are introduced.",
            )
        )
    else:
        documented_cb = [
            p for p in cross_border_procs
            if p["transfer_basis"] in {"equivalency", "adequacy", "scc", "bcr", "explicit_consent"}
        ]
        if len(documented_cb) == len(cross_border_procs):
            obligations.append(
                ObligationResult(
                    ob3.number, ob3.code, ob3.title_id, ob3.title_en,
                    "pass", ob3.weight, ob3.weight,
                    f"All {len(cross_border_procs)} cross-border processor(s) have a documented transfer safeguard.",
                    "Review adequacy / SCC updates ahead of 16 January 2027.",
                )
            )
        else:
            ratio_score = round(ob3.weight * (len(documented_cb) / len(cross_border_procs)))
            obligations.append(
                ObligationResult(
                    ob3.number, ob3.code, ob3.title_id, ob3.title_en,
                    "warning" if documented_cb else "fail",
                    ratio_score, ob3.weight,
                    f"{len(cross_border_procs) - len(documented_cb)}/{len(cross_border_procs)} cross-border processor(s) lack documented transfer safeguards (SCC/BCR/Equivalency).",
                    "Assign transfer_basis (scc/bcr/equivalency/explicit_consent) per processor or migrate to Jakarta/domestic endpoints.",
                )
            )

    # 4. DPA & No-Training Verification
    ob4 = PP33_OBLIGATIONS[3]
    if not cross_border_procs:
        obligations.append(
            ObligationResult(
                ob4.number, ob4.code, ob4.title_id, ob4.title_en,
                "pass", ob4.weight, ob4.weight,
                "No external cross-border processors requiring third-party DPA.",
                "Maintain internal security controls for local inference.",
            )
        )
    else:
        dpa_ok_count = sum(
            1 for p in cross_border_procs if p["dpa_signed"] and p["no_training_verified"]
        )
        if dpa_ok_count == len(cross_border_procs):
            obligations.append(
                ObligationResult(
                    ob4.number, ob4.code, ob4.title_id, ob4.title_en,
                    "pass", ob4.weight, ob4.weight,
                    f"All {len(cross_border_procs)} cross-border processor(s) have signed DPA & no-training confirmation.",
                    "Re-verify commercial API retention settings annually.",
                )
            )
        else:
            score4 = round(ob4.weight * (dpa_ok_count / len(cross_border_procs)))
            obligations.append(
                ObligationResult(
                    ob4.number, ob4.code, ob4.title_id, ob4.title_en,
                    "warning" if dpa_ok_count > 0 else "fail",
                    score4, ob4.weight,
                    f"{len(cross_border_procs) - dpa_ok_count}/{len(cross_border_procs)} processor(s) missing signed DPA or zero-retention/no-training verification.",
                    "Execute vendor DPA addenda and enable zero-data-retention / opt-out of model training.",
                )
            )

    # 5. DPIA Assessment
    ob5 = PP33_OBLIGATIONS[4]
    high_risk_detected = bool(scan.pii_signals_in_codebase) or any(
        p["highest_risk"] in {"high", "critical"} for p in processor_summary
    )
    dpia_done = bool(meta.get("dpia_completed", False))
    if not high_risk_detected or dpia_done:
        obligations.append(
            ObligationResult(
                ob5.number, ob5.code, ob5.title_id, ob5.title_en,
                "pass", ob5.weight, ob5.weight,
                "DPIA completed or no high-risk cross-border PII processing detected.",
                "Re-run DPIA whenever adding sensitive personal data or new model providers.",
            )
        )
    else:
        obligations.append(
            ObligationResult(
                ob5.number, ob5.code, ob5.title_id, ob5.title_en,
                "fail", 0, ob5.weight,
                "High-risk AI/cross-border processing detected without a completed DPIA.",
                "Complete a DPIA documenting necessity, proportionality, and cross-border mitigation.",
            )
        )

    # 6. Data Minimization & PII Redaction
    ob6 = PP33_OBLIGATIONS[5]
    if not cross_border_procs:
        obligations.append(
            ObligationResult(
                ob6.number, ob6.code, ob6.title_id, ob6.title_en,
                "pass", ob6.weight, ob6.weight,
                "No outbound cross-border transfers detected.",
                "Apply role-based access control to local prompts.",
            )
        )
    elif not scan.pii_signals_in_codebase:
        obligations.append(
            ObligationResult(
                ob6.number, ob6.code, ob6.title_id, ob6.title_en,
                "pass", ob6.weight, ob6.weight,
                "No direct Indonesian PII field indicators detected near scanned endpoints.",
                "Keep automated PII scrubbing in middleware as defense-in-depth.",
            )
        )
    elif scan.redaction_mechanisms_found:
        obligations.append(
            ObligationResult(
                ob6.number, ob6.code, ob6.title_id, ob6.title_en,
                "warning", round(ob6.weight * 0.7), ob6.weight,
                f"PII signals ({', '.join(scan.pii_signals_in_codebase)}) found alongside redaction helpers; verify 100% coverage before outbound calls.",
                "Add automated unit tests asserting NIK/email/phone masking prior to LLM payload serialization.",
            )
        )
    else:
        obligations.append(
            ObligationResult(
                ob6.number, ob6.code, ob6.title_id, ob6.title_en,
                "fail", 0, ob6.weight,
                f"PII indicators ({', '.join(scan.pii_signals_in_codebase)}) detected in files calling cross-border APIs without redaction helpers.",
                "Implement PII redaction/pseudonymization middleware before calling external LLM APIs.",
            )
        )

    # 7. DPO Governance
    ob7 = PP33_OBLIGATIONS[6]
    dpo = meta.get("dpo", {}) if isinstance(meta.get("dpo"), dict) else {}
    if bool(dpo.get("appointed", False)) and bool(dpo.get("email", "").strip()):
        obligations.append(
            ObligationResult(
                ob7.number, ob7.code, ob7.title_id, ob7.title_en,
                "pass", ob7.weight, ob7.weight,
                f"DPO appointed ({dpo.get('email')}).",
                "Publish DPO contact channel in privacy notices.",
            )
        )
    else:
        obligations.append(
            ObligationResult(
                ob7.number, ob7.code, ob7.title_id, ob7.title_en,
                "fail", 0, ob7.weight,
                "No appointed DPO / Pejabat PDP contact documented in manifest.",
                "Appoint a DPO or privacy officer and record contact details in pp33.manifest.json.",
            )
        )

    # 8. Incident 72h & Data Subject Rights
    ob8 = PP33_OBLIGATIONS[7]
    runbook_ok = bool(meta.get("breach_notification_runbook_72h", False))
    rights_ok = bool(meta.get("data_subject_deletion_supported", False))
    if runbook_ok and rights_ok:
        obligations.append(
            ObligationResult(
                ob8.number, ob8.code, ob8.title_id, ob8.title_en,
                "pass", ob8.weight, ob8.weight,
                "3x24 hour breach runbook and data subject deletion workflows confirmed.",
                "Conduct semi-annual tabletop breach drills covering AI subprocessors.",
            )
        )
    elif runbook_ok or rights_ok:
        obligations.append(
            ObligationResult(
                ob8.number, ob8.code, ob8.title_id, ob8.title_en,
                "warning", ob8.weight // 2, ob8.weight,
                "Partial operational readiness: missing either 72-hour breach runbook or deletion workflow.",
                "Complete subprocessor incident escalation SLA & user data deletion endpoint.",
            )
        )
    else:
        obligations.append(
            ObligationResult(
                ob8.number, ob8.code, ob8.title_id, ob8.title_en,
                "fail", 0, ob8.weight,
                "No 3x24h breach notification runbook or data subject erasure workflow recorded.",
                "Establish 72-hour incident notification SOP and prompt/log deletion mechanism.",
            )
        )

    readiness_score = sum(o.score for o in obligations)
    has_critical_finding = any(f.risk_level == "critical" for f in scan.findings)
    if readiness_score >= 85 and not has_critical_finding:
        overall_status = "compliant"
    elif readiness_score >= 50:
        overall_status = "action_required"
    else:
        overall_status = "critical_gap"

    return ComplianceReport(
        scan=scan,
        reference_date=ref.isoformat(),
        enforcement_deadline=ENFORCEMENT_DEADLINE.isoformat(),
        days_until_deadline=days_remaining,
        readiness_score=readiness_score,
        overall_status=overall_status,
        manifest_loaded=manifest_loaded,
        obligations=obligations,
        processor_summary=processor_summary,
    )
