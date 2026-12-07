"""
veritas_engine.beneish
======================
Pure function implementation of the Beneish M-Score (1999 8-Variable Model).
Beneish, Messod D. (1999). "The Detection of Earnings Manipulation".
Financial Analysts Journal, 55(5), 24-36.

Strict Non-Negotiables:
1. M = -4.84 + 0.920*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI
       + 0.115*DEPI - 0.172*SGAI - 0.327*LVGI + 4.679*TATA
   (TATA weight 4.679, LVGI weight -0.327).
2. Missing data stays null, never zero or estimated.
3. No Beneish without a complete prior year (returns not_computable).
4. Pure function: no web imports, zero external side effects, 100% deterministic.
"""

from typing import Mapping, Any, Optional, List
import math

from .constants import (
    MODEL_VERSION,
    BENEISH_COEFFICIENTS,
    BENEISH_THRESHOLDS,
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
    INCOMPATIBLE_ALTMAN_SECTORS,
)
from .types import BeneishResult, BeneishComponents

COMPARATIVE_BENEISH_FIELDS = (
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
)

CURRENT_ONLY_BENEISH_FIELDS = (
    "net_profit",
    "cfo",
)

REQUIRED_BENEISH_FIELDS = COMPARATIVE_BENEISH_FIELDS + CURRENT_ONLY_BENEISH_FIELDS

def _is_null(val: Any) -> bool:
    """Strict null check: None, float('nan'), or missing."""
    if val is None:
        return True
    if isinstance(val, (float, int)):
        return math.isnan(val)
    return False

def calculate_beneish_from_components(
    dsri: Optional[float],
    gmi: Optional[float],
    aqi: Optional[float],
    sgi: Optional[float],
    depi: Optional[float],
    sgai: Optional[float],
    lvgi: Optional[float],
    tata: Optional[float],
    flags: str = "",
) -> BeneishResult:
    """Calculate Beneish M-Score directly from 8 pre-computed indices.
    
    Used for verifying published worked examples, textbook tables, and academic benchmarks.
    """
    warnings: List[str] = []

    # 1. Strict Null Rule on Indices
    indices_map = {
        "DSRI": dsri,
        "GMI": gmi,
        "AQI": aqi,
        "SGI": sgi,
        "DEPI": depi,
        "SGAI": sgai,
        "LVGI": lvgi,
        "TATA": tata,
    }
    missing = [k for k, v in indices_map.items() if _is_null(v)]
    if missing:
        return BeneishResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=[f"Missing required Beneish index components: {', '.join(missing)}"],
            missing_fields=missing,
            components=None,
        )

    # 2. Pure Mathematical Calculation
    coeffs = BENEISH_COEFFICIENTS
    m_score = float(
        coeffs["intercept"]
        + coeffs["DSRI"] * float(dsri)   # type: ignore[arg-type]
        + coeffs["GMI"] * float(gmi)     # type: ignore[arg-type]
        + coeffs["AQI"] * float(aqi)     # type: ignore[arg-type]
        + coeffs["SGI"] * float(sgi)     # type: ignore[arg-type]
        + coeffs["DEPI"] * float(depi)   # type: ignore[arg-type]
        + coeffs["SGAI"] * float(sgai)   # type: ignore[arg-type]
        + coeffs["LVGI"] * float(lvgi)   # type: ignore[arg-type]
        + coeffs["TATA"] * float(tata)   # type: ignore[arg-type]
    )

    # 3. 3-State Zone Classification
    if m_score > BENEISH_THRESHOLDS["manipulation_cutoff"]:
        zone = BENEISH_ZONE_ELEVATED  # "elevated"
        label = "high"
    elif m_score < BENEISH_THRESHOLDS["gray_lower"]:
        zone = BENEISH_ZONE_LOWER     # "lower"
        label = "low"
    else:
        zone = BENEISH_ZONE_GRAY      # "gray"
        label = "medium"

    # 4. Data Quality and Audit Warnings
    flags_str = str(flags or "")
    if "proxy" in flags_str.lower() or "uses proxy" in flags_str.lower() or "partial" in flags_str.lower():
        data_quality = DATA_QUALITY_PARTIAL
        warnings.append("Calculation relies on proxy accounting items")
    else:
        data_quality = DATA_QUALITY_HIGH

    if flags_str:
        warnings.append(f"Statement flagged: {flags_str}")

    return BeneishResult(
        score=m_score,
        zone=zone,
        label=label,
        data_quality=data_quality,
        model_version=MODEL_VERSION,
        status=STATUS_COMPUTED,
        warnings=warnings,
        missing_fields=[],
        components=BeneishComponents(
            DSRI=float(dsri),  # type: ignore[arg-type]
            GMI=float(gmi),    # type: ignore[arg-type]
            AQI=float(aqi),    # type: ignore[arg-type]
            SGI=float(sgi),    # type: ignore[arg-type]
            DEPI=float(depi),  # type: ignore[arg-type]
            SGAI=float(sgai),  # type: ignore[arg-type]
            LVGI=float(lvgi),  # type: ignore[arg-type]
            TATA=float(tata),  # type: ignore[arg-type]
        ),
    )

