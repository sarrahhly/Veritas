# Veritas

**Explainable forensic accounting screening for Indian listed companies**

> **Disclaimer:** Screening signal, not investment advice. Nothing here is a fraud finding or a bankruptcy verdict.

---

## Overview

Veritas is a full-stack academic financial screening platform built to replace ad-hoc spreadsheet ratio checks with deterministic, auditable, and strictly unmerged model evaluation. It computes two published accounting models independently using their fixed academic coefficients (`MODEL_VERSION = "veritas-0.1.0"`):

1. **Altman Z-Score (1968)** — Corporate distress indicator across `X1`–`X5` (`Z < 1.81` Distress, `1.81 <= Z <= 2.99` Gray, `Z > 2.99` Safe).
2. **Beneish M-Score (1999)** — Eight-variable accrual & index screening model (`DSRI`, `GMI`, `AQI`, `SGI`, `DEPI`, `SGAI`, `LVGI`, and a documented **cash-flow variant** of `TATA = (Net Profit - CFO) / Total Assets`; `M > -1.78` Elevated, `-2.22 <= M <= -1.78` Gray, `M < -2.22` Lower Risk).

Every statement passes through two non-negotiable guardrails before scoring:
- **Gate 1 (Sector Applicability):** Standard Altman Z-Score is withheld for banks, NBFCs, insurance, and financial-service firms (`incompatible_type` -> SQL `NULL`).
- **Gate 2 (Strict Non-Imputation):** Missing fields, missing prior-year (`t-1`) rows for Beneish, or invalid denominators are never zero-filled; they return `not_computable` with explicit missing-field provenance.

The database (`veritas.db`, `92 KB`) currently covers **`8` Indian companies**, **`45` company-years**, and **`90` score rows**, pairing every score with same-year sector risk percentiles, prior/current ratio driver tables, Beginner/Technical explanations, ReportLab PDF audit dossiers ([sample dossier](docs/sample_bhushan_steel_report.pdf)), and WCAG 2.0 Level AA accessible 3D + 2D working-paper views.

---

## Screenshots

| Screened Companies Ledger | Unmerged Dual-Score Company Profile |
| --- | --- |
| ![Landing Ledger](docs/assets/landing.png) | ![Company Profile](docs/assets/company_profile.png) |

| 3D Time-Travel Risk Terrain (+ 2D Table) | Sector Peer Cohort Comparison (+ 2D Table) |
| --- | --- |
| ![Time-Travel 3D](docs/assets/time_travel_3d.png) | ![Sector Comparison 3D](docs/assets/sector_comparison_3d.png) |

| Retrospective Case Studies & Backtest (`N = 6`) |
| --- |
| ![Case Studies and Backtest](docs/assets/case_studies_backtest.png) |

---

## Tech Stack

- **Scoring Engine:** Python `3.14+`, `veritas_engine` (pure deterministic package with zero web dependencies)
- **Backend & Database:** FastAPI, Uvicorn, SQLAlchemy ORM, SQLite (`WAL` mode; PostgreSQL-compatible via `DATABASE_URL`), Pydantic, ReportLab (`veritas_api/pdf_report.py`), `pandas`, `openpyxl`, `yfinance`
- **Frontend & 3D:** React `19`, Vite `8`, Tailwind CSS `4`, Recharts, Three.js / React Three Fiber / Drei
- **Testing & Accessibility:** `pytest`, Playwright (`@playwright/test`), `@axe-core/playwright`

---

## Project Structure

```text
veritas/
├── veritas_engine/    # Pure Python Altman Z, Beneish M (CF-TATA), gates, percentiles, explanations
├── veritas_api/       # FastAPI REST endpoints, SQLAlchemy ORM, CSV/yfinance ingest, ReportLab PDF
├── veritas_scoring/   # Batch scoring package wired to canonical CSV outputs
├── loader/            # Screener.in XLSX/CSV parser -> canonical.csv
├── backtest/          # Retrospective 6-company case-study & control backtest runner
├── frontend/          # React 19 + Vite + Tailwind + Three.js web UI and Playwright tests
├── data/              # Raw Screener.in workbooks (data/raw/) and normalized canonical.csv
├── docs/              # Sample exported PDF, SRS reference, and README screenshots
├── tests/             # pytest suite (53 tests across engine, scoring, loader, backtest, API)
├── scripts/           # Report diagram, compliance, and dataset utilities
├── events.json        # Backtest milestone registry (5 distress/fraud cases + 1 control)
├── veritas.db         # Pre-seeded SQLite DB (92 KB; includes 5 yfinance Tata Steel rows)
├── requirements.txt   # Python dependencies
└── .env.example       # Placeholder environment variables
```

