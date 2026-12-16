export type RiskLevel = "critical" | "high" | "medium" | "low";
export type ObligationStatus = "pass" | "warning" | "fail";
export type OverallStatus = "compliant" | "action_required" | "critical_gap";

export interface ProcessorSummary {
  provider_id: string;
  provider_name: string;
  category: string;
  jurisdiction: string;
  is_cross_border: boolean;
  highest_risk: RiskLevel;
  occurrences: number;
  files: string[];
  pii_signals: string[];
  redaction_detected: boolean;
  dpa_signed: boolean;
  no_training_verified: boolean;
  transfer_basis: string;
  transfer_note: string;
  recommended_alternative: string;
}

export interface ObligationResult {
  number: number;
  code: string;
  title_id: string;
  title_en: string;
  status: ObligationStatus;
  score: number;
  max_score: number;
  summary: string;
  remediation: string;
}

export interface ComplianceReportData {
  reference_date: string;
  enforcement_deadline: string;
  days_until_deadline: number;
  readiness_score: number;
  overall_status: OverallStatus;
  manifest_loaded: boolean;
  scan: {
    target_path: string;
    files_scanned: number;
    total_findings: number;
    unique_processors: string[];
    cross_border_processors: string[];
    jurisdictions: string[];
    pii_signals_in_codebase: string[];
    redaction_mechanisms_found: boolean;
  };
  processor_summary: ProcessorSummary[];
  obligations: ObligationResult[];
}

export const ENFORCEMENT_DEADLINE = "2027-01-16";

export function computeDaysUntilDeadline(referenceDateIso?: string): number {
  const deadline = new Date(`${ENFORCEMENT_DEADLINE}T00:00:00Z`).getTime();
  const refDate = referenceDateIso
    ? new Date(`${referenceDateIso}T00:00:00Z`).getTime()
    : Date.UTC(
        new Date().getUTCFullYear(),
        new Date().getUTCMonth(),
        new Date().getUTCDate()
      );
  return Math.round((deadline - refDate) / (1000 * 60 * 60 * 24));
}

