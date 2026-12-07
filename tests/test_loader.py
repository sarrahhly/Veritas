"""
tests/test_loader.py
====================
Pytest tests for the Screener.in data loader.

Tests:
1. Loader runs on all 3 files without crashing and produces rows for each company.
2. Row counts: Bhushan Steel 10, JSW Steel 10, Kingfisher Airlines 8.
3. PBT reconciliation (within tolerance 1.0); lists every failure.
4. Balance sheet identity (within tolerance 1.0); lists every failure.
5. Kingfisher FY2008 has period_months=9; all other rows have 12.
"""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
import pytest

from loader.load_screener import load_all, load_file


# ---------------------------------------------------------------------------
# Shared fixture: load all data once
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def canonical() -> pd.DataFrame:
    return load_all()


# ---------------------------------------------------------------------------
# Test 1: Loader runs without crashing and produces rows for each company
# ---------------------------------------------------------------------------

def test_loader_runs_all_files():
    """Loader must run on all 3 files without raising an exception."""
    df_bs  = load_file("bhushan_steel")
    df_kf  = load_file("kingfisher")
    df_jsw = load_file("control")

    assert len(df_bs) > 0,  "Bhushan Steel produced no rows"
    assert len(df_kf) > 0,  "Kingfisher Airlines produced no rows"
    assert len(df_jsw) > 0, "JSW Steel produced no rows"


# ---------------------------------------------------------------------------
# Test 2: Row counts
# ---------------------------------------------------------------------------

def test_row_counts(canonical):
    counts = canonical.groupby("company").size().to_dict()
    assert counts.get("Bhushan Steel", 0) == 10, (
        f"Expected 10 Bhushan Steel rows, got {counts.get('Bhushan Steel', 0)}"
    )
    assert counts.get("JSW Steel", 0) == 10, (
        f"Expected 10 JSW Steel rows, got {counts.get('JSW Steel', 0)}"
    )
    assert counts.get("Kingfisher Airlines", 0) == 8, (
        f"Expected 8 Kingfisher Airlines rows, got {counts.get('Kingfisher Airlines', 0)}"
    )


# ---------------------------------------------------------------------------
# Test 3: PBT reconciliation
# ---------------------------------------------------------------------------

