"""
veritas_engine.altman
=====================
Pure function implementation of the Altman Z-Score (1968 Original Manufacturing Model).
Altman, Edward I. (1968). "Financial Ratios, Discriminant Analysis and the Prediction of Corporate Bankruptcy".
The Journal of Finance, 23(4), 589-609.

Strict Non-Negotiables:
1. Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
2. Missing data stays null, never zero or estimated.
3. No Altman for Banks / NBFCs (returns incompatible_type).
4. Pure function: no web imports, zero external side effects, 100% deterministic.
"""

from typing import Mapping, Any, Optional, List
import math

from .constants import (
    MODEL_VERSION,
    ALTMAN_COEFFICIENTS,
    ALTMAN_THRESHOLDS,
    ALTMAN_ZONE_DISTRESS,
    ALTMAN_ZONE_GRAY,
    ALTMAN_ZONE_SAFE,
    DATA_QUALITY_HIGH,
    DATA_QUALITY_PARTIAL,
    DATA_QUALITY_NOT_COMPUTABLE,
    DATA_QUALITY_INCOMPATIBLE,
    STATUS_COMPUTED,
    STATUS_NOT_COMPUTABLE,
    STATUS_INCOMPATIBLE,
    INCOMPATIBLE_ALTMAN_SECTORS,
)
from .types import AltmanResult, AltmanComponents

REQUIRED_ALTMAN_FIELDS = (
    "working_capital",
    "total_assets",
    "retained_earnings",
    "ebit",
    "market_value_equity_cr",
    "total_liabilities",
    "sales",
)

def _is_null(val: Any) -> bool:
    """Strict null check: None, float('nan'), or missing."""
    if val is None:
        return True
    if isinstance(val, (float, int)):
        return math.isnan(val)
    return False

def calculate_altman_from_components(
    x1: Optional[float],
    x2: Optional[float],
    x3: Optional[float],
    x4: Optional[float],
    x5: Optional[float],
    sector: str = "manufacturing",
    flags: str = "",
) -> AltmanResult:
    """Calculate Altman Z-Score directly from pre-computed financial ratios.
    
    Useful for validating published worked examples and external textbook benchmarks.
    """
    warnings: List[str] = []
    clean_sector = (sector or "").strip().lower()

    # 1. NBFC & Bank Block
    if clean_sector in INCOMPATIBLE_ALTMAN_SECTORS:
        return AltmanResult(
            score=None,
            zone=None,
            label="not applicable",
            data_quality=DATA_QUALITY_INCOMPATIBLE,
            model_version=MODEL_VERSION,
            status=STATUS_INCOMPATIBLE,
            warnings=["Altman Z-Score model is structurally inapplicable to banks and NBFCs."],
            missing_fields=[],
            components=None,
        )

    # 2. Strict Null Rule on Components
    components_map = {"X1": x1, "X2": x2, "X3": x3, "X4": x4, "X5": x5}
    missing = [k for k, v in components_map.items() if _is_null(v)]
    if missing:
        return AltmanResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=[f"Missing required ratio components: {', '.join(missing)}"],
            missing_fields=missing,
            components=None,
        )

    # 3. Pure Mathematical Calculation
    coeffs = ALTMAN_COEFFICIENTS
    z_score = float(
        coeffs["X1"] * float(x1)  # type: ignore[arg-type]
        + coeffs["X2"] * float(x2)  # type: ignore[arg-type]
        + coeffs["X3"] * float(x3)  # type: ignore[arg-type]
        + coeffs["X4"] * float(x4)  # type: ignore[arg-type]
        + coeffs["X5"] * float(x5)  # type: ignore[arg-type]
    )

    # 4. 3-State Zone Classification
    if z_score < ALTMAN_THRESHOLDS["distress_cutoff"]:
        zone = ALTMAN_ZONE_DISTRESS  # "distress"
        label = "elevated"
    elif z_score > ALTMAN_THRESHOLDS["safe_cutoff"]:
        zone = ALTMAN_ZONE_SAFE      # "safe"
        label = "lower"
    else:
        zone = ALTMAN_ZONE_GRAY      # "gray"
        label = "gray"

    # 5. Data Quality and Audit Warnings
    flags_str = str(flags or "")
    if "proxy" in flags_str.lower() or "fallback" in flags_str.lower():
        data_quality = DATA_QUALITY_PARTIAL
        warnings.append("Calculation relies on proxy or fallback line items")
    else:
        data_quality = DATA_QUALITY_HIGH

    if flags_str:
        warnings.append(f"Statement flagged: {flags_str}")

    return AltmanResult(
        score=z_score,
        zone=zone,
        label=label,
        data_quality=data_quality,
        model_version=MODEL_VERSION,
        status=STATUS_COMPUTED,
        warnings=warnings,
        missing_fields=[],
        components=AltmanComponents(
            X1=float(x1),  # type: ignore[arg-type]
            X2=float(x2),  # type: ignore[arg-type]
            X3=float(x3),  # type: ignore[arg-type]
            X4=float(x4),  # type: ignore[arg-type]
            X5=float(x5),  # type: ignore[arg-type]
        ),
    )

def calculate_altman(
    statement: Mapping[str, Any],
    sector: str = "manufacturing",
) -> AltmanResult:
    """Calculate Altman Z-Score from a financial statement line item dictionary.
    
    Enforces:
    - NBFC block
    - Strict null rule (missing fields stay null, never zeroed or estimated)
    - Non-zero denominator check
    """
    clean_sector = (sector or "").strip().lower()

    # 1. NBFC & Bank Block
    if clean_sector in INCOMPATIBLE_ALTMAN_SECTORS:
        return AltmanResult(
            score=None,
            zone=None,
            label="not applicable",
            data_quality=DATA_QUALITY_INCOMPATIBLE,
            model_version=MODEL_VERSION,
            status=STATUS_INCOMPATIBLE,
            warnings=["Altman Z-Score model is structurally inapplicable to banks and NBFCs."],
            missing_fields=[],
            components=None,
        )

    # 2. Strict Null Rule on Financial Line Items
    missing_fields: List[str] = []
    for field in REQUIRED_ALTMAN_FIELDS:
        val = statement.get(field)
        if _is_null(val):
            missing_fields.append(field)

    if missing_fields:
        return AltmanResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=[f"Missing required financial line items: {', '.join(missing_fields)}"],
            missing_fields=sorted(missing_fields),
            components=None,
        )

    # 3. Denominator Integrity Check
    total_assets = float(statement["total_assets"])
    total_liabilities = float(statement["total_liabilities"])
    if total_assets <= 0 or total_liabilities <= 0:
        return AltmanResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=["Denominator (total_assets or total_liabilities) is zero or negative"],
            missing_fields=[],
            components=None,
        )

    # 4. Ratios Calculation
    x1 = float(statement["working_capital"]) / total_assets
    x2 = float(statement["retained_earnings"]) / total_assets
    x3 = float(statement["ebit"]) / total_assets
    x4 = float(statement["market_value_equity_cr"]) / total_liabilities
    x5 = float(statement["sales"]) / total_assets

    flags = str(statement.get("flags") or "")
    dq_input = str(statement.get("data_quality") or "")
    combined_flags = f"{flags}; {dq_input}".strip("; ")

    return calculate_altman_from_components(
        x1=x1,
        x2=x2,
        x3=x3,
        x4=x4,
        x5=x5,
        sector=sector,
        flags=combined_flags,
    )
