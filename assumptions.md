# ASSUMPTIONS.md
# Veritas Financial Data Loader — Assumptions & Design Decisions

This file documents every assumption, proxy, and design decision made in
`loader/load_screener.py`. It is append-only: new discoveries are added at
the bottom.

---

## 1. File Identification

| Key used in code | Actual filename on disk               | Company name used in output |
|------------------|---------------------------------------|-----------------------------|
| `bhushan_steel`  | `bhushan_steel.xlsx..xlsx`            | Bhushan Steel               |
| `kingfisher`     | `kingfisher_airlines.xlsx..xlsx`      | Kingfisher Airlines         |
| `control`        | `JSW_steel.xlsx..xlsx`                | JSW Steel                   |

The raw filenames carry a double extension (`.xlsx..xlsx`). The loader reads
them as-is and never renames or modifies them.

---

## 2. Sheet Selection

Only the **"Data Sheet"** tab is read from each workbook. All other tabs
(Profit & Loss, Quarters, Balance Sheet, Cash Flow, Customisation) are
ignored. This is consistent with the Screener.in v2.1 export format.

---

## 3. Section Layout (row structure)

Every Data Sheet follows a fixed layout:

| Row range   | Content                    |
|-------------|----------------------------|
| 1–14        | Metadata (company name, version, current price, …) |
| 15          | `PROFIT & LOSS` header     |
| 16          | Annual Report Dates (P&L)  |
| 17–39       | Annual P&L line items      |
| 40          | `Quarters` header          |
| 41–54       | Quarterly data — **IGNORED** |
| 55          | `BALANCE SHEET` header     |
| 56          | Annual Report Dates (BS)   |
| 57–79       | Annual BS line items       |
| 80          | `CASH FLOW:` header        |
| 81          | Annual Report Dates (CF)   |
| 82–85       | Annual CF line items       |
| 90          | `PRICE:` — historical stock prices |
| 92          | `DERIVED:` header          |
| 93          | `Adjusted Equity Shares in Cr` |

All row numbers are 1-based. The loader locates section headers by scanning
column A for exact label matches (case-insensitive after strip).

---

## 4. Blank-Column Filtering

Any column whose Report Date cell (in the P&L section, row 16) is `None` /
blank is **dropped**. This handles:

- **Kingfisher Airlines**: columns B and C (0-based indices 1 and 2) are
  blank; data begins at column D. The eight annual periods are in columns
  D–K (0-based indices 3–10).
- **Bhushan Steel / JSW Steel**: all 10 data columns start at column B
  (0-based index 1).

---

## 5. Handling the Two "Total" Rows in BALANCE SHEET

The Balance Sheet section contains **two rows both labelled "Total"**:
1. First `Total` — sum of liabilities side (Equity + Reserves + Borrowings + Other Liabilities).
2. Second `Total` — sum of assets side (Net Block + CWIP + Investments + Other Assets). The two values are identical by accounting identity.

The loader skips the first `Total` and captures the second as **`total_assets`**.

---

## 6. Period Months

All rows have `period_months = 12` **except** Kingfisher Airlines FY2008,
which has `period_months = 9`. This reflects the company's change of
fiscal year-end from June 30 to March 31: the 9-month stub period ran from
1 July 2007 to 31 March 2008 (Report Date = 31-Mar-2008, fiscal_year = 2008).

---

## 7. fiscal_year Definition

`fiscal_year` = the **calendar year of the period_end date** (i.e.,
`period_end.year`). Examples:
- 31-Mar-2012 → fiscal_year = 2012
- 30-Jun-2006 → fiscal_year = 2006 (Kingfisher)

---

## 8. COGS Proxy for Kingfisher Airlines

Kingfisher Airlines does not report Raw Material Cost or Change in Inventory
in the Screener.in export (those cells are blank for all years).

**Proxy used**: `cogs = power_and_fuel + other_mfr_exp`

This is the only COGS proxy applied. For all rows where this proxy is active,
`data_quality` is set to `"uses proxy"`.

For all other companies the standard formula is used:
`cogs = raw_material_cost - change_in_inventory + power_and_fuel + other_mfr_exp`

---

## 9. Data Quality Classification

| Value           | Condition                                                              |
|-----------------|------------------------------------------------------------------------|
| `"complete"`    | All required fields present; no non-standard proxy used               |
| `"uses proxy"`  | At least one proxy applied (currently: Kingfisher COGS)               |
| `"insufficient"`| At least one required field is blank (None/NaN)                       |

Required fields checked: `sales`, `power_and_fuel`, `other_mfr_exp`,
`employee_cost`, `selling_and_admin`, `other_expenses`, `other_income`,
`depreciation`, `interest`, `profit_before_tax`, `net_profit`,
`equity_share_capital`, `reserves`, `borrowings`, `other_liabilities`,
`total_assets`, `net_block`, `cwip`, `investments`, `other_assets`,
`receivables`, `inventory`, `cash_and_bank`, `cfo`.

Note: `tax` is intentionally **not** in the required-fields list because it
is blank in some years (by design in the source data).

---