export const SAMPLE_REPORT: ComplianceReportData = {
  reference_date: "2026-12-17",
  enforcement_deadline: ENFORCEMENT_DEADLINE,
  days_until_deadline: 30,
  readiness_score: 48,
  overall_status: "critical_gap",
  manifest_loaded: true,
  scan: {
    target_path: "examples/sample_ai_app",
    files_scanned: 4,
    total_findings: 6,
    unique_processors: ["openai", "anthropic", "deepseek", "ollama_local"],
    cross_border_processors: ["openai", "anthropic", "deepseek"],
    jurisdictions: ["US", "CN", "ID"],
    pii_signals_in_codebase: ["nik_ktp", "email", "full_name"],
    redaction_mechanisms_found: false,
  },
  processor_summary: [
    {
      provider_id: "openai",
      provider_name: "OpenAI API",
      category: "llm_api",
      jurisdiction: "US",
      is_cross_border: true,
      highest_risk: "critical",
      occurrences: 3,
      files: ["support_bot.py", ".env.example"],
      pii_signals: ["nik_ktp", "email"],
      redaction_detected: false,
      dpa_signed: true,
      no_training_verified: true,
      transfer_basis: "scc",
      transfer_note:
        "Requires DPA + SCC/BCR or explicit consent; verify zero-data-retention (ZDR) & no-training terms.",
      recommended_alternative:
        "Azure OpenAI (Southeast Asia / Indonesia Central) or self-hosted open-weights LLM in ID.",
    },
    {
      provider_id: "anthropic",
      provider_name: "Anthropic Claude API",
      category: "llm_api",
      jurisdiction: "US",
      is_cross_border: true,
      highest_risk: "critical",
      occurrences: 2,
      files: ["document_classifier.ts", ".env.example"],
      pii_signals: ["full_name"],
      redaction_detected: false,
      dpa_signed: false,
      no_training_verified: false,
      transfer_basis: "undocumented",
      transfer_note:
        "Requires executed DPA, SCC safeguard documentation, and commercial API no-training verification.",
      recommended_alternative:
        "AWS Bedrock (ap-southeast-1 / ap-southeast-3) or Vertex AI regional deployment.",
    },
    {
      provider_id: "deepseek",
      provider_name: "DeepSeek API",
      category: "llm_api",
      jurisdiction: "CN",
      is_cross_border: true,
      highest_risk: "critical",
      occurrences: 1,
      files: [".env.example"],
      pii_signals: [],
      redaction_detected: false,
      dpa_signed: false,
      no_training_verified: false,
      transfer_basis: "undocumented",
      transfer_note:
        "High cross-border sensitivity (CN jurisdiction); requires strict DPIA, explicit data-subject consent, or self-hosting.",
      recommended_alternative:
        "Self-host DeepSeek open-weights via Ollama/vLLM in Indonesia or use regional VPC inference.",
    },
    {
      provider_id: "ollama_local",
      provider_name: "Ollama / Local Inference",
      category: "local_llm",
      jurisdiction: "ID",
      is_cross_border: false,
      highest_risk: "low",
      occurrences: 1,
      files: [".env.example"],
      pii_signals: [],
      redaction_detected: false,
      dpa_signed: false,
      no_training_verified: false,
      transfer_basis: "domestic",
      transfer_note:
        "Local inference does not cross borders; still include in ROPA & internal access controls.",
      recommended_alternative:
        "Already domestic/on-premise; ensure host encryption & retention policy.",
    },
  ],
  obligations: [
    {
      number: 1,
      code: "ROPA_INVENTORY",
      title_id: "Pencatatan Aktivitas Pemrosesan (ROPA)",
      title_en: "Record of Processing Activities & Processor Inventory",
      status: "warning",
      score: 7,
      max_score: 15,
      summary:
        "Detected 4 processor(s) (3 cross-border); not all are formally recorded in pp33.manifest.json.",
      remediation:
        "Run `python -m pp33_mapper init-manifest` and document purpose & data categories for every endpoint.",
    },
    {
      number: 2,
      code: "LAWFUL_BASIS_CONSENT",
      title_id: "Dasar Hukum & Persetujuan Eksplisit",
      title_en: "Lawful Basis & Explicit Data Subject Consent",
      status: "warning",
      score: 8,
      max_score: 15,
      summary:
        "Partial legal basis: explicit_consent_for_cross_border is missing.",
      remediation:
        "Ensure privacy policy and UI consent explicitly disclose AI subprocessor countries.",
    },
    {
      number: 3,
      code: "CROSS_BORDER_SAFEGUARDS",
      title_id: "Penilaian Kesetaraan & Safeguards Transfer Lintas Negara",
      title_en: "Cross-Border Transfer Safeguards (Equivalency / SCC / BCR)",
      status: "warning",
      score: 5,
      max_score: 15,
      summary:
        "2/3 cross-border processor(s) lack documented transfer safeguards (SCC/BCR/Equivalency).",
      remediation:
        "Assign transfer_basis (scc/bcr/equivalency/explicit_consent) per processor or migrate to Jakarta/domestic endpoints.",
    },
    {
      number: 4,
      code: "DPA_NO_TRAINING",
      title_id: "Perjanjian Pemrosesan Data (DPA) & No-Training",
      title_en: "Executed DPA & Zero-Retention / No-Training Commitments",
      status: "warning",
      score: 5,
      max_score: 15,
      summary:
        "2/3 processor(s) missing signed DPA or zero-retention/no-training verification.",
      remediation:
        "Execute vendor DPA addenda and enable zero-data-retention / opt-out of model training.",
    },
    {
      number: 5,
      code: "DPIA_ASSESSMENT",
      title_id: "Penilaian Dampak Pelindungan Data (DPIA)",
      title_en: "Data Protection Impact Assessment (DPIA)",
      status: "fail",
      score: 0,
      max_score: 10,
      summary:
        "High-risk AI/cross-border processing detected without a completed DPIA.",
      remediation:
        "Complete a DPIA documenting necessity, proportionality, and cross-border mitigation.",
    },
    {
      number: 6,
      code: "DATA_MINIMIZATION_PII",
      title_id: "Minimalisasi Data & Anonimisasi/Pseudonimisasi",
      title_en: "Data Minimization & PII Redaction Before Transfer",
      status: "fail",
      score: 0,
      max_score: 10,
      summary:
        "PII indicators (nik_ktp, email, full_name) detected in files calling cross-border APIs without redaction helpers.",
      remediation:
        "Implement PII redaction/pseudonymization middleware before calling external LLM APIs.",
    },
    {
      number: 7,
      code: "DPO_GOVERNANCE",
      title_id: "Penunjukan Pejabat PDP (DPO) & Tata Kelola",
      title_en: "Data Protection Officer (DPO) & Governance Contact",
      status: "pass",
      score: 10,
      max_score: 10,
      summary: "DPO appointed (dpo@contoh-ai.co.id).",
      remediation: "Publish DPO contact channel in privacy notices.",
    },
    {
      number: 8,
      code: "INCIDENT_72H_RIGHTS",
      title_id: "Kesiapan Notifikasi Insiden 3x24 Jam & Hak Subjek Data",
      title_en: "72-Hour Breach Notification & Data Subject Rights SLA",
      status: "warning",
      score: 5,
      max_score: 10,
      summary:
        "Partial operational readiness: missing data subject deletion workflow.",
      remediation:
        "Complete subprocessor incident escalation SLA & user data deletion endpoint.",
    },
  ],
};
