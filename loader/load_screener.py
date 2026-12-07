"""
loader/load_screener.py
=======================
Loads Screener.in Excel exports and produces:
  - data/canonical.csv
  - data/found_missing_report.csv

PARSING RULES (from task spec):
1. Read only the "Data Sheet" tab.
2. Sections: PROFIT & LOSS, BALANCE SHEET, CASH FLOW:, PRICE:, DERIVED:
   Locate each section by its header label in column A, then read the
   "Report Date" row inside that section to get column offsets.
   IGNORE the "Quarters" section entirely.
3. Two rows labelled "Total" exist in BALANCE SHEET:
   - First Total = liabilities total (sum of equity+reserves+borrowings+other_liab)
   - Second Total = assets total (same value, balance sheet identity)
   Keep only the SECOND occurrence as total_assets.
4. Drop columns where the Report Date cell is blank (e.g. Kingfisher's
   leading two blank columns).
5. Never modify raw files.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ROOT = Path(__file__).parent.parent
RAW_DIR = ROOT / "data" / "raw"
DATA_DIR = ROOT / "data"

# Map filename stem -> (file_path, company_name)
# The raw filenames have a quirky double extension.
_FILE_MAP: dict[str, tuple[str, str]] = {
    "bhushan_steel": ("bhushan_steel.xlsx..xlsx", "Bhushan Steel"),
    "kingfisher": ("kingfisher_airlines.xlsx..xlsx", "Kingfisher Airlines"),
    "control": ("JSW_steel.xlsx..xlsx", "JSW Steel"),
}

# ---------------------------------------------------------------------------
# Row-label → canonical snake_case field name mappings
# ---------------------------------------------------------------------------

_PL_LABEL_MAP: dict[str, str] = {
    "sales":               "sales",
    "raw material cost":   "raw_material_cost",
    "change in inventory": "change_in_inventory",
    "power and fuel":      "power_and_fuel",
    "other mfr. exp":      "other_mfr_exp",
    "employee cost":       "employee_cost",
    "selling and admin":   "selling_and_admin",
    "other expenses":      "other_expenses",
    "other income":        "other_income",
    "depreciation":        "depreciation",
    "interest":            "interest",
    "profit before tax":   "profit_before_tax",
    "tax":                 "tax",
    "net profit":          "net_profit",
}

_BS_LABEL_MAP: dict[str, str] = {
    "equity share capital":         "equity_share_capital",
    "reserves":                     "reserves",
    "borrowings":                   "borrowings",
    "other liabilities":            "other_liabilities",
    # "total" → handled specially (take second occurrence = assets total)
    "net block":                    "net_block",
    "capital work in progress":     "cwip",
    "investments":                  "investments",
    "other assets":                 "other_assets",
    "receivables":                  "receivables",
    "inventory":                    "inventory",
    "cash & bank":                  "cash_and_bank",
    "no. of equity shares":         "shares_outstanding",
}

_CF_LABEL_MAP: dict[str, str] = {
    "cash from operating activity": "cfo",
}

_PRICE_LABEL = "price:"
_ADJ_SHARES_LABEL = "adjusted equity shares in cr"

# Required fields for data_quality check
_REQUIRED_FIELDS = [
    "sales", "power_and_fuel", "other_mfr_exp", "employee_cost",
    "selling_and_admin", "other_expenses", "other_income", "depreciation",
    "interest", "profit_before_tax", "net_profit",
    "equity_share_capital", "reserves", "borrowings", "other_liabilities",
    "total_assets", "net_block", "cwip", "investments", "other_assets",
    "receivables", "inventory", "cash_and_bank", "cfo",
]

# Final column order
_COLUMN_ORDER = [
    "company", "fiscal_year", "period_end", "period_months",
    "sales", "raw_material_cost", "change_in_inventory",
    "power_and_fuel", "other_mfr_exp", "employee_cost",
    "selling_and_admin", "other_expenses", "other_income",
    "depreciation", "interest", "profit_before_tax", "tax", "net_profit",
    "equity_share_capital", "reserves", "borrowings", "other_liabilities",
    "total_assets", "net_block", "cwip", "investments", "other_assets",
    "receivables", "inventory", "cash_and_bank",
    "cfo", "price", "shares_outstanding", "adjusted_shares_cr",
    # derived
    "cogs", "current_assets", "current_liabilities", "long_term_debt",
    "retained_earnings", "ebit", "total_liabilities", "working_capital",
    "market_value_equity_cr", "data_quality", "flags",
]

# ---------------------------------------------------------------------------
# Per-company flags (applied after parsing)
# ---------------------------------------------------------------------------

def _build_flags(company: str, fiscal_year: int) -> str:
    """Return the flags string for a given company-year."""
    parts: list[str] = []

    if company == "Bhushan Steel":
        if fiscal_year == 2018:
            parts.append("insolvency year, extreme values")
        elif fiscal_year >= 2019:
            parts.append("post-acquisition, structural break")

    elif company == "Kingfisher Airlines":
        if fiscal_year == 2008:
            parts.append("9-month period; period change/merger, ratios unreliable")
        elif fiscal_year == 2009:
            parts.append("period change/merger, ratios unreliable")
        elif fiscal_year == 2013:
            parts.append("collapse year")

    elif company == "JSW Steel":
        if fiscal_year == 2022:
            parts.append("acquisition-sized jump")
        elif fiscal_year == 2026:
            parts.append("large one-off other income")

    return "; ".join(parts)


# ---------------------------------------------------------------------------
# Core parsing helpers
# ---------------------------------------------------------------------------

def _normalise(label: Any) -> str:
    if label is None:
        return ""
    return str(label).strip().lower()


def _find_section_row(ws, section_label: str) -> int | None:
    """Return 1-based row index where column-A cell matches section_label."""
    nl = _normalise(section_label)
    for i, row in enumerate(ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True), start=1):
        if _normalise(row[0]) == nl:
            return i
    return None


def _read_section(
    ws,
    section_start_row: int,
    section_end_row: int,
    label_map: dict[str, str],
    col_indices: list[int],
    *,
    second_total: bool = False,
) -> dict[str, list[Any]]:
    """
    Read rows from section_start_row+1 to section_end_row (inclusive),
    returning a dict of field_name -> list of values (one per col_index).
    If second_total=True, skip the FIRST row labelled 'total' and capture
    the second as 'total_assets'.
    """
    result: dict[str, list[Any]] = {}
    total_seen = 0

    for i in range(section_start_row + 1, section_end_row + 1):
        row = [ws.cell(i, c + 1).value for c in range(ws.max_column)]
        label_raw = row[0]
        nl = _normalise(label_raw)

        if nl == "total":
            total_seen += 1
            if second_total:
                if total_seen == 2:
                    field = "total_assets"
                    result[field] = [row[ci] for ci in col_indices]
            continue  # always skip for normal label_map (handled above)

        field = label_map.get(nl)
        if field is not None:
            result[field] = [row[ci] for ci in col_indices]

    return result


# ---------------------------------------------------------------------------
# Main loader
# ---------------------------------------------------------------------------

def load_file(key: str) -> pd.DataFrame:
    """
    Load one Screener.in Excel file (identified by key in _FILE_MAP).
    Returns a DataFrame with one row per fiscal year, all columns per spec.
    """
    filename, company = _FILE_MAP[key]
    path = RAW_DIR / filename

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["Data Sheet"]
    max_col = ws.max_column

    # ------------------------------------------------------------------
    # 1) Locate section header rows
    # ------------------------------------------------------------------
    pl_row     = _find_section_row(ws, "PROFIT & LOSS")
    q_row      = _find_section_row(ws, "Quarters")
    bs_row     = _find_section_row(ws, "BALANCE SHEET")
    cf_row     = _find_section_row(ws, "CASH FLOW:")
    price_row  = _find_section_row(ws, "PRICE:")
    derived_row = _find_section_row(ws, "DERIVED:")

    if any(r is None for r in [pl_row, q_row, bs_row, cf_row, price_row]):
        raise ValueError(f"{filename}: could not find all section headers. "
                         f"pl={pl_row} q={q_row} bs={bs_row} cf={cf_row} price={price_row}")

    # ------------------------------------------------------------------
    # 2) Read the P&L Report Date row (row immediately after pl_row)
    #    This is pl_row + 1 (1-based). The row after 'PROFIT & LOSS' is 'Report Date'.
    # ------------------------------------------------------------------
    pl_dates_row_idx = pl_row + 1   # 1-based row index of Report Date row in P&L section
    bs_dates_row_idx = bs_row + 1   # same for Balance Sheet

    def _get_dates(dates_row_idx: int) -> list[Any]:
        return [ws.cell(dates_row_idx, c).value for c in range(1, max_col + 1)]

    pl_dates = _get_dates(pl_dates_row_idx)
    bs_dates = _get_dates(bs_dates_row_idx)

    # ------------------------------------------------------------------
    # 3) Identify valid column indices (0-based) by non-blank Report Date
    #    in P&L section. Drop any column whose date is None.
    # ------------------------------------------------------------------
    col_indices: list[int] = []   # 0-based col indices with valid dates
    dates_for_cols: list[Any] = []

    for ci, d in enumerate(pl_dates):
        if d is not None and ci < max_col:
            col_indices.append(ci)
            dates_for_cols.append(d)

    # ------------------------------------------------------------------
    # 4) Parse each section
    # ------------------------------------------------------------------
    # P&L (rows pl_row+1 to q_row-1, but first row is dates)
    # Actually the Report Date row IS row pl_row+1. Data rows start at pl_row+2.
    # Section ends just before Quarters section.
    pl_data = _read_section(
        ws,
        section_start_row=pl_dates_row_idx,   # start reading AFTER the Report Date row
        section_end_row=q_row - 1,
        label_map=_PL_LABEL_MAP,
        col_indices=col_indices,
    )

    # BALANCE SHEET (rows bs_row+1 to cf_row-1, first row is dates)
    # Use second_total=True to grab the assets total
    bs_data = _read_section(
        ws,
        section_start_row=bs_dates_row_idx,   # start AFTER Balance Sheet Report Date row
        section_end_row=cf_row - 1,
        label_map=_BS_LABEL_MAP,
        col_indices=col_indices,
        second_total=True,
    )

    # CASH FLOW (rows cf_row+1 to price_row-1, second row is dates)
    cf_dates_row_idx = cf_row + 1  # row immediately after CASH FLOW: header = Report Date
    cf_data = _read_section(
        ws,
        section_start_row=cf_dates_row_idx,
        section_end_row=price_row - 1,
        label_map=_CF_LABEL_MAP,
        col_indices=col_indices,
    )

    # PRICE row (single data row, same row as "PRICE:")
    price_vals = [ws.cell(price_row, ci + 1).value for ci in col_indices]

    # Adjusted shares (row = derived_row + 1 if derived_row exists)
    adj_shares_vals: list[Any] = [None] * len(col_indices)
    if derived_row is not None:
        adj_row_idx = derived_row + 1
        if adj_row_idx <= ws.max_row:
            raw = [ws.cell(adj_row_idx, ci + 1).value for ci in col_indices]
            adj_label = _normalise(ws.cell(adj_row_idx, 1).value)
            if adj_label == _ADJ_SHARES_LABEL:
                adj_shares_vals = raw

    # ------------------------------------------------------------------
    # 5) Build rows
    # ------------------------------------------------------------------
    rows = []
    n = len(col_indices)

    for idx in range(n):
        period_end = dates_for_cols[idx]
        if not hasattr(period_end, "year"):
            # If somehow not a datetime, skip
            continue

        fiscal_year = period_end.year
        flags_str = _build_flags(company, fiscal_year)

        # period_months: Kingfisher FY2008 = 9, all others = 12
        if company == "Kingfisher Airlines" and fiscal_year == 2008:
            period_months = 9
        else:
            period_months = 12

        def _v(d: dict, field: str) -> Any:
            lst = d.get(field)
            if lst is None:
                return None
            val = lst[idx]
            # Return None if blank
            return val if val is not None else None

        # Raw fields
        sales              = _v(pl_data, "sales")
        raw_material_cost  = _v(pl_data, "raw_material_cost")
        change_in_inventory= _v(pl_data, "change_in_inventory")
        power_and_fuel     = _v(pl_data, "power_and_fuel")
        other_mfr_exp      = _v(pl_data, "other_mfr_exp")
        employee_cost      = _v(pl_data, "employee_cost")
        selling_and_admin  = _v(pl_data, "selling_and_admin")
        other_expenses     = _v(pl_data, "other_expenses")
        other_income       = _v(pl_data, "other_income")
        depreciation       = _v(pl_data, "depreciation")
        interest           = _v(pl_data, "interest")
        profit_before_tax  = _v(pl_data, "profit_before_tax")
        tax                = _v(pl_data, "tax")
        net_profit         = _v(pl_data, "net_profit")

        equity_share_capital = _v(bs_data, "equity_share_capital")
        reserves           = _v(bs_data, "reserves")
        borrowings         = _v(bs_data, "borrowings")
        other_liabilities  = _v(bs_data, "other_liabilities")
        total_assets       = _v(bs_data, "total_assets")
        net_block          = _v(bs_data, "net_block")
        cwip               = _v(bs_data, "cwip")
        investments        = _v(bs_data, "investments")
        other_assets       = _v(bs_data, "other_assets")
        receivables        = _v(bs_data, "receivables")
        inventory          = _v(bs_data, "inventory")
        cash_and_bank      = _v(bs_data, "cash_and_bank")
        shares_outstanding = _v(bs_data, "shares_outstanding")

        cfo                = _v(cf_data, "cfo")
        price              = price_vals[idx]
        adjusted_shares_cr = adj_shares_vals[idx]

        # ------------------------------------------------------------------
        # 6) Derived columns
        # ------------------------------------------------------------------
        # COGS
        extra_flags: list[str] = []
        if company == "Kingfisher Airlines":
            # raw_material_cost and change_in_inventory not reported
            # Use proxy: cogs = power_and_fuel + other_mfr_exp
            if power_and_fuel is not None and other_mfr_exp is not None:
                cogs = power_and_fuel + other_mfr_exp
            else:
                cogs = None
            data_quality_base = "uses proxy"
        else:
            if (raw_material_cost is not None and change_in_inventory is not None
                    and power_and_fuel is not None and other_mfr_exp is not None):
                cogs = raw_material_cost - change_in_inventory + power_and_fuel + other_mfr_exp
            else:
                cogs = None
            data_quality_base = "complete"

        current_assets    = other_assets
        current_liabilities = other_liabilities
        long_term_debt    = borrowings
        retained_earnings = reserves
        ebit = (
            profit_before_tax + interest
            if profit_before_tax is not None and interest is not None
            else None
        )
        total_liabilities = (
            borrowings + other_liabilities
            if borrowings is not None and other_liabilities is not None
            else None
        )
        working_capital = (
            other_assets - other_liabilities
            if other_assets is not None and other_liabilities is not None
            else None
        )

        # market_value_equity_cr
        if adjusted_shares_cr is not None:
            mvec = (
                price * adjusted_shares_cr
                if price is not None
                else None
            )
        else:
            # fallback: use shares_outstanding / 10_000_000
            if shares_outstanding is not None:
                adj_so = shares_outstanding / 10_000_000
                extra_flags.append("share count fallback")
                mvec = price * adj_so if price is not None else None
            else:
                mvec = None

        # data_quality
        # Check required fields
        req_vals = {
            "sales": sales,
            "power_and_fuel": power_and_fuel,
            "other_mfr_exp": other_mfr_exp,
            "employee_cost": employee_cost,
            "selling_and_admin": selling_and_admin,
            "other_expenses": other_expenses,
            "other_income": other_income,
            "depreciation": depreciation,
            "interest": interest,
            "profit_before_tax": profit_before_tax,
            "net_profit": net_profit,
            "equity_share_capital": equity_share_capital,
            "reserves": reserves,
            "borrowings": borrowings,
            "other_liabilities": other_liabilities,
            "total_assets": total_assets,
            "net_block": net_block,
            "cwip": cwip,
            "investments": investments,
            "other_assets": other_assets,
            "receivables": receivables,
            "inventory": inventory,
            "cash_and_bank": cash_and_bank,
            "cfo": cfo,
        }
        any_missing = any(v is None for v in req_vals.values())
        if any_missing:
            data_quality = "insufficient"
        else:
            data_quality = data_quality_base

        # Combine flags
        base_flag = flags_str
        if extra_flags:
            all_flags = ([base_flag] if base_flag else []) + extra_flags
            final_flags = "; ".join(all_flags)
        else:
            final_flags = base_flag

        row = {
            "company":              company,
            "fiscal_year":          fiscal_year,
            "period_end":           period_end.date() if hasattr(period_end, "date") else period_end,
            "period_months":        period_months,
            "sales":                sales,
            "raw_material_cost":    raw_material_cost,
            "change_in_inventory":  change_in_inventory,
            "power_and_fuel":       power_and_fuel,
            "other_mfr_exp":        other_mfr_exp,
            "employee_cost":        employee_cost,
            "selling_and_admin":    selling_and_admin,
            "other_expenses":       other_expenses,
            "other_income":         other_income,
            "depreciation":         depreciation,
            "interest":             interest,
            "profit_before_tax":    profit_before_tax,
            "tax":                  tax,
            "net_profit":           net_profit,
            "equity_share_capital": equity_share_capital,
            "reserves":             reserves,
            "borrowings":           borrowings,
            "other_liabilities":    other_liabilities,
            "total_assets":         total_assets,
            "net_block":            net_block,
            "cwip":                 cwip,
            "investments":          investments,
            "other_assets":         other_assets,
            "receivables":          receivables,
            "inventory":            inventory,
            "cash_and_bank":        cash_and_bank,
            "cfo":                  cfo,
            "price":                price,
            "shares_outstanding":   shares_outstanding,
            "adjusted_shares_cr":   adjusted_shares_cr,
            # derived
            "cogs":                 cogs,
            "current_assets":       current_assets,
            "current_liabilities":  current_liabilities,
            "long_term_debt":       long_term_debt,
            "retained_earnings":    retained_earnings,
            "ebit":                 ebit,
            "total_liabilities":    total_liabilities,
            "working_capital":      working_capital,
            "market_value_equity_cr": mvec,
            "data_quality":         data_quality,
            "flags":                final_flags,
        }
        rows.append(row)

    df = pd.DataFrame(rows)
    # Sort by fiscal_year ascending
    df = df.sort_values("fiscal_year").reset_index(drop=True)
    # Reorder columns
    existing = [c for c in _COLUMN_ORDER if c in df.columns]
    extras = [c for c in df.columns if c not in _COLUMN_ORDER]
    df = df[existing + extras]
    return df


def load_all() -> pd.DataFrame:
    """Load all three companies and concatenate into one DataFrame."""
    frames = []
    for key in _FILE_MAP:
        df = load_file(key)
        frames.append(df)
    combined = pd.concat(frames, ignore_index=True)
    # Sort by company then fiscal_year
    combined = combined.sort_values(["company", "fiscal_year"]).reset_index(drop=True)
    return combined


def build_found_missing_report(df: pd.DataFrame) -> pd.DataFrame:
    """
    For each company-year, list fields that are blank (None/NaN).
    Returns a DataFrame with columns: company, fiscal_year, missing_fields.
    """
    # Fields to check for missingness
    fields_to_check = [c for c in df.columns
                       if c not in ("company", "fiscal_year", "period_end",
                                    "period_months", "flags", "data_quality",
                                    "cogs", "current_assets", "current_liabilities",
                                    "long_term_debt", "retained_earnings", "ebit",
                                    "total_liabilities", "working_capital",
                                    "market_value_equity_cr")]

    rows = []
    for _, row in df.iterrows():
        missing = []
        present = []
        for f in fields_to_check:
            val = row.get(f)
            if val is None or (isinstance(val, float) and pd.isna(val)):
                missing.append(f)
            else:
                present.append(f)
        rows.append({
            "company":       row["company"],
            "fiscal_year":   row["fiscal_year"],
            "missing_fields": "; ".join(missing) if missing else "",
            "present_fields": "; ".join(present),
        })
    return pd.DataFrame(rows)


def save_outputs(df: pd.DataFrame) -> None:
    """Save canonical.csv and found_missing_report.csv."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    canonical_path = DATA_DIR / "canonical.csv"
    df.to_csv(canonical_path, index=False)
    print(f"Saved: {canonical_path}")

    fm = build_found_missing_report(df)
    fm_path = DATA_DIR / "found_missing_report.csv"
    fm.to_csv(fm_path, index=False)
    print(f"Saved: {fm_path}")


if __name__ == "__main__":
    df = load_all()
    save_outputs(df)
    print(f"\nTotal rows: {len(df)}")
    print(df[["company", "fiscal_year", "period_end", "data_quality"]].to_string(index=False))
