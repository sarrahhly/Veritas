"""
tests/test_veritas_engine.py
============================
Comprehensive test suite for veritas_engine:
1. Exact reproduction of published worked examples within 0.01
2. 100% Determinism check across 1,000 iterations
3. Strict Null Rule enforcement (no imputation, no estimation)
4. Bank / NBFC exclusion enforcement
5. Prior-year completeness enforcement for Beneish
"""

import pytest
import math
from typing import Dict, Any

from veritas_engine import (
    MODEL_VERSION,
    calculate_altman,
    calculate_altman_from_components,
    calculate_beneish,
    calculate_beneish_from_components,
    calculate_sector_percentile,
    generate_ratio_table_altman,
    generate_ratio_table_beneish,
    explain_altman,
    explain_beneish,
    ALTMAN_ZONE_DISTRESS,
    ALTMAN_ZONE_GRAY,
    ALTMAN_ZONE_SAFE,
    BENEISH_ZONE_ELEVATED,
    BENEISH_ZONE_GRAY,
    BENEISH_ZONE_LOWER,
    DATA_QUALITY_HIGH,
    DATA_QUALITY_PARTIAL,
    DATA_QUALITY_NOT_COMPUTABLE,
    DATA_QUALITY_INCOMPATIBLE,
    STATUS_COMPUTED,
    STATUS_NOT_COMPUTABLE,
    STATUS_INCOMPATIBLE,
)

# ==============================================================================
# 1. PUBLISHED WORKED EXAMPLES (Within 0.01 tolerance)
# ==============================================================================

def test_altman_published_worked_example_gray_zone():
    """Corporate Finance standard worked example (e.g., Brigham / Penman):
    X1 = 0.20, X2 = 0.30, X3 = 0.15, X4 = 1.20, X5 = 1.00
    Z = 1.2(0.2) + 1.4(0.3) + 3.3(0.15) + 0.6(1.2) + 1.0(1.0)
      = 0.24 + 0.42 + 0.495 + 0.72 + 1.00 = 2.875
    Expected: 2.875, Zone: Gray (1.81 <= Z <= 2.99)
    """
    res = calculate_altman_from_components(
        x1=0.20,
        x2=0.30,
        x3=0.15,
        x4=1.20,
        x5=1.00,
    )
    assert res["status"] == STATUS_COMPUTED
    assert res["score"] is not None
    assert abs(res["score"] - 2.875) < 0.01
    assert res["zone"] == ALTMAN_ZONE_GRAY
    assert res["label"] == "gray"
    assert res["data_quality"] == DATA_QUALITY_HIGH
    assert res["model_version"] == MODEL_VERSION

def test_altman_published_worked_example_distress_zone():
    """Altman (1968) Table 1 Bankrupt Group Profile:
    X1 = -0.061, X2 = -0.626, X3 = -0.318, X4 = 0.109, X5 = 0.707
    Z = 1.2(-0.061) + 1.4(-0.626) + 3.3(-0.318) + 0.6(0.109) + 1.0(0.707)
      = -0.0732 - 0.8764 - 1.0494 + 0.0654 + 0.707 = -1.2266
    Expected: -1.23, Zone: Distress (Z < 1.81)
    """
    res = calculate_altman_from_components(
        x1=-0.061,
        x2=-0.626,
        x3=-0.318,
        x4=0.109,
        x5=0.707,
    )
    assert res["status"] == STATUS_COMPUTED
    assert res["score"] is not None
    assert abs(res["score"] - (-1.2266)) < 0.01
    assert res["zone"] == ALTMAN_ZONE_DISTRESS
    assert res["label"] == "elevated"

def test_altman_published_worked_example_safe_zone():
    """Solvent Manufacturing Benchmark:
    X1 = 0.35, X2 = 0.45, X3 = 0.20, X4 = 2.50, X5 = 1.40
    Z = 1.2(0.35) + 1.4(0.45) + 3.3(0.20) + 0.6(2.50) + 1.0(1.40)
      = 0.42 + 0.63 + 0.66 + 1.50 + 1.40 = 4.61
    Expected: 4.61, Zone: Safe (Z > 2.99)
    """
    res = calculate_altman_from_components(
        x1=0.35,
        x2=0.45,
        x3=0.20,
        x4=2.50,
        x5=1.40,
    )
    assert res["status"] == STATUS_COMPUTED
    assert res["score"] is not None
    assert abs(res["score"] - 4.61) < 0.01
    assert res["zone"] == ALTMAN_ZONE_SAFE
    assert res["label"] == "lower"