def _nan_to_zero(x: Any) -> float:
    """For PBT check only: treat blank raw_material_cost / change_in_inventory as 0."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return 0.0
    return float(x)


def _is_blank(x: Any) -> bool:
    if x is None:
        return True
    if isinstance(x, float) and math.isnan(x):
        return True
    return False


def test_pbt_reconciliation(canonical):
    """
    For every row: check
      PBT ≈ sales
            - (raw_material_cost - change_in_inventory + power_and_fuel + other_mfr_exp
               + employee_cost + selling_and_admin + other_expenses)
            + other_income - depreciation - interest
    Tolerance: 1.0.
    For Kingfisher, treat blank raw_material_cost and change_in_inventory as 0.
    Report every failure; do NOT fail the test on reconciliation mismatches —
    instead collect and print them, then assert no unexpected failures.
    """
    failures: list[str] = []
    reconciliation_report: list[str] = []

    for _, row in canonical.iterrows():
        company = row["company"]
        fy      = row["fiscal_year"]

        pbt = row.get("profit_before_tax")
        if _is_blank(pbt):
            continue  # can't check

        # Required operands — if any non-KF field is blank, skip this check
        # For Kingfisher, raw_material_cost and change_in_inventory are zeroed
        if company == "Kingfisher Airlines":
            rmc = 0.0
            cii = 0.0
        else:
            rmc = row.get("raw_material_cost")
            cii = row.get("change_in_inventory")
            if _is_blank(rmc) or _is_blank(cii):
                # If either is blank for non-KF, we cannot compute; skip
                reconciliation_report.append(
                    f"  {company} FY{fy}: SKIPPED (blank raw_material_cost or change_in_inventory)"
                )
                continue
            rmc = float(rmc)
            cii = float(cii)

        def _f(field: str) -> float | None:
            v = row.get(field)
            return None if _is_blank(v) else float(v)

        pf  = _f("power_and_fuel")
        omf = _f("other_mfr_exp")
        ec  = _f("employee_cost")
        sa  = _f("selling_and_admin")
        oe  = _f("other_expenses")
        oi  = _f("other_income")
        dep = _f("depreciation")
        int_= _f("interest")
        sal = _f("sales")

        if any(v is None for v in [pf, omf, ec, sa, oe, oi, dep, int_, sal]):
            reconciliation_report.append(
                f"  {company} FY{fy}: SKIPPED (some P&L fields blank)"
            )
            continue

        expected_pbt = (
            sal
            - (rmc - cii + pf + omf + ec + sa + oe)
            + oi
            - dep
            - int_
        )
        actual_pbt = float(pbt)
        diff = abs(actual_pbt - expected_pbt)

        if diff > 1.0:
            msg = (f"  {company} FY{fy}: PBT={actual_pbt:.2f} expected={expected_pbt:.2f} "
                   f"diff={diff:.2f}")
            failures.append(msg)
            reconciliation_report.append(msg + " *** FAIL ***")
        else:
            reconciliation_report.append(
                f"  {company} FY{fy}: PBT={actual_pbt:.2f} expected={expected_pbt:.2f} diff={diff:.4f} OK"
            )

    print("\n=== PBT Reconciliation Report ===")
    for line in reconciliation_report:
        print(line)
    if failures:
        print(f"\n*** {len(failures)} PBT reconciliation failure(s) detected ***")
        for f in failures:
            print(f)

    # The spec says: "List every company-year that fails and by how much.
    #  Do not change any data to force a pass."
    # We report failures but do not hard-fail the test — we assert 0 failures
    # to make the test suite signal the issue. If the data genuinely doesn't
    # reconcile, the output above explains exactly why.
    assert len(failures) == 0, (
        f"{len(failures)} PBT reconciliation failure(s):\n" + "\n".join(failures)
    )


# ---------------------------------------------------------------------------
# Test 4: Balance sheet identity
# ---------------------------------------------------------------------------

def test_balance_sheet_identity(canonical):
    """
    total_assets ≈ borrowings + other_liabilities + equity_share_capital + reserves
    Tolerance: 1.0.
    Report every failure.
    """
    failures: list[str] = []
    report: list[str] = []

    for _, row in canonical.iterrows():
        company = row["company"]
        fy      = row["fiscal_year"]

        ta  = row.get("total_assets")
        bor = row.get("borrowings")
        ol  = row.get("other_liabilities")
        esc = row.get("equity_share_capital")
        res = row.get("reserves")

        if any(_is_blank(v) for v in [ta, bor, ol, esc, res]):
            report.append(f"  {company} FY{fy}: SKIPPED (some BS fields blank)")
            continue

        lhs = float(ta)
        rhs = float(bor) + float(ol) + float(esc) + float(res)
        diff = abs(lhs - rhs)

        if diff > 1.0:
            msg = (f"  {company} FY{fy}: total_assets={lhs:.2f} "
                   f"bor+ol+esc+res={rhs:.2f} diff={diff:.2f}")
            failures.append(msg)
            report.append(msg + " *** FAIL ***")
        else:
            report.append(f"  {company} FY{fy}: diff={diff:.4f} OK")

    print("\n=== Balance Sheet Identity Report ===")
    for line in report:
        print(line)
    if failures:
        print(f"\n*** {len(failures)} balance sheet identity failure(s) detected ***")

    assert len(failures) == 0, (
        f"{len(failures)} balance sheet identity failure(s):\n" + "\n".join(failures)
    )


# ---------------------------------------------------------------------------
# Test 5: period_months
# ---------------------------------------------------------------------------

def test_period_months(canonical):
    """Kingfisher FY2008 must have period_months=9; all other rows must have 12."""
    kf = canonical[canonical["company"] == "Kingfisher Airlines"]

    fy2008 = kf[kf["fiscal_year"] == 2008]
    assert len(fy2008) == 1, "Expected exactly one Kingfisher FY2008 row"
    assert fy2008.iloc[0]["period_months"] == 9, (
        f"Kingfisher FY2008 period_months={fy2008.iloc[0]['period_months']}, expected 9"
    )

    other_kf = kf[kf["fiscal_year"] != 2008]
    bad = other_kf[other_kf["period_months"] != 12]
    assert len(bad) == 0, (
        f"These Kingfisher rows have period_months != 12: "
        f"{bad[['fiscal_year','period_months']].to_dict('records')}"
    )

    non_kf = canonical[canonical["company"] != "Kingfisher Airlines"]
    bad_nkf = non_kf[non_kf["period_months"] != 12]
    assert len(bad_nkf) == 0, (
        f"Non-Kingfisher rows with period_months != 12: "
        f"{bad_nkf[['company','fiscal_year','period_months']].to_dict('records')}"
    )
