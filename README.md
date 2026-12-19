# PP 33/2026 Cross-Border Data & Processor Mapper

[![CI](https://github.com/nazaa-arch/pp33-2026-crossborder-data-mapper/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/pp33-2026-crossborder-data-mapper/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Scanner & dashboard mapping third-party LLM/API endpoints for cross-border personal data transfers under Indonesia's **PP 33/2026** (UU PDP implementing regulation) ahead of the **16 January 2027** enforcement deadline.

## Purpose

Modern AI applications routinely send user prompts, documents, embeddings, and traces to third-party APIs (OpenAI, Anthropic, Google Gemini, DeepSeek, Groq, Pinecone, LangSmith, etc.) hosted outside Indonesia. Under **PP 33/2026**, organizations acting as Data Controllers/Processors must map cross-border data flows, verify transfer safeguards, execute DPAs, minimize personal data, and satisfy **8 core compliance obligations**.

This repository provides:
1. **Zero-dependency Python CLI & scanner (`pp33_mapper`)** using Python's standard library only.
2. **Next.js + TypeScript Dashboard (`src/`)** to visualize cross-border processor maps, risk levels, and the 8-point PP 33/2026 checklist.

## Key Features

- **20+ Built-in AI/LLM & Telemetry Profiles** (`pp33_mapper/registry.py`): Detects endpoint URLs, SDK imports (Python & TypeScript/JS), and environment variable keys across OpenAI, Anthropic, Google Gemini/Vertex AI, Azure OpenAI, AWS Bedrock, DeepSeek, Mistral, Cohere, Groq, OpenRouter, Pinecone, Qdrant, LangSmith, Langfuse, and local Ollama.
- **Uncatalogued External AI Endpoint Detection**: Flags unknown external `https://...` URLs containing AI/LLM/inference/vector keywords.
- **Indonesian PII Signal & Redaction Detection**: Scans for Data Pribadi indicators (`nik`, `npwp`, `no_hp`, `email`, `nama_lengkap`, `alamat`, `tanggal_lahir`, `no_rekening`, `rekam_medis`) and checks whether masking/redaction helpers exist.
- **8-Point PP 33/2026 Compliance Evaluator** (`pp33_mapper/compliance.py`):
  1. Pencatatan Aktivitas Pemrosesan (ROPA)
  2. Dasar Hukum & Persetujuan Eksplisit
  3. Penilaian Kesetaraan & Safeguards Transfer Lintas Negara (Equivalency / SCC / BCR)
  4. Perjanjian Pemrosesan Data (DPA) & No-Training
  5. Penilaian Dampak Pelindungan Data (DPIA)
  6. Minimalisasi Data & Anonimisasi/Pseudonimisasi
  7. Penunjukan Pejabat PDP (DPO) & Tata Kelola
  8. Kesiapan Notifikasi Insiden 3x24 Jam & Hak Subjek Data
- **Multiple Export Formats**: Terminal table, JSON (importable into the Next.js dashboard), Markdown audit report, and CSV ROPA inventory.
- **Governance Manifest (`pp33.manifest.json`)**: Track signed DPAs, transfer basis, DPO contact, DPIA status, and breach runbooks in version control and CI/CD (`--fail-on-critical`, `--min-score`).

## Architecture

```text
pp33-2026-crossborder-data-mapper/
├── pp33_mapper/
│   ├── __init__.py       # Public Python API exports
│   ├── __main__.py       # `python -m pp33_mapper` entrypoint
│   ├── registry.py       # Third-party LLM/API processor & jurisdiction registry
│   ├── scanner.py        # Static codebase & config scanner + PII signal detector
│   ├── compliance.py     # 8-point PP 33/2026 evaluator & deadline tracker
│   ├── reporter.py       # Table, JSON, Markdown, and CSV formatters
│   └── cli.py            # CLI commands (scan, init-manifest, list-providers, check-deadline)
├── src/
│   ├── lib/pp33.ts       # TypeScript types, deadline helper, and sample report model
│   └── app/              # Next.js App Router dashboard UI
├── examples/
│   └── sample_ai_app/    # Sample Python/TS app & manifest for quick testing
├── tests/                # Python unittest suite
├── pyproject.toml
├── package.json
└── LICENSE
```

## Installation & Quick Start

### Python Scanner (Zero External Dependencies)

Requires **Python 3.10+**.

```bash
# Scan the included sample AI app
python -m pp33_mapper scan examples/sample_ai_app

# Scan with a governance manifest
python -m pp33_mapper scan examples/sample_ai_app --manifest examples/sample_ai_app/pp33.manifest.json

# Generate JSON for the Next.js dashboard or CI/CD
python -m pp33_mapper scan examples/sample_ai_app \
  --manifest examples/sample_ai_app/pp33.manifest.json \
  --format json \
  --output pp33-report.json

# Generate a Markdown compliance report
python -m pp33_mapper scan examples/sample_ai_app --format markdown --output PP33-COMPLIANCE-REPORT.md

# Bootstrap a starter pp33.manifest.json from your codebase
python -m pp33_mapper init-manifest --path examples/sample_ai_app --output pp33.manifest.json

# List all built-in processor profiles
python -m pp33_mapper list-providers

# Check days remaining until 16 January 2027
python -m pp33_mapper check-deadline
```

### CI/CD Gate Example

```bash
python -m pp33_mapper scan ./src --manifest pp33.manifest.json --fail-on-critical --min-score 75
```

### Next.js Dashboard Starter

```bash
npm install
npm run dev
```

Open `http://localhost:3000` to explore the sample PP 33/2026 scan or paste any `pp33-report.json` generated by the Python CLI.

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT License — Copyright (c) 2026 Muhammad Naza Firmansyah. See [LICENSE](LICENSE).