def test_beneish_published_worked_example_neutral_profile():
    """Beneish (1999) Neutral / Unitary Non-Manipulator Profile:
    All index ratios = 1.0, TATA = 0.0
    M = -4.84 + 0.920(1) + 0.528(1) + 0.404(1) + 0.892(1) + 0.115(1)
        - 0.172(1) - 0.327(1) + 4.679(0)
      = -4.84 + 2.360 = -2.480
    Expected: -2.480 within 0.01, Zone: Lower (M < -2.22)
    """
    res = calculate_beneish_from_components(
        dsri=1.0,
        gmi=1.0,
        aqi=1.0,
        sgi=1.0,
        depi=1.0,
        sgai=1.0,
        lvgi=1.0,
        tata=0.0,
    )
    assert res["status"] == STATUS_COMPUTED
    assert res["score"] is not None
    assert abs(res["score"] - (-2.480)) < 0.01
    assert res["zone"] == BENEISH_ZONE_LOWER
    assert res["label"] == "low"

def test_beneish_published_worked_example_enron_case_study():
    """Enron FY2000 published Beneish calculation in forensic accounting literature
    (e.g., Crumbley et al., Forensic Accounting case study):
    DSRI=1.52, GMI=1.07, AQI=1.25, SGI=2.51, DEPI=0.87, SGAI=0.85, LVGI=1.16, TATA=0.03
    M = -4.84 + 0.92(1.52) + 0.528(1.07) + 0.404(1.25) + 0.892(2.51) + 0.115(0.87)
        - 0.172(0.85) - 0.327(1.16) + 4.679(0.03)
      = -0.418
    Expected: -0.418 within 0.01, Zone: Elevated (M > -1.78)
    """
    res = calculate_beneish_from_components(
        dsri=1.52,
        gmi=1.07,
        aqi=1.25,
        sgi=2.51,
        depi=0.87,
        sgai=0.85,
        lvgi=1.16,
        tata=0.03,
    )
    assert res["status"] == STATUS_COMPUTED
    assert res["score"] is not None
    assert abs(res["score"] - (-0.418)) < 0.01
    assert res["zone"] == BENEISH_ZONE_ELEVATED
    assert res["label"] == "high"