## 10. Market Value of Equity

`market_value_equity_cr = price × adjusted_shares_cr`

If `adjusted_shares_cr` is blank for a particular year:
- Fallback: `adjusted_shares_cr = shares_outstanding / 10,000,000`
- The flag `"share count fallback"` is appended to that row's `flags` column.
- The data is **not** written back to `adjusted_shares_cr`; the fallback is
  used only for computing `market_value_equity_cr`.

Observed case: Kingfisher Airlines FY2006 has no Adjusted Equity Shares in Cr.

---

## 11. Flags

Flags are semicolon-separated strings. The following flags are set exactly
as specified:

| Company          | Condition              | Flag text                                          |
|------------------|------------------------|----------------------------------------------------|
| Bhushan Steel    | fiscal_year == 2018    | `insolvency year, extreme values`                  |
| Bhushan Steel    | fiscal_year >= 2019    | `post-acquisition, structural break`               |
| Kingfisher Airlines | fiscal_year == 2008 | `9-month period; period change/merger, ratios unreliable` |
| Kingfisher Airlines | fiscal_year == 2009 | `period change/merger, ratios unreliable`          |
| Kingfisher Airlines | fiscal_year == 2013 | `collapse year`                                    |
| JSW Steel        | fiscal_year == 2022    | `acquisition-sized jump`                           |
| JSW Steel        | fiscal_year == 2026    | `large one-off other income`                       |

Additionally, the flag `"share count fallback"` is appended when the
adjusted_shares_cr fallback (§10) is used.

---

## 12. Missing Values — Non-Imputation Policy

**No missing value is ever filled** with 0, an estimate, or any other
substitute. A blank in the source Excel remains `None` / `NaN` in the
output CSV. This applies to:
- `tax` (blank in several Kingfisher and some Bhushan Steel years)
- `investments` (blank for Kingfisher FY2008 onward)
- `raw_material_cost` and `change_in_inventory` (blank for all Kingfisher
  years — treated as the "proxy" case in §8, not zero-filled)
- Any other field that is absent from the source

---

## 13. Derived Column Definitions

| Derived column           | Formula                                        |
|--------------------------|------------------------------------------------|
| `cogs`                   | See §8                                         |
| `current_assets`         | `= other_assets`                               |
| `current_liabilities`    | `= other_liabilities`                          |
| `long_term_debt`         | `= borrowings`                                 |
| `retained_earnings`      | `= reserves`                                   |
| `ebit`                   | `= profit_before_tax + interest`               |
| `total_liabilities`      | `= borrowings + other_liabilities`             |
| `working_capital`        | `= other_assets - other_liabilities`           |
| `market_value_equity_cr` | See §10                                        |

---

## 14. Observed Data Quirks (for audit trail)

- **Bhushan Steel FY2018 (insolvency year)**: PBT = −28,888 Cr, extremely
  negative. Passed PBT reconciliation at diff = 0.00.
- **JSW Steel FY2022**: very large jump in sales (146,371 vs 79,839 the year
  before), flagged as `"acquisition-sized jump"`.
- **JSW Steel FY2026**: `other_income` is unusually large relative to prior
  years, flagged as `"large one-off other income"`.
- **Kingfisher FY2006**: `adjusted_shares_cr` is blank; share count fallback
  used for market_value_equity_cr.
- **All Kingfisher years from FY2008 onward**: `investments` is blank (None)
  in source data. Data quality marked `"insufficient"` for years where other
  required fields are also blank.

---

## 15. Special-year Flags — Rationale

This section documents *why* each special-year flag exists so that downstream
analysis can handle the affected rows appropriately.

### Bhushan Steel — FY2018: `insolvency year, extreme values`

Bhushan Steel & Power Ltd was admitted to the National Company Law Tribunal
(NCLT) insolvency process under the IBC in July 2017. The FY2018 annual
accounts (year ending 31-Mar-2018) reflect massive one-off impairments,
interest accruals, and write-downs, producing a PBT of −₹28,888 Cr on sales
of only ₹18,199 Cr. Ratios derived from this year (leverage, margins, returns)
are not comparable with any other year and should be treated as outliers.

### Bhushan Steel — FY2019 onwards: `post-acquisition, structural break`

Tata Steel acquired Bhushan Steel in May 2018 and renamed it Tata Steel BSL
Ltd. From FY2019 the entity has a different ownership structure, cost base,
and balance sheet composition. Time-series continuity is broken; do not
combine pre- and post-acquisition years in trend analysis without adjustment.

### Kingfisher Airlines — FY2008: `9-month period; period change/merger, ratios unreliable`

Kingfisher changed its fiscal year-end from 30 June to 31 March. The FY2008
accounts cover only 9 months (1 Jul 2007 – 31 Mar 2008), which is confirmed
by the `period_months = 9` in the data. The flag also notes a period
change/merger — a merger with Air Deccan around this time is the widely cited
explanation, but this has **not been verified against the annual report or a
primary source**. For presentations: flagged as an unusual year, cause to be
verified.

### Kingfisher Airlines — FY2009: `period change/merger, ratios unreliable`

