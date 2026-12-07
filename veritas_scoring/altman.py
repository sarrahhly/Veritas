"""
Veritas Scoring Engine — Altman Z-Score Implementation
Original 1968 Manufacturing Model
"""

from typing import Dict, Any, List
import pandas as pd
import numpy as np

from .constants import (
    MODEL_VERSION,
    ALTMAN_COEFFICIENTS,
    ALTMAN_THRESHOLDS,
    DATA_QUALITY_HIGH,
    DATA_QUALITY_PARTIAL,
    DATA_QUALITY_NOT_COMPUTABLE,
    DATA_QUALITY_INCOMPATIBLE,
    STATUS_COMPUTED,
    STATUS_NOT_COMPUTABLE,
    STATUS_INCOMPATIBLE,
)

REQUIRED_ALTMAN_COLS = [
    "working_capital",
    "total_assets",
    "retained_earnings",
    "ebit",
    "market_value_equity_cr",
    "total_liabilities",
    "sales",
]

def compute_altman(df: pd.DataFrame, company: str, year: int, config: Dict[str, Any] = None) -> Dict[str, Any]:
    """Compute Altman Z-Score (1968 manufacturing model) for a given company and fiscal year.
    
    Non-negotiables:
    - Formula: Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
    - Missing data stays null, never zero or estimated.
    - Not applicable to banks/NBFCs.
    - Scores show status, data_quality, model_version, and warnings.
    """
    config = config or {}
    warnings: List[str] = []

    # Check industry / sector applicability
    if config.get("apply_altman") is False:
        reason = config.get("reason_altman") or "Altman Z-Score model is structurally inapplicable to banks and NBFCs."
        return {
            "z_score": None,
            "status": STATUS_INCOMPATIBLE,
            "data_quality": DATA_QUALITY_INCOMPATIBLE,
            "model_version": MODEL_VERSION,
            "label": "not applicable",
            "zone": "insuf",
            "components": None,
            "missing_fields": [],
            "warnings": [reason],
        }

    # Verify column existence in DataFrame
    missing_fields = [c for c in REQUIRED_ALTMAN_COLS if c not in df.columns]
    
    # Locate current company-year row
    cur = df[(df["company"] == company) & (df["fiscal_year"] == year)]
    if cur.empty:
        missing_fields.append("current_year")
        return {
            "z_score": None,
            "status": STATUS_NOT_COMPUTABLE,
            "data_quality": DATA_QUALITY_NOT_COMPUTABLE,
            "model_version": MODEL_VERSION,
            "label": "insufficient data",
            "zone": "insuf",
            "components": None,
            "missing_fields": sorted(set(missing_fields)),
            "warnings": ["No statement found for target fiscal year"],
        }

    cur_row = cur.iloc[0]

    # Check for NaN / null values (strict non-imputation)
    for col in REQUIRED_ALTMAN_COLS:
        val = cur_row.get(col)
        if pd.isnull(val):
            missing_fields.append(col)

    missing_fields = sorted(set(missing_fields))
    if missing_fields:
        return {
            "z_score": None,
            "status": STATUS_NOT_COMPUTABLE,
            "data_quality": DATA_QUALITY_NOT_COMPUTABLE,
            "model_version": MODEL_VERSION,
            "label": "insufficient data",
            "zone": "insuf",
            "components": None,
            "missing_fields": missing_fields,
            "warnings": [f"Missing required financial line items: {', '.join(missing_fields)}"],
        }

    # Check for non-zero denominators
    total_assets = cur_row["total_assets"]
    total_liabilities = cur_row["total_liabilities"]
    if total_assets <= 0 or total_liabilities <= 0:
        return {
            "z_score": None,
            "status": STATUS_NOT_COMPUTABLE,
            "data_quality": DATA_QUALITY_NOT_COMPUTABLE,
            "model_version": MODEL_VERSION,
            "label": "insufficient data",
            "zone": "insuf",
            "components": None,
            "missing_fields": [],
            "warnings": ["Denominator (Total Assets or Total Liabilities) is zero or negative"],
        }

    # Compute X ratios using verified constants
    x1 = cur_row["working_capital"] / total_assets
    x2 = cur_row["retained_earnings"] / total_assets
    x3 = cur_row["ebit"] / total_assets
    x4 = cur_row["market_value_equity_cr"] / total_liabilities
    x5 = cur_row["sales"] / total_assets

    coeffs = ALTMAN_COEFFICIENTS
    z_score = (
        coeffs["X1"] * x1
        + coeffs["X2"] * x2
        + coeffs["X3"] * x3
        + coeffs["X4"] * x4
        + coeffs["X5"] * x5
    )

    # Classify against thresholds
    if z_score < ALTMAN_THRESHOLDS["distress_cutoff"]:
        label = "high"       # High distress risk
        zone = "elevated"
    elif z_score > ALTMAN_THRESHOLDS["safe_cutoff"]:
        label = "low"        # Low distress risk
        zone = "lower"
    else:
        label = "medium"     # Indeterminate / gray zone
        zone = "gray"

    # Assess data quality based on row flags / proxies
    row_flags = str(cur_row.get("flags") or "")
    row_dq = str(cur_row.get("data_quality") or "")
    if "uses proxy" in row_dq.lower() or "proxy" in row_flags.lower() or "fallback" in row_flags.lower():
        data_quality = DATA_QUALITY_PARTIAL
        warnings.append("Calculation relies on accounting proxy or share count fallback")
    else:
        data_quality = DATA_QUALITY_HIGH

    if row_flags:
        warnings.append(f"Statement flagged: {row_flags}")

    return {
        "z_score": float(z_score),
        "status": STATUS_COMPUTED,
        "data_quality": data_quality,
        "model_version": MODEL_VERSION,
        "label": label,
        "zone": zone,
        "components": {
            "X1": float(x1),
            "X2": float(x2),
            "X3": float(x3),
            "X4": float(x4),
            "X5": float(x5),
        },
        "missing_fields": [],
        "warnings": warnings,
    }
