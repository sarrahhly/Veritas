# Veritas — Project Specification & Architecture
**B.Tech CSE Major Project**  
**Core Premise:** *"Signals, never verdicts"*

---

## 1. System Vision & Ethical Boundaries

Veritas is a quantitative financial screening platform for Indian public listed companies. It applies two published, peer-reviewed academic models—**Altman Z-Score** and **Beneish M-Score**—to screen historical financial statements and explains the resulting indicators in plain, objective language.

### Non-Negotiable Disclaimers & Ethics
- **Not a Fraud Detector:** Veritas detects anomalous statistical patterns and financial ratio divergences. An elevated Beneish M-Score reflects earnings aggressiveness or unusual accruals; it does **not** prove intentional fraud or illegal activity.
- **Not a Bankruptcy Predictor:** An elevated Altman Z-Score signal reflects severe liquidity or leverage stress; it does **not** forecast inevitable liquidation, insolvency, or default.
- **Not an Investment Adviser:** Veritas provides no buy, sell, or hold recommendations, price targets, or valuation opinions.
- **Never Merge Scores:** Altman Z and Beneish M measure distinct economic dimensions (solvency/financial distress vs. earnings reporting quality/accruals). They are **never** combined into a synthetic composite score or single rating.

---

## 2. Quantitative Model Specifications

All coefficients and classification thresholds reside in **one versioned constants file** (`veritas_scoring/constants.py`) and are **never calibrated or tuned** to fit backtest samples.

### 2.1. Altman Z-Score (Original 1968 Manufacturing Model)
Applicable strictly to manufacturing and non-financial operating firms.

$$\text{Altman } Z = 1.2 X_1 + 1.4 X_2 + 3.3 X_3 + 0.6 X_4 + 1.0 X_5$$

| Variable | Financial Ratio | Formula / Component |
| :--- | :--- | :--- |
| **$X_1$** | Working Capital / Total Assets | $(\text{Current Assets} - \text{Current Liabilities}) / \text{Total Assets}$ |
| **$X_2$** | Retained Earnings / Total Assets | $\text{Reserves \& Surplus} / \text{Total Assets}$ |
| **$X_3$** | Operating Profitability | $\text{EBIT} / \text{Total Assets} = (\text{PBT} + \text{Interest}) / \text{Total Assets}$ |
| **$X_4$** | Market Leverage Ratio | $\text{Market Value of Equity} / \text{Total Liabilities}$ |
| **$X_5$** | Asset Turnover | $\text{Sales} / \text{Total Assets}$ |

#### Thresholds & Zones:
- **Distress Zone (Elevated Risk):** $Z < 1.81$
- **Grey Zone (Moderate / Indeterminate):** $1.81 \le Z \le 2.99$
- **Safe Zone (Lower Risk):** $Z > 2.99$

#### Applicability Constraints:
- **Banks & NBFCs:** **Strictly Inapplicable** (`incompatible_type`). Financial institutions lack conventional working capital and operate with leverage structures that invalidate Altman ratios.

---

### 2.2. Beneish M-Score (1999 8-Variable Model)
Measures the likelihood of financial statement manipulation / accrual distortion.

$$M = -4.84 + 0.920 \cdot \text{DSRI} + 0.580 \cdot \text{GMI} + 0.404 \cdot \text{AQI} + 0.892 \cdot \text{SGI} + 0.115 \cdot \text{DEPI} - 0.172 \cdot \text{SGAI} - 0.327 \cdot \text{LVGI} + 4.679 \cdot \text{TATA}$$

*(Note: TATA coefficient is $+4.679$; LVGI coefficient is $-0.327$ as established in Beneish 1999 unweighted parameter estimates).*

| Index | Name | Formula |
| :--- | :--- | :--- |
| **DSRI** | Days Sales in Receivables Index | $(\text{Receivables}_t / \text{Sales}_t) / (\text{Receivables}_{t-1} / \text{Sales}_{t-1})$ |
| **GMI** | Gross Margin Index | $[(\text{Sales}_{t-1} - \text{COGS}_{t-1}) / \text{Sales}_{t-1}] / [(\text{Sales}_t - \text{COGS}_t) / \text{Sales}_t]$ |
| **AQI** | Asset Quality Index | $[1 - (\text{CA}_t + \text{NetBlock}_t) / \text{TA}_t] / [1 - (\text{CA}_{t-1} + \text{NetBlock}_{t-1}) / \text{TA}_{t-1}]$ |
| **SGI** | Sales Growth Index | $\text{Sales}_t / \text{Sales}_{t-1}$ |
| **DEPI** | Depreciation Index | $\text{DeprRate}_{t-1} / \text{DeprRate}_t$ where $\text{DeprRate} = \text{Depr} / (\text{NetBlock} + \text{Depr})$ |
| **SGAI** | SG&A Expense Index | $(\text{SGA}_t / \text{Sales}_t) / (\text{SGA}_{t-1} / \text{Sales}_{t-1})$ |
| **LVGI** | Leverage Index | $[(\text{LTD}_t + \text{CL}_t) / \text{TA}_t] / [(\text{LTD}_{t-1} + \text{CL}_{t-1}) / \text{TA}_{t-1}]$ |
| **TATA** | Total Accruals to Total Assets | $(\text{Net Income}_t - \text{CFO}_t) / \text{TA}_t$ |

