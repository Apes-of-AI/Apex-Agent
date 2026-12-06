# APEX — AI Opportunity Intelligence

**Federal contracting intelligence for SAM.gov opportunity discovery and solicitation analysis.**

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Hugging%20Face%20Spaces-10b981?style=flat-square)](https://huggingface.co/spaces/ApeMaster/apex-op2)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Gradio](https://img.shields.io/badge/UI-Gradio-F97316?style=flat-square)](https://www.gradio.app/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue?style=flat-square)](LICENSE)

APEX is a read-only research and decision-support system built by **Apes of AI**. It discovers federal opportunities on SAM.gov, scores and ranks them against your search criteria, and interrogates solicitation PDFs with an AI interpretation layer — producing structured, exportable intelligence reports.

> APEX is decision support. It does not establish eligibility, guarantee awards, or replace a formal bid/no-bid review.

---

## Live Demo

**▶ [Launch APEX on Hugging Face Spaces](https://huggingface.co/spaces/ApeMaster/apex-op2)**

---

## Overview

Federal opportunity research is slow and fragmented: opportunities live in SAM.gov, requirements live in dense solicitation PDFs, and the analysis between the two is manual. APEX compresses that workflow into three stages:

1. **Discover** — Query live SAM.gov opportunities by keyword, NAICS code, and posting window.
2. **Score** — Rank opportunities with a transparent scoring model and priority recommendation.
3. **Dissect** — Extract contracting intelligence from solicitation PDFs and layer an AI interpretation on top of the extracted evidence.

Every operation is recorded in a system audit log for traceability.

---

## Features

### Module 1 — SAM.gov Opportunity Discovery
- Live search against SAM.gov by keyword, NAICS code, and posted-within window
- Configurable result limits (10 / 25 / 50 / 100) and active-opportunities-only filter
- Search snapshot: total results, unique agencies, NAICS diversity, average score, and priority distribution

### Module 2 — Opportunity Scoring & Ranking
- Transparent scoring model (0–100) with priority recommendations:
  - `HIGH PRIORITY — REVIEW`
  - `MODERATE PRIORITY — INVESTIGATE`
  - `LOW PRIORITY — MONITOR`
- Deadline status detection (including expired / date-inconsistency flags)
- Matched keywords, scoring rationale, and per-opportunity warnings
- Ranked, sortable pipeline table with direct SAM.gov links

### Module 3 — Opportunity Intelligence Reports
- **Word (.docx)** — formatted intelligence report with search parameters, summary, and per-opportunity analysis
- **CSV** — spreadsheet-ready export for Excel/pipeline tooling

### Module 4 — Solicitation PDF Analysis
- Upload solicitation PDFs (up to 50 MB) for text extraction and structural analysis
- Document quality metrics: total pages, readable pages, characters extracted
- Identified contracting information: solicitation numbers, NAICS codes, PSC codes
- Deadline candidate extraction, document sections, requirements, and a human-review checklist

### Module 5 — AI Solicitation Intelligence
- LLM interpretation layer over the extracted solicitation evidence
- Surfaces documented facts, potential implications, requirements, risks, unknowns, capability gaps, and questions for the contracting officer
- Records model, source size, and truncation status in analysis metadata

### Module 6 — Solicitation Report Exports
- **Word (.docx)** — formatted solicitation intelligence report
- **AI Word (.docx)** — dedicated report for AI findings
- **JSON** — complete raw analysis output
- **Markdown-based report** — via the report generator

### Module 7 — System Audit Logging
- Audit dashboard with totals, success/failure counts, and event-type distribution
- Recent activity table (last 500 events)
- Full JSON audit export
- Uploaded document contents and API credentials are **not** intentionally recorded

---

## How It Works

```
SAM.gov API ──► Opportunity Discovery ──► Scoring & Ranking ──► Reports (DOCX / CSV)
                                                     │
                                                     ▼
Solicitation PDF ──► Text Extraction & Parsing ──► Structured Intelligence (JSON)
                                                     │
                                                     ▼
                                          AI Interpretation Layer ──► AI Report (DOCX)
                                                     │
                                          All operations ──► System Audit Log
```

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| UI | [Gradio](https://www.gradio.app/) (custom dark theme, mobile-responsive) |
| Language | Python 3.10+ |
| Opportunity source | SAM.gov API (`sam_gov.py`) |
| Scoring engine | `analyzer.py` |
| PDF analysis | `solicitation_analyzer.py` |
| AI interpretation | `llm_analyzer.py` |
| Report generation | `reports.py` + [`python-docx`](https://python-docx.readthedocs.io/) |
| Audit logging | `audit.py` |
| Deployment | Hugging Face Spaces |

---

## Project Structure

```
apex-op2/
├── app.py                     # Gradio application entry point, UI, and handlers
├── sam_gov.py                 # SAM.gov API client and opportunity search
├── analyzer.py                # Opportunity scoring and ranking model
├── solicitation_analyzer.py   # PDF text extraction and structural parsing
├── llm_analyzer.py            # AI solicitation interpretation layer
├── reports.py                 # Report generation (Markdown/JSON)
├── audit.py                   # System audit logging
├── requirements.txt           # Python dependencies
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.10 or newer
- A [SAM.gov API key](https://open.gsa.gov/api/get-opportunities-public-api/)
- Credentials for the LLM provider used by the AI interpretation layer

### Installation

```bash
git clone https://github.com/ApeMaster/apex-op2.git
cd apex-op2
pip install -r requirements.txt
```

> **Note:** Word (.docx) export requires `python-docx`. It's listed in `requirements.txt`; if it's missing, the app still runs but Word export buttons will raise a clear error.

### Configuration

APEX reads API credentials from its configuration/environment at deployment. Set the following before launching:

| Variable | Description | Required |
| --- | --- | --- |
| `SAM_GOV_API_KEY` | SAM.gov Get Opportunities API key | Yes |
| `LLM_API_KEY` | API key for the AI interpretation provider | Yes (for AI module) |

> Credentials are never written to the audit log.

### Running Locally

```bash
python app.py
```

Then open the local Gradio URL printed in your terminal (typically `http://127.0.0.1:7860`).

---

## Deployment

APEX is deployed on [Hugging Face Spaces](https://huggingface.co/spaces/ApeMaster/apex-op2). To deploy your own instance:

1. Create a new Space on Hugging Face with the **Gradio** SDK.
2. Push this repository to the Space.
3. Add your API keys as **Space secrets** (Settings → Variables and secrets).
4. The Space will build and launch automatically.

---

## Usage

### 🔍 Opportunity Intelligence
1. Enter a keyword (e.g., `artificial intelligence`) and optionally a NAICS code (e.g., `541511`).
2. Set the posting window (1–365 days), result limit, and active-only filter.
3. Click **Discover and Analyze Opportunities**.
4. Review the intelligence snapshot and ranked pipeline.
5. Download a **Word report** or **CSV** export.

### 📄 Solicitation Intelligence
1. Upload a solicitation PDF (≤ 50 MB).
2. Click **Analyze Solicitation Document** to extract identifiers, deadlines, sections, and requirements.
3. Click **Run AI Solicitation Analysis** for the AI interpretation layer.
4. Export findings as **Word**, **JSON**, or the **AI report (.docx)**.

### 🛡️ System Audit
1. Click **Refresh Audit Dashboard** to load activity totals and the recent event table.
2. Use **Download System Audit History** for the full JSON audit trail.

---

## Report Formats

| Module | Format | Contents |
| --- | --- | --- |
| Opportunities | `.docx` | Search parameters, summary stats, per-opportunity analysis |
| Opportunities | `.csv` | One row per opportunity (Excel-ready, UTF-8 BOM) |
| Solicitation | `.docx` | Quality metrics, identifiers, deadlines, sections, requirements, extracted text appendix |
| Solicitation | `.json` | Complete structured analysis output |
| AI Analysis | `.docx` | Source metadata, model info, full AI findings |
| Audit | `.json` | Complete event history and details |

---

## Audit & Data Handling

- Every search, analysis, and export is recorded with a timestamp, event type, status, and structured details.
- Audit records contain **operational metadata only** — uploaded document contents and API credentials are not intentionally recorded.
- Uploaded files and generated reports are written to temporary directories for download and are not persisted by the application.

---

## Disclaimer

APEX provides preliminary opportunity analysis and document extraction. It does **not** establish eligibility, guarantee awards, or replace a formal bid/no-bid review. Always verify solicitation requirements, amendments, deadlines, security obligations, and submission instructions against the official government documents on [SAM.gov](https://sam.gov/).

---

## License

Licensed under the **Apache License 2.0**. See the [LICENSE](LICENSE) file for details.

---

## About Apes of AI

**Apes of AI** builds AI-powered tools for government contracting intelligence.

- Website: [apesofai.com](https://apesofai.com)
- Live App: [APEX on Hugging Face Spaces](https://huggingface.co/spaces/ApeMaster/apex-op2)
- GitHub: [github.com/ApeMaster](https://github.com/ApeMaster)

