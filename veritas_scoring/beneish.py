"""
Veritas Scoring Engine — Beneish M-Score Implementation
Original 1999 8-Variable Model
"""

from typing import Dict, Any, List
import pandas as pd
import numpy as np

from .constants import (
    MODEL_VERSION,
    BENEISH_COEFFICIENTS,
    BENEISH_THRESHOLDS,
    DATA_QUALITY_HIGH,
    DATA_QUALITY_PARTIAL,
    DATA_QUALITY_NOT_COMPUTABLE,
    DATA_QUALITY_INCOMPATIBLE,
    STATUS_COMPUTED,
    STATUS_NOT_COMPUTABLE,
    STATUS_INCOMPATIBLE,
)

COMPARATIVE_BENEISH_COLS = [
    "receivables",
    "sales",
    "cogs",
    "current_assets",
    "current_liabilities",
    "net_block",
    "total_assets",
    "depreciation",
    "selling_and_admin",
    "long_term_debt",
]

CURRENT_ONLY_BENEISH_COLS = [
    "net_profit",
    "cfo",
]

REQUIRED_BENEISH_COLS = COMPARATIVE_BENEISH_COLS + CURRENT_ONLY_BENEISH_COLS

def compute_beneish(df: pd.DataFrame, company: str, year: int, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """Compute the Beneish M-Score (8-variable model) for a given company and fiscal year.
    
    Non-negotiables:
    - Beneish M uses 8 indices with TATA weight 4.679.
    - Missing data stays null, never zero or estimated.
    - No Beneish without a complete prior year.
    - Scores show status, data_quality, model_version, and warnings.
    """
    config = config or {}
    warnings: List[str] = []

    # Check applicability
    if config.get("apply_beneish") is False:
        reason = config.get("reason_beneish") or "Beneish M-Score model is not applicable to financial institutions."
        return {
            "m_score": None,
            "status": STATUS_INCOMPATIBLE,
            "data_quality": DATA_QUALITY_INCOMPATIBLE,
            "model_version": MODEL_VERSION,
            "label": "not applicable",
            "zone": "insuf",
            "components": None,
            "missing_fields": [],
            "warnings": [reason],
        }

    missing_fields: List[str] = [c for c in REQUIRED_BENEISH_COLS if c not in df.columns]

    # Retrieve current and prior year rows
    cur = df[(df["company"] == company) & (df["fiscal_year"] == year)]
    prev = df[(df["company"] == company) & (df["fiscal_year"] == year - 1)]

    if cur.empty:
        missing_fields.append("current_year")
    if prev.empty:
        # Strictly require complete prior year
        missing_fields.append("previous_year")

    # If rows exist, check each required column for NaN / null
    if not cur.empty:
        cur_row = cur.iloc[0]
        for col in REQUIRED_BENEISH_COLS:
            if pd.isnull(cur_row.get(col)):
                missing_fields.append(col)

    if not prev.empty:
        prev_row = prev.iloc[0]
        for col in COMPARATIVE_BENEISH_COLS:
            if pd.isnull(prev_row.get(col)):
                missing_fields.append(f"{col}_prior_year")

    missing_fields = sorted(set(missing_fields))
    if missing_fields:
        return {
            "m_score": None,
            "status": STATUS_NOT_COMPUTABLE,
            "data_quality": DATA_QUALITY_NOT_COMPUTABLE,
            "model_version": MODEL_VERSION,
            "label": "insufficient data",
            "zone": "insuf",
            "components": None,
            "missing_fields": missing_fields,
            "warnings": [f"Missing required line items or prior-year comparison: {', '.join(missing_fields)}"],
        }

    cur_row = cur.iloc[0]
    prev_row = prev.iloc[0]

    # Validate denominators (strict null rule: zero denominator -> not_computable)
    s_t = float(cur_row["sales"])
    s_p = float(prev_row["sales"])
    ta_t = float(cur_row["total_assets"])
    ta_p = float(prev_row["total_assets"])
    rec_t = float(cur_row["receivables"])
    rec_p = float(prev_row["receivables"])
    cogs_t = float(cur_row["cogs"])
    cogs_p = float(prev_row["cogs"])
    ca_t = float(cur_row["current_assets"])
    ca_p = float(prev_row["current_assets"])
    cl_t = float(cur_row["current_liabilities"])
    cl_p = float(prev_row["current_liabilities"])
    nb_t = float(cur_row["net_block"])
    nb_p = float(prev_row["net_block"])
    dep_t = float(cur_row["depreciation"])
    dep_p = float(prev_row["depreciation"])
    sga_t = float(cur_row["selling_and_admin"])
    sga_p = float(prev_row["selling_and_admin"])
    ltd_t = float(cur_row["long_term_debt"])
    ltd_p = float(prev_row["long_term_debt"])
    net_profit_t = float(cur_row["net_profit"])
    cfo_t = float(cur_row["cfo"])

    if (
        s_t == 0
        or s_p == 0
        or ta_t == 0
        or ta_p == 0
        or rec_p == 0
        or (s_t - cogs_t) == 0
        or (1.0 - (ca_p + nb_p) / ta_p) == 0
        or dep_t == 0
        or (dep_p + nb_p) == 0
        or (dep_t + nb_t) == 0
        or sga_p == 0
        or (cl_p + ltd_p) == 0
    ):
        return {
            "m_score": None,
            "status": STATUS_NOT_COMPUTABLE,
            "data_quality": DATA_QUALITY_NOT_COMPUTABLE,
            "model_version": MODEL_VERSION,
            "label": "insufficient data",
            "zone": "insuf",
            "components": None,
            "missing_fields": [],
            "warnings": ["Zero denominator encountered in Beneish index computation"],
        }

    # 1. DSRI - Days Sales in Receivables Index
    dsri = (rec_t / s_t) / (rec_p / s_p)

    # 2. GMI - Gross Margin Index
    gm_t = (s_t - cogs_t) / s_t
    gm_p = (s_p - cogs_p) / s_p
    gmi = gm_p / gm_t

    # 3. AQI - Asset Quality Index
    non_ca_t = 1.0 - (ca_t + nb_t) / ta_t
    non_ca_p = 1.0 - (ca_p + nb_p) / ta_p
    aqi = non_ca_t / non_ca_p

    # 4. SGI - Sales Growth Index
    sgi = s_t / s_p

    # 5. DEPI - Depreciation Index = [Dep(t-1)/(Dep(t-1)+PPE(t-1))] / [Dep(t)/(Dep(t)+PPE(t))]
    depi = (dep_p / (dep_p + nb_p)) / (dep_t / (dep_t + nb_t))

    # 6. SGAI - SG&A Expense Index = (SGA(t)/Sales(t)) / (SGA(t-1)/Sales(t-1))
    sgai = (sga_t / s_t) / (sga_p / s_p)

    # 7. LVGI - Leverage Index = [(CL+LTD)/TA](t) / [(CL+LTD)/TA](t-1)
    lvgi = ((cl_t + ltd_t) / ta_t) / ((cl_p + ltd_p) / ta_p)

    # 8. TATA - Total Accruals to Total Assets (Cash-Flow Variant)
    tata = (net_profit_t - cfo_t) / ta_t

    coeffs = BENEISH_COEFFICIENTS
    # Formula with non-negotiable weights: GMI = 0.528, TATA = 4.679, LVGI = -0.327
    m_score = (
        coeffs["intercept"]
        + coeffs["DSRI"] * dsri
        + coeffs["GMI"] * gmi
        + coeffs["AQI"] * aqi
        + coeffs["SGI"] * sgi
        + coeffs["DEPI"] * depi
        + coeffs["SGAI"] * sgai
        + coeffs["LVGI"] * lvgi
        + coeffs["TATA"] * tata
    )

    # Classify against canonical threshold
    if m_score > BENEISH_THRESHOLDS["manipulation_cutoff"]:
        label = "high"       # Elevated manipulation probability
        zone = "elevated"
    elif m_score < BENEISH_THRESHOLDS["gray_lower"]:
        label = "low"        # Lower manipulation probability
        zone = "lower"
    else:
        label = "medium"     # Gray zone
        zone = "gray"

    # Assess data quality based on row completeness/flags/proxies
    cur_flags = str(cur_row.get("flags") or "")
    cur_dq = str(cur_row.get("data_quality") or cur_row.get("statement_fields_complete") or "")
    prev_flags = str(prev_row.get("flags") or "")
    proxy_cogs = ("raw_material_cost" in cur_row.index and pd.isnull(cur_row.get("raw_material_cost")) and not pd.isnull(cur_row.get("cogs")))

    if proxy_cogs or "uses proxy" in cur_dq.lower() or "partial" in cur_dq.lower() or "proxy" in cur_flags.lower():
        data_quality = DATA_QUALITY_PARTIAL
        warnings.append("Calculation relies on proxy line items (e.g., COGS proxy)")
    else:
        data_quality = DATA_QUALITY_HIGH

    warnings.append(
        "TATA uses cash-flow variant: (net_profit - cfo) / total_assets (balance-sheet tax payable & current debt maturities not in schema)."
    )
    if cur_flags:
        warnings.append(f"Current statement flagged: {cur_flags}")
    if prev_flags:
        warnings.append(f"Prior statement flagged: {prev_flags}")

    return {
        "m_score": float(m_score),
        "status": STATUS_COMPUTED,
        "data_quality": data_quality,
        "model_version": MODEL_VERSION,
        "label": label,
        "zone": zone,
        "components": {
            "DSRI": float(dsri),
            "GMI": float(gmi),
            "AQI": float(aqi),
            "SGI": float(sgi),
            "DEPI": float(depi),
            "SGAI": float(sgai),
            "LVGI": float(lvgi),
            "TATA": float(tata),
        },
        "missing_fields": [],
        "warnings": warnings,
    }