#### Thresholds & Zones:
- **Elevated Probability:** $M > -1.78$
- **Grey Zone:** $-2.22 \le M \le -1.78$
- **Lower Probability:** $M < -2.22$

#### Applicability Constraints:
- **Requires Complete Prior Year:** All growth/index ratios require year $t-1$. If year $t-1$ is absent or has missing key items, status is strictly `not_computable` (`missing_fields: ["previous_year"]`).

---

## 3. Data Integrity & Non-Imputation Policy

1. **Strict Non-Imputation:** Missing data stays `null` (None/NaN). It is **never** zero-filled, interpolated, or estimated.
2. **Explicit Data Quality States:**
   - `high_quality`: All primary line items present from source statement; standard definitions applied.
   - `partial`: Computed using documented accounting proxies (e.g., COGS proxy for airlines: power & fuel + other manufacturing expenses).
   - `not_computable`: Missing one or more required fields or missing prior-year comparative statement. Score is `null`.
   - `incompatible_type`: Model is structurally inapplicable to the industry/sector (e.g., Banks/NBFCs for Altman Z). Score is `null`.
3. **Audit Trail & Warnings:**
   - Every score record outputs: `status`, `data_quality`, `model_version`, `warnings`, and explicit lists of `missing_fields` or `active_proxies`.

---

## 4. System Architecture & Tech Stack

```
 ┌───────────────────────────────────────────────────────────────┐
 │               Presentation Layer: React + Vite               │
 │    - Dark editorial theme (Fraunces + Schibsted Grotesk)      │
 │    - Threshold bands, zone chips, UV lamp audit visualizer   │
 │    - Recharts for time series & decomposition                 │
 │    - React Three Fiber (Stage II: 3D risk terrain visualizer) │
 └───────────────────────────────┬───────────────────────────────┘
                                 │ REST API (JSON)
 ┌───────────────────────────────▼───────────────────────────────┐
 │                  Application Layer: FastAPI                   │
 │    - Company & statement management                           │
 │    - Screener.in Excel upload & ingestion                     │
 │    - ReportLab PDF generator ("Signals, Never Verdicts")       │
 └───────────────┬───────────────────────────────┬───────────────┘
                 │                               │
 ┌───────────────▼───────────────┐ ┌─────────────▼───────────────┐
 │      Standalone Engine        │ │      Persistence Layer      │
 │       `veritas_scoring`       │ │    SQLAlchemy + PostgreSQL   │
 │   - Pure deterministic math   │ │  - Companies, Statements    │
 │   - Zero web framework deps   │ │  - ModelScores, Backtest    │
 │   - Versioned constants file  │ │  - Audit Logs & Flags       │
 └───────────────────────────────┘ └─────────────────────────────┘
```

---

## 5. Visual Identity & Editorial UI Language

Inherited directly from `dashboard/index_v3.html`:
- **Color Palette:**
  - Background (Ink): `#0D1714`
  - Surface (Sheet): `#13211D`
  - Body Text (Bone): `#E8E2D0`
  - Secondary/Dim: `#A3A596`
  - Brass Borders: `rgba(140, 122, 75, 0.25)` / Solid: `#8C7A4B`
  - Distress / Elevated: `#E8553E` (Red)
  - Grey Zone: `#D9A441` (Amber)
  - Safe / Lower: `#4FB596` (Green)
  - Accents / Focus: `#A78BFA` (Violet)
- **Typography:**
  - Headlines & Narrative: *Fraunces* (editorial serif, optical sizes)
  - Data, Tables & UI: *Schibsted Grotesk* (tabular numerals, crisp legibility)
- **Component Patterns:**
  - Zone Chips: Square indicator with color tokens (`elevated`, `gray`, `lower`, `insuf`).
  - Threshold Bands: Range visualizations mapping score values against academic cutoffs.
  - Inspection & UV Lamp: Visual highlighting for anomaly detection and structural break flags.