def test_beneish_statement_indices_hand_worked_elevated():
    """Verify all 8 Beneish indices end-to-end from financial statements against hand calculations.

    Prior Year (t-1):
      Sales = 1000, Receivables = 100 -> Rec/Sales = 0.10
      COGS = 600 -> GM = (1000-600)/1000 = 0.40
      CA = 400, NetBlock = 400, TA = 1000 -> NonCA = 1 - 800/1000 = 0.20
      Dep = 100 -> DepRate = 100/(100+400) = 0.20
      SGA = 100 -> SGA/Sales = 0.10
      CL = 200, LTD = 300 -> Lev = (200+300)/1000 = 0.50

    Current Year (t):
      Sales = 1500 -> SGI = 1500/1000 = 1.50
      Receivables = 225 -> Rec/Sales = 0.15 -> DSRI = 0.15/0.10 = 1.50
      COGS = 1200 -> GM = (1500-1200)/1500 = 0.20 -> GMI = 0.40/0.20 = 2.00
      CA = 450, NetBlock = 450, TA = 1500 -> NonCA = 1 - 900/1500 = 0.40 -> AQI = 0.40/0.20 = 2.00
      Dep = 50 -> DepRate = 50/(50+450) = 0.10 -> DEPI = 0.20/0.10 = 2.00
      SGA = 180 -> SGA/Sales = 0.12 -> SGAI = 0.12/0.10 = 1.20
      CL = 450, LTD = 450 -> Lev = 900/1500 = 0.60 -> LVGI = 0.60/0.50 = 1.20
      NetProfit = 150, CFO = 0 -> TATA (cash-flow variant) = (150-0)/1500 = 0.10

    Hand calculation of M:
      M = -4.84 + 0.920(1.50) + 0.528(2.00) + 0.404(2.00) + 0.892(1.50)
          + 0.115(2.00) - 0.172(1.20) - 0.327(1.20) + 4.679(0.10)
        = -4.84 + 1.380 + 1.056 + 0.808 + 1.338 + 0.230 - 0.2064 - 0.3924 + 0.4679
        = -0.1589 (Elevated, M > -1.78)
    """
    stmt_p: Dict[str, Any] = {
        "sales": 1000.0,
        "receivables": 100.0,
        "cogs": 600.0,
        "current_assets": 400.0,
        "net_block": 400.0,
        "total_assets": 1000.0,
        "depreciation": 100.0,
        "selling_and_admin": 100.0,
        "current_liabilities": 200.0,
        "long_term_debt": 300.0,
        "net_profit": 120.0,
        "cfo": 120.0,
    }
    stmt_t: Dict[str, Any] = {
        "sales": 1500.0,
        "receivables": 225.0,
        "cogs": 1200.0,
        "current_assets": 450.0,
        "net_block": 450.0,
        "total_assets": 1500.0,
        "depreciation": 50.0,
        "selling_and_admin": 180.0,
        "current_liabilities": 450.0,
        "long_term_debt": 450.0,
        "net_profit": 150.0,
        "cfo": 0.0,
    }
    res = calculate_beneish(stmt_t, stmt_p)
    assert res["status"] == STATUS_COMPUTED
    c = res["components"]
    assert c is not None
    assert abs(c["DSRI"] - 1.50) < 1e-9
    assert abs(c["GMI"] - 2.00) < 1e-9
    assert abs(c["AQI"] - 2.00) < 1e-9
    assert abs(c["SGI"] - 1.50) < 1e-9
    assert abs(c["DEPI"] - 2.00) < 1e-9
    assert abs(c["SGAI"] - 1.20) < 1e-9
    assert abs(c["LVGI"] - 1.20) < 1e-9
    assert abs(c["TATA"] - 0.10) < 1e-9
    assert abs(res["score"] - (-0.1589)) < 1e-6
    assert res["zone"] == BENEISH_ZONE_ELEVATED
    assert any("cash-flow variant" in w.lower() for w in res["warnings"])


def test_beneish_statement_indices_hand_worked_lower():
    """Verify Beneish from steady financial statements with negative cash-flow accruals.

    Both years identical ratios -> DSRI=GMI=AQI=SGI=DEPI=SGAI=LVGI=1.0.
    NetProfit = 50, CFO = 100, TotalAssets = 1000 -> TATA = (50 - 100)/1000 = -0.05.
    M = -4.84 + 2.360 + 4.679(-0.05) = -2.480 - 0.23395 = -2.71395 (Lower).
    """
    base = {
        "sales": 1000.0,
        "receivables": 100.0,
        "cogs": 600.0,
        "current_assets": 400.0,
        "net_block": 400.0,
        "total_assets": 1000.0,
        "depreciation": 100.0,
        "selling_and_admin": 100.0,
        "current_liabilities": 200.0,
        "long_term_debt": 300.0,
        "net_profit": 50.0,
        "cfo": 100.0,
    }
    res = calculate_beneish(base, dict(base))
    assert res["status"] == STATUS_COMPUTED
    assert abs(res["score"] - (-2.71395)) < 1e-6
    assert res["zone"] == BENEISH_ZONE_LOWER