---

## Setup & Running Locally

### Prerequisites
- Python `3.10+` (verified on Python `3.14.4`)
- Node.js `18+` and `npm`

### 1. Backend Setup (FastAPI)

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env  # optional; defaults to local sqlite:///./veritas.db
uvicorn veritas_api.main:app --host 127.0.0.1 --port 8000
```

API interactive docs will be available at `http://127.0.0.1:8000/docs` and health check at `http://127.0.0.1:8000/api/health`.

> **Note on `veritas.db`:** `veritas.db` (`92 KB`) is committed in the repository because `python -m veritas_api.seed` rebuilds only the `39` canonical rows from `data/canonical.csv` plus the `1` `DHFL` (`nbfc`) demonstration row (`7` companies / `40` years), whereas the `5` Tata Steel peer rows were ingested from `yfinance`. If you remove `veritas.db` and start fresh without `yfinance`, you can re-seed the `7` core offline entities with:
> ```bash
> python -m veritas_api.seed
> ```

### 2. Frontend Setup (React + Vite)

Open a second terminal while the backend runs on port `8000`:

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` in your browser. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

To create a production build:

```bash
cd frontend
npm run build
```

---

## Running Tests

### Backend & Engine Tests (`pytest` — 53 tests)

```bash
# From project root with venv activated:
pytest tests/ -v
```

Covers pure formula verification against published & hand-worked Altman/Beneish examples, NBFC sector blocking, non-imputation null guarantees, loader parsing, backtest contingency metrics, API endpoints, and ReportLab PDF generation.

### Frontend E2E Tests (Playwright — 13 specs)

With both FastAPI (`:8000`) and Vite (`:5173`) running:

```bash
cd frontend
npx playwright test --reporter=list
```

### Full Walkthrough, WCAG AA Accessibility (`axe-core`) & 3D Stress Audit

Automatically launches/connects to backend + frontend and verifies `18` viewport loads (`1440px` & `375px`), `axe-core` WCAG 2.0 AA checks, and `15` consecutive 3D navigation cycles:

```bash
node frontend/verify_all.mjs all
```

---

## Backtest & Honest Limitations

- **Small sample (`N = 6`):** Only `5` distress/misstatement cases (`Bhushan Steel`, `Kingfisher Airlines`, `Amtek Auto`, `Cox & Kings`, `Satyam Computer Services`) and `1` healthy control (`JSW Steel`) are evaluated; raw contingency counts (`TP`, `FP`, `FN`, `TN`) are reported without precision/recall/F1, and no false-alarm rate can be estimated from a single control.
- **Headline results (`Elevated Only`):**
  - Altman Z (`Z < 1.81`): `4` of `5` caught (`FN = 1` on Satyam due to fabricated cash balances; `FP = 1` on JSW Steel due to cyclical leverage).
  - Beneish M (`M > -1.78`, cash-flow `TATA` variant): `3` of `5` caught (`TN = 1` on JSW Steel; `FN = 2` on debt-distress cases Amtek Auto and Cox & Kings).
- **Cash-flow `TATA` comparability:** Because current maturities of long-term debt and income tax payable are absent in the canonical schema, `TATA` uses `(Net Profit - CFO) / Total Assets` with Beneish's `+4.679` weight; scores are not strictly comparable to original balance-sheet accrual M-Scores, and deeply loss-making distress firms can score strongly negative (`"lower"` risk zone) during collapse years.

---

## Documentation

- [Software Requirements Specification (SRS)](docs/veritas_srs_ref.docx)
- [Sample Exported PDF Audit Dossier (Bhushan Steel)](docs/sample_bhushan_steel_report.pdf)
- [Engineering Assumptions](assumptions.md) | [System Specification](spec.md)

---

*Screening signal, not investment advice. Nothing here is a fraud finding or a bankruptcy verdict.*