FY2009 is the first full 12-month year under the new March year-end, which
follows the stub period in FY2008. The flag carries over the merger/period
change warning. The specific reason ratios remain unreliable in FY2009 (e.g.
ongoing integration activity) has **not been verified against the annual
report or a primary source**. For presentations: flagged as an unusual year,
cause to be verified.

### Kingfisher Airlines — FY2013: `collapse year`

Kingfisher's operating licence was suspended by the DGCA in October 2012.
FY2013 (Apr 2012 – Mar 2013) records revenue of only ₹495 Cr (vs ₹5,469 Cr
the prior year) as flights effectively ceased. The balance sheet reflects
massive accumulated losses and near-zero operational activity. All financial
ratios are uninformative.

### JSW Steel — FY2022: `acquisition-sized jump`

Revenue jumped from ₹79,839 Cr (FY2021) to ₹146,371 Cr (FY2022) — an 83%
increase — which is confirmed arithmetic from the data. The flag label
"acquisition-sized jump" is the prescribed text; a JSW Steel acquisition of
Bhushan Power & Steel assets is the widely cited explanation. However, this
has **not been verified against the annual report or a primary source**.
For presentations: flagged as an unusual year (large inorganic-looking revenue
jump), cause to be verified.

### JSW Steel — FY2026: `large one-off other income`

Other Income for FY2026 is significantly elevated relative to adjacent years —
this is directly observable in the data. **The specific cause is unknown**;
no annual report or news source has been checked. For presentations: flagged
as an unusual year (unusually large other income), cause to be verified.

---

## 16. Limitations

The following limitations apply to the data and the loader. They are recorded
here to prevent misuse rather than to indicate defects.

1. **Screener.in export format only.**  
   The loader is hard-wired to the Screener.in v2.1 Data Sheet layout (fixed
   row positions for section headers, 10 annual columns, specific label
   strings). It will break silently or raise an error if the export format
   changes (e.g. a v3.0 template with additional rows).

2. **Annual data only; quarterly data deliberately excluded.**  
   The "Quarters" section is ignored. No quarterly time-series can be derived
   from the output CSV.

3. **Consolidated vs. standalone varies by company.**  
   Bhushan Steel and JSW Steel exports are consolidated accounts (Screener
   shows a Consolidated/Standalone toggle and defaults to consolidated for
   those companies — not separately verified per annual report, but consistent
   with Screener's documented behaviour for companies that file consolidated
   statements).  
   **Kingfisher Airlines is standalone only.** The Screener page for Kingfisher
   (https://www.screener.in/company/KFA/, BSE code 532747, checked
   2026-10-27) shows no Consolidated/Standalone toggle — only one set of
   figures is available, which Screener's search results describe as standalone.
   The data in `kingfisher_airlines.xlsx..xlsx` therefore reflects standalone
   accounts. If Kingfisher ever filed consolidated statements, they are not
   available on this platform.

4. **Price is a point-in-time snapshot, not a period average.**  
   The `PRICE:` row in the Data Sheet holds the share price at the time the
   Excel was downloaded (or as of the report date used by Screener.in). It is
   **not** the average price over the fiscal year, nor the closing price on the
   exact period_end date. `market_value_equity_cr` derived from it should be
   treated as an approximation.

5. **current_assets / current_liabilities are proxies.**  
   Screener.in does not decompose assets or liabilities by maturity in the
   Data Sheet. `other_assets` is used as a proxy for current assets and
   `other_liabilities` for current liabilities, consistent with ASSUMPTIONS.md
   §13. This will overstate or understate true working capital where
   non-current items are material (e.g. long-term prepayments, deferred tax).

6. **Kingfisher COGS is a partial proxy.**  
   Because raw material cost and change in inventory are not reported for
   Kingfisher, the COGS proxy (`power_and_fuel + other_mfr_exp`) excludes
   aircraft fuel purchase cost classification nuances and any inventory build.
   Gross margin calculations for Kingfisher are not comparable with the steel
   companies.

7. **No currency conversion or inflation adjustment.**  
   All monetary values are in Indian Rupees (₹ Crore) as reported. No
   adjustment for inflation or exchange rates is applied.

8. **Adjusted shares may lag reported shares.**  
   `adjusted_shares_cr` in the DERIVED section is maintained by Screener.in
   and reflects adjustments for bonuses, splits, and rights at the time of
   export. Historical values may not exactly match what was reported in the
   original annual reports if the export was refreshed after a subsequent
   corporate action.

9. **Data for FY2019–2021 (Bhushan Steel) reflects Tata Steel BSL.**  
   Although the rows are labelled "Bhushan Steel" for continuity, the economic
   entity from FY2019 is Tata Steel BSL Ltd. Revenue, cost structure, and
   balance sheet are materially different from the pre-insolvency Bhushan
   Steel entity. The flag `"post-acquisition, structural break"` marks these
   rows but does not prevent their inclusion.

10. **No forward-looking data.**  
    The loader captures historical actuals only. Analyst estimates, guidance,
    or consensus forecasts are not in scope.