def test_beneish_zero_denominator_returns_not_computable():
    """Zero SGA or zero leverage denominator must return not_computable rather than imputing 1.0."""
    stmt = {
        "sales": 1000.0, "receivables": 100.0, "cogs": 600.0,
        "current_assets": 400.0, "net_block": 400.0, "total_assets": 1000.0,
        "depreciation": 100.0, "selling_and_admin": 100.0,
        "current_liabilities": 200.0, "long_term_debt": 300.0,
        "net_profit": 50.0, "cfo": 100.0,
    }
    bad_prior = dict(stmt, selling_and_admin=0.0)
    res = calculate_beneish(stmt, bad_prior)
    assert res["status"] == STATUS_NOT_COMPUTABLE
    assert res["score"] is None
    assert res["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE

def test_beneish_published_worked_example_table1_manipulator_mean():
    """Beneish (1999) Table 1 Manipulator Sample Mean Profile:
    DSRI=1.465, GMI=1.193, AQI=1.254, SGI=1.607, DEPI=1.077, SGAI=1.041, LVGI=1.111, TATA=0.031
    M = -4.84 + 0.920(1.465) + 0.528(1.193) + 0.404(1.254) + 0.892(1.607)
        + 0.115(1.077) - 0.172(1.041) - 0.327(1.111) + 4.679(0.031)
      = -1.196
    Expected: -1.20 within 0.01, Zone: Elevated (M > -1.78)
    """
    res = calculate_beneish_from_components(
        dsri=1.465,
        gmi=1.193,
        aqi=1.254,
        sgi=1.607,
        depi=1.077,
        sgai=1.041,
        lvgi=1.111,
        tata=0.031,
    )
    assert res["status"] == STATUS_COMPUTED
    assert res["score"] is not None
    assert abs(res["score"] - (-1.196)) < 0.01
    assert res["zone"] == BENEISH_ZONE_ELEVATED
    assert res["label"] == "high"


def test_beneish_statement_indices_hand_worked_elevated():
    """Verify all 8 Beneish indices end-to-end from financial statements against hand calculations.

    Prior Year (t-1):
      Sales = 1000, Receivables = 100 -> Rec/Sales = 0.10
      COGS = 600 -> GM = (1000-600)/1000 = 0.40
      CA = 400, NetBlock = 400, TA = 1000 -> NonCA = 1 - 800/1000 = 0.20
      Dep = 100 -> DepRate = 100/(100+400) = 0.20
      SGA = 100 -> SGA/Sales = 0.10
      CL = 200, LTD = 300 -> Lev = (200+300)/1000 = 0.50

    Current Year (t):
      Sales = 1500 -> SGI = 1500/1000 = 1.50
      Receivables = 225 -> Rec/Sales = 0.15 -> DSRI = 0.15/0.10 = 1.50
      COGS = 1200 -> GM = (1500-1200)/1500 = 0.20 -> GMI = 0.40/0.20 = 2.00
      CA = 450, NetBlock = 450, TA = 1500 -> NonCA = 1 - 900/1500 = 0.40 -> AQI = 0.40/0.20 = 2.00
      Dep = 50 -> DepRate = 50/(50+450) = 0.10 -> DEPI = 0.20/0.10 = 2.00
      SGA = 180 -> SGA/Sales = 0.12 -> SGAI = 0.12/0.10 = 1.20
      CL = 450, LTD = 450 -> Lev = 900/1500 = 0.60 -> LVGI = 0.60/0.50 = 1.20
      NetProfit = 150, CFO = 0 -> TATA (cash-flow variant) = (150-0)/1500 = 0.10

    Hand calculation of M:
      M = -4.84 + 0.920(1.50) + 0.528(2.00) + 0.404(2.00) + 0.892(1.50)
          + 0.115(2.00) - 0.172(1.20) - 0.327(1.20) + 4.679(0.10)
        = -4.84 + 1.380 + 1.056 + 0.808 + 1.338 + 0.230 - 0.2064 - 0.3924 + 0.4679
        = -0.1589 (Elevated, M > -1.78)
    """
    stmt_p: Dict[str, Any] = {
        "sales": 1000.0,
        "receivables": 100.0,
        "cogs": 600.0,
        "current_assets": 400.0,
        "net_block": 400.0,
        "total_assets": 1000.0,
        "depreciation": 100.0,
        "selling_and_admin": 100.0,
        "current_liabilities": 200.0,
        "long_term_debt": 300.0,
        "net_profit": 120.0,
        "cfo": 120.0,
    }
    stmt_t: Dict[str, Any] = {
        "sales": 1500.0,
        "receivables": 225.0,
        "cogs": 1200.0,
        "current_assets": 450.0,
        "net_block": 450.0,
        "total_assets": 1500.0,
        "depreciation": 50.0,
        "selling_and_admin": 180.0,
        "current_liabilities": 450.0,
        "long_term_debt": 450.0,
        "net_profit": 150.0,
        "cfo": 0.0,
    }
    res = calculate_beneish(stmt_t, stmt_p)
    assert res["status"] == STATUS_COMPUTED
    c = res["components"]
    assert c is not None
    assert abs(c["DSRI"] - 1.50) < 1e-9
    assert abs(c["GMI"] - 2.00) < 1e-9
    assert abs(c["AQI"] - 2.00) < 1e-9
    assert abs(c["SGI"] - 1.50) < 1e-9
    assert abs(c["DEPI"] - 2.00) < 1e-9
    assert abs(c["SGAI"] - 1.20) < 1e-9
    assert abs(c["LVGI"] - 1.20) < 1e-9
    assert abs(c["TATA"] - 0.10) < 1e-9
    assert abs(res["score"] - (-0.1589)) < 1e-6
    assert res["zone"] == BENEISH_ZONE_ELEVATED
    assert any("cash-flow variant" in w.lower() for w in res["warnings"])


def test_beneish_statement_indices_hand_worked_lower():
    """Verify Beneish from steady financial statements with negative cash-flow accruals.

    Both years identical ratios -> DSRI=GMI=AQI=SGI=DEPI=SGAI=LVGI=1.0.
    NetProfit = 50, CFO = 100, TotalAssets = 1000 -> TATA = (50 - 100)/1000 = -0.05.
    M = -4.84 + 2.360 + 4.679(-0.05) = -2.480 - 0.23395 = -2.71395 (Lower).
    """
    base = {
        "sales": 1000.0,
        "receivables": 100.0,
        "cogs": 600.0,
        "current_assets": 400.0,
        "net_block": 400.0,
        "total_assets": 1000.0,
        "depreciation": 100.0,
        "selling_and_admin": 100.0,
        "current_liabilities": 200.0,
        "long_term_debt": 300.0,
        "net_profit": 50.0,
        "cfo": 100.0,
    }
    res = calculate_beneish(base, dict(base))
    assert res["status"] == STATUS_COMPUTED
    assert abs(res["score"] - (-2.71395)) < 1e-6
    assert res["zone"] == BENEISH_ZONE_LOWER


def test_beneish_zero_denominator_returns_not_computable():
    """Zero SGA or zero leverage denominator must return not_computable rather than imputing 1.0."""
    stmt = {
        "sales": 1000.0, "receivables": 100.0, "cogs": 600.0,
        "current_assets": 400.0, "net_block": 400.0, "total_assets": 1000.0,
        "depreciation": 100.0, "selling_and_admin": 100.0,
        "current_liabilities": 200.0, "long_term_debt": 300.0,
        "net_profit": 50.0, "cfo": 100.0,
    }
    bad_prior = dict(stmt, selling_and_admin=0.0)
    res = calculate_beneish(stmt, bad_prior)
    assert res["status"] == STATUS_NOT_COMPUTABLE
    assert res["score"] is None
    assert res["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE


# ==============================================================================
# 2. DETERMINISM CHECK (1,000 Iterations)
# ==============================================================================

def test_altman_and_beneish_determinism():
    """Test that executing 1,000 runs produces bit-identical scores."""
    stmt_t: Dict[str, Any] = {
        "working_capital": 500.0,
        "total_assets": 2000.0,
        "retained_earnings": 400.0,
        "ebit": 250.0,
        "market_value_equity_cr": 1500.0,
        "total_liabilities": 1000.0,
        "sales": 2200.0,
        "receivables": 300.0,
        "cogs": 1400.0,
        "current_assets": 700.0,
        "current_liabilities": 200.0,
        "net_block": 1100.0,
        "depreciation": 90.0,
        "selling_and_admin": 150.0,
        "long_term_debt": 600.0,
        "net_profit": 190.0,
        "cfo": 210.0,
    }
    stmt_p: Dict[str, Any] = {
        "working_capital": 450.0,
        "total_assets": 1800.0,
        "retained_earnings": 350.0,
        "ebit": 200.0,
        "market_value_equity_cr": 1200.0,
        "total_liabilities": 900.0,
        "sales": 1900.0,
        "receivables": 250.0,
        "cogs": 1200.0,
        "current_assets": 650.0,
        "current_liabilities": 200.0,
        "net_block": 1000.0,
        "depreciation": 80.0,
        "selling_and_admin": 130.0,
        "long_term_debt": 550.0,
        "net_profit": 155.0,
        "cfo": 180.0,
    }

    base_altman = calculate_altman(stmt_t)
    base_beneish = calculate_beneish(stmt_t, stmt_p)

    assert base_altman["score"] is not None
    assert base_beneish["score"] is not None

    for _ in range(1000):
        alt = calculate_altman(stmt_t)
        ben = calculate_beneish(stmt_t, stmt_p)

        assert alt["score"] == base_altman["score"]
        assert alt["zone"] == base_altman["zone"]
        assert alt["components"] == base_altman["components"]

        assert ben["score"] == base_beneish["score"]
        assert ben["zone"] == base_beneish["zone"]
        assert ben["components"] == base_beneish["components"]


# ==============================================================================
# 3. STRICT NULL RULE (Non-Imputation)
# ==============================================================================

def test_null_rule_altman():
    """Missing fields in statement must remain None and return not_computable."""
    incomplete_stmt: Dict[str, Any] = {
        "working_capital": 100.0,
        "total_assets": 500.0,
        "retained_earnings": None,  # NULL FIELD
        "ebit": 50.0,
        "market_value_equity_cr": 300.0,
        "total_liabilities": 200.0,
        "sales": 600.0,
    }
    res = calculate_altman(incomplete_stmt)
    assert res["score"] is None
    assert res["zone"] is None
    assert res["status"] == STATUS_NOT_COMPUTABLE
    assert res["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE
    assert "retained_earnings" in res["missing_fields"]

def test_null_rule_beneish():
    """Missing fields in current or prior year must remain None and return not_computable."""
    cur_stmt: Dict[str, Any] = {
        "receivables": 100.0,
        "sales": 500.0,
        "cogs": float("nan"),  # NaN
        "current_assets": 200.0,
        "current_liabilities": 100.0,
        "net_block": 300.0,
        "total_assets": 600.0,
        "depreciation": 20.0,
        "selling_and_admin": 40.0,
        "long_term_debt": 150.0,
        "net_profit": 50.0,
        "cfo": 55.0,
    }
    prior_stmt: Dict[str, Any] = {k: 100.0 for k in cur_stmt}

    res = calculate_beneish(cur_stmt, prior_stmt)
    assert res["score"] is None
    assert res["zone"] is None
    assert res["status"] == STATUS_NOT_COMPUTABLE
    assert res["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE
    assert "cogs" in res["missing_fields"]


# ==============================================================================
# 4. NBFC / BANK BLOCK
# ==============================================================================

@pytest.mark.parametrize("sector", ["bank", "Bank", "NBFC", "nbfc", "financial_services", "insurance", "finance"])
def test_nbfc_block_altman(sector: str):
    """Altman must block banks and NBFCs, returning incompatible_type."""
    stmt: Dict[str, Any] = {
        "working_capital": 100.0,
        "total_assets": 500.0,
        "retained_earnings": 100.0,
        "ebit": 50.0,
        "market_value_equity_cr": 300.0,
        "total_liabilities": 200.0,
        "sales": 600.0,
    }
    res = calculate_altman(stmt, sector=sector)
    assert res["score"] is None
    assert res["zone"] is None
    assert res["status"] == STATUS_INCOMPATIBLE
    assert res["data_quality"] == DATA_QUALITY_INCOMPATIBLE
    assert "inapplicable to banks and NBFCs" in res["warnings"][0]


# ==============================================================================
# 5. PRIOR-YEAR COMPLETENESS RULE (Beneish)
# ==============================================================================

def test_beneish_prior_year_none():
    """Beneish must return not_computable when prior statement is None."""
    cur_stmt: Dict[str, Any] = {
        "receivables": 100.0,
        "sales": 500.0,
        "cogs": 300.0,
        "current_assets": 200.0,
        "current_liabilities": 100.0,
        "net_block": 300.0,
        "total_assets": 600.0,
        "depreciation": 20.0,
        "selling_and_admin": 40.0,
        "long_term_debt": 150.0,
        "net_profit": 50.0,
        "cfo": 55.0,
    }
    res = calculate_beneish(cur_stmt, prior_statement=None)
    assert res["score"] is None
    assert res["zone"] is None
    assert res["status"] == STATUS_NOT_COMPUTABLE
    assert res["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE
    assert "previous_year" in res["missing_fields"]


# ==============================================================================
# 6. SECTOR PERCENTILES & EXPLANATIONS (FR-14 to FR-19)
# ==============================================================================

def test_altman_percentile_flipped_higher_is_riskier():
    """Altman percentile MUST be flipped so lower Z score yields HIGHER percentile (higher risk)."""
    # 3 peers in the same sector & year:
    # A (distressed): Z = 0.8
    # B (gray zone):  Z = 2.0
    # C (safe):       Z = 3.5
    cohort = [0.8, 2.0, 3.5]

    p_a = calculate_sector_percentile("altman_z", 0.8, cohort)
    p_b = calculate_sector_percentile("altman_z", 2.0, cohort)
    p_c = calculate_sector_percentile("altman_z", 3.5, cohort)

    assert p_a is not None and p_b is not None and p_c is not None
    # Most distressed company A must have the HIGHEST percentile
    assert p_a > p_b > p_c
    assert p_a == 83.3  # (2 peers less risky + 0.5) / 3 * 100
    assert p_b == 50.0  # (1 peer less risky + 0.5) / 3 * 100
    assert p_c == 16.7  # (0 peers less risky + 0.5) / 3 * 100


def test_beneish_percentile_standard_higher_is_riskier():
    """Beneish percentile: higher M score yields HIGHER percentile (higher manipulation risk)."""
    # 3 peers:
    # A (high risk): M = -1.2
    # B (gray):      M = -2.0
    # C (low risk):  M = -2.8
    cohort = [-1.2, -2.0, -2.8]

    p_a = calculate_sector_percentile("beneish_m", -1.2, cohort)
    p_b = calculate_sector_percentile("beneish_m", -2.0, cohort)
    p_c = calculate_sector_percentile("beneish_m", -2.8, cohort)

    assert p_a is not None and p_b is not None and p_c is not None
    # Highest M company A must have highest percentile
    assert p_a > p_b > p_c
    assert p_a == 83.3
    assert p_b == 50.0
    assert p_c == 16.7


def test_percentile_null_handling():
    """Null scores must return None for sector percentile."""
    assert calculate_sector_percentile("altman_z", None, [1.0, 2.0]) is None
    assert calculate_sector_percentile("beneish_m", float("nan"), [1.0, 2.0]) is None


def test_ratio_table_altman_direction_and_effect():
    """Verify ratio table produces prior, current, direction, and effect correctly."""
    cur = {"X1": 0.10, "X2": 0.20, "X3": -0.05, "X4": 0.50, "X5": 0.80}
    pri = {"X1": 0.25, "X2": 0.15, "X3": 0.05, "X4": 0.50, "X5": 0.70}

    table = generate_ratio_table_altman(cur, pri)
    assert len(table) == 5

    x1_row = next(r for r in table if r["ratio_name"] == "X1")
    assert x1_row["prior"] == 0.25
    assert x1_row["current"] == 0.10
    assert x1_row["direction"] == "decreased"
    assert x1_row["effect"] == "increases_risk"  # Drop in X1 drops Z -> increases distress risk

    x2_row = next(r for r in table if r["ratio_name"] == "X2")
    assert x2_row["direction"] == "increased"
    assert x2_row["effect"] == "decreases_risk"  # Gain in X2 raises Z -> reduces distress risk

    x4_row = next(r for r in table if r["ratio_name"] == "X4")
    assert x4_row["direction"] == "unchanged"
    assert x4_row["effect"] == "neutral"


def test_ratio_table_beneish_direction_and_effect():
    """Verify Beneish ratio table respects positive vs negative index weight directions."""
    cur = {"DSRI": 1.30, "GMI": 1.10, "AQI": 1.00, "SGI": 1.20, "DEPI": 1.00, "SGAI": 1.40, "LVGI": 1.20, "TATA": 0.15}
    pri = {"DSRI": 1.00, "GMI": 1.00, "AQI": 1.00, "SGI": 1.00, "DEPI": 1.00, "SGAI": 1.00, "LVGI": 1.00, "TATA": 0.05}

    table = generate_ratio_table_beneish(cur, pri)
    assert len(table) == 8

    # DSRI increased (weight +0.920) -> increases risk
    dsri_row = next(r for r in table if r["ratio_name"] == "DSRI")
    assert dsri_row["direction"] == "increased"
    assert dsri_row["effect"] == "increases_risk"

    # SGAI increased (weight -0.172) -> decreases risk
    sgai_row = next(r for r in table if r["ratio_name"] == "SGAI")
    assert sgai_row["direction"] == "increased"
    assert sgai_row["effect"] == "decreases_risk"

    # TATA increased (weight +4.679) -> increases risk
    tata_row = next(r for r in table if r["ratio_name"] == "TATA")
    assert tata_row["direction"] == "increased"
    assert tata_row["effect"] == "increases_risk"


def test_plain_language_explanations_beginner_and_technical():
    """Verify explanations provide beginner and technical text and top drivers without verdicts."""
    components = {"X1": -0.10, "X2": -0.20, "X3": -0.08, "X4": 0.15, "X5": 0.40}
    res = explain_altman(score=0.45, zone="distress", components=components)

    assert len(res["top_drivers"]) >= 1
    assert "beginner" in res and len(res["beginner"]) > 20
    assert "technical" in res and len(res["technical"]) > 20

    # Must adhere to "signals, never verdicts" policy
    for text in (res["beginner"], res["technical"]):
        assert "bankruptcy verdict" not in text.lower()
        assert "fraud verdict" not in text.lower()
        assert "will go bankrupt" not in text.lower()


def test_null_score_never_high_quality():
    """Requirement: A company-year with a null score can NEVER be labelled high_quality.
    Must use partial, not_computable, or incompatible_type.
    """
    # 1. Altman missing fields -> score=None -> data_quality MUST NOT be high_quality
    alt_missing = calculate_altman({"total_assets": 1000})
    assert alt_missing["score"] is None
    assert alt_missing["data_quality"] != DATA_QUALITY_HIGH
    assert alt_missing["data_quality"] in (DATA_QUALITY_NOT_COMPUTABLE, DATA_QUALITY_PARTIAL)

    # 2. Altman incompatible sector -> score=None -> incompatible_type
    alt_incompat = calculate_altman({"total_assets": 1000}, sector="nbfc")
    assert alt_incompat["score"] is None
    assert alt_incompat["data_quality"] != DATA_QUALITY_HIGH
    assert alt_incompat["data_quality"] == DATA_QUALITY_INCOMPATIBLE

    # 3. Beneish missing prior year -> score=None -> not_computable
    ben_no_prior = calculate_beneish({"total_assets": 1000, "sales": 500}, prior_statement=None)
    assert ben_no_prior["score"] is None
    assert ben_no_prior["data_quality"] != DATA_QUALITY_HIGH
    assert ben_no_prior["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE

    # 4. Beneish missing required fields in current year -> not_computable
    ben_missing_fields = calculate_beneish(
        {"total_assets": 1000},
        prior_statement={"total_assets": 900, "sales": 400, "cogs": 200, "receivables": 50, "current_assets": 300, "current_liabilities": 200, "net_block": 500, "depreciation": 40, "selling_and_admin": 30, "long_term_debt": 150, "net_profit": 70, "cfo": 80}
    )
    assert ben_missing_fields["score"] is None
    assert ben_missing_fields["data_quality"] != DATA_QUALITY_HIGH
    assert ben_missing_fields["data_quality"] in (DATA_QUALITY_NOT_COMPUTABLE, DATA_QUALITY_PARTIAL)