def calculate_beneish(
    current_statement: Mapping[str, Any],
    prior_statement: Optional[Mapping[str, Any]] = None,
    sector: str = "manufacturing",
) -> BeneishResult:
    """Calculate Beneish M-Score comparing current statement (t) against prior statement (t-1).
    
    Enforces:
    - Complete prior-year rule (strictly returns not_computable if prior year absent or incomplete)
    - Strict null rule on all required line items across both years
    - Zero denominator checks
    """
    clean_sector = (sector or "").strip().lower()

    # 1. Sector Incompatibility Check
    if clean_sector in INCOMPATIBLE_ALTMAN_SECTORS:
        return BeneishResult(
            score=None,
            zone=None,
            label="not applicable",
            data_quality=DATA_QUALITY_INCOMPATIBLE,
            model_version=MODEL_VERSION,
            status=STATUS_INCOMPATIBLE,
            warnings=["Beneish M-Score is designed for non-financial operating companies."],
            missing_fields=[],
            components=None,
        )

    # 2. Prior-Year Rule: Prior statement is strictly required
    if prior_statement is None:
        return BeneishResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=["No prior-year comparative statement provided (prior year required)."],
            missing_fields=["previous_year"],
            components=None,
        )

    # 3. Strict Null Rule on Current and Prior Line Items
    missing_fields: List[str] = []
    for field in COMPARATIVE_BENEISH_FIELDS:
        if _is_null(current_statement.get(field)):
            missing_fields.append(field)
        if _is_null(prior_statement.get(field)):
            missing_fields.append(f"{field}_prior_year")
    for field in CURRENT_ONLY_BENEISH_FIELDS:
        if _is_null(current_statement.get(field)):
            missing_fields.append(field)

    if missing_fields:
        return BeneishResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=[f"Missing required line items for comparative analysis: {', '.join(missing_fields)}"],
            missing_fields=sorted(missing_fields),
            components=None,
        )

    # 4. Extract Values & Validate Denominators (zero denominator -> not_computable)
    s_t = float(current_statement["sales"])
    s_p = float(prior_statement["sales"])
    ta_t = float(current_statement["total_assets"])
    ta_p = float(prior_statement["total_assets"])
    rec_t = float(current_statement["receivables"])
    rec_p = float(prior_statement["receivables"])
    cogs_t = float(current_statement["cogs"])
    cogs_p = float(prior_statement["cogs"])
    ca_t = float(current_statement["current_assets"])
    ca_p = float(prior_statement["current_assets"])
    cl_t = float(current_statement["current_liabilities"])
    cl_p = float(prior_statement["current_liabilities"])
    nb_t = float(current_statement["net_block"])
    nb_p = float(prior_statement["net_block"])
    dep_t = float(current_statement["depreciation"])
    dep_p = float(prior_statement["depreciation"])
    sga_t = float(current_statement["selling_and_admin"])
    sga_p = float(prior_statement["selling_and_admin"])
    ltd_t = float(current_statement["long_term_debt"])
    ltd_p = float(prior_statement["long_term_debt"])
    net_profit_t = float(current_statement["net_profit"])
    cfo_t = float(current_statement["cfo"])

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
        return BeneishResult(
            score=None,
            zone=None,
            label="insufficient data",
            data_quality=DATA_QUALITY_NOT_COMPUTABLE,
            model_version=MODEL_VERSION,
            status=STATUS_NOT_COMPUTABLE,
            warnings=["Zero denominator encountered in Beneish index computation"],
            missing_fields=[],
            components=None,
        )

    # 5. Compute Indices (Published Beneish 1999 definitions; TATA uses Cash-Flow Variant)
    # 1. DSRI = (Receivables_t / Sales_t) / (Receivables_{t-1} / Sales_{t-1})
    dsri = (rec_t / s_t) / (rec_p / s_p)

    # 2. GMI = ((Sales_{t-1} - COGS_{t-1}) / Sales_{t-1}) / ((Sales_t - COGS_t) / Sales_t)
    gm_t = (s_t - cogs_t) / s_t
    gm_p = (s_p - cogs_p) / s_p
    gmi = gm_p / gm_t

    # 3. AQI = [1 - (CA_t + NetBlock_t) / TA_t] / [1 - (CA_{t-1} + NetBlock_{t-1}) / TA_{t-1}]
    non_ca_t = 1.0 - (ca_t + nb_t) / ta_t
    non_ca_p = 1.0 - (ca_p + nb_p) / ta_p
    aqi = non_ca_t / non_ca_p

    # 4. SGI = Sales_t / Sales_{t-1}
    sgi = s_t / s_p

    # 5. DEPI = [Dep_{t-1} / (Dep_{t-1} + PPE_{t-1})] / [Dep_t / (Dep_t + PPE_t)], PPE = net_block
    dep_rate_p = dep_p / (dep_p + nb_p)
    dep_rate_t = dep_t / (dep_t + nb_t)
    depi = dep_rate_p / dep_rate_t

    # 6. SGAI = (SGA_t / Sales_t) / (SGA_{t-1} / Sales_{t-1})
    sgai = (sga_t / s_t) / (sga_p / s_p)

    # 7. LVGI = [(CurrentLiabilities_t + LongTermDebt_t) / TA_t] / [(CurrentLiabilities_{t-1} + LongTermDebt_{t-1}) / TA_{t-1}]
    lev_t = (cl_t + ltd_t) / ta_t
    lev_p = (cl_p + ltd_p) / ta_p
    lvgi = lev_t / lev_p

    # 8. TATA (Cash-Flow Variant) = (NetProfit_t - CFO_t) / TA_t
    # Balance-sheet accruals require current maturities of long-term debt & income tax payable (absent in canonical schema).
    tata = (net_profit_t - cfo_t) / ta_t

    # Combine flags from current and prior years
    cur_flags = str(current_statement.get("flags") or "")
    cur_dq = str(current_statement.get("data_quality") or "")
    prev_flags = str(prior_statement.get("flags") or "")
    proxy_cogs = (
        "raw_material_cost" in current_statement
        and _is_null(current_statement.get("raw_material_cost"))
        and not _is_null(cogs_t)
    )
    proxy_tag = "proxy COGS" if proxy_cogs else ""
    combined_flags = "; ".join(p for p in [cur_flags, cur_dq, proxy_tag, f"prior: {prev_flags}" if prev_flags else ""] if p)

    res = calculate_beneish_from_components(
        dsri=dsri,
        gmi=gmi,
        aqi=aqi,
        sgi=sgi,
        depi=depi,
        sgai=sgai,
        lvgi=lvgi,
        tata=tata,
        flags=combined_flags,
    )
    res["warnings"].append(
        "TATA uses cash-flow variant: (net_profit - cfo) / total_assets (balance-sheet tax payable & current debt maturities not in schema)."
    )
    return res
