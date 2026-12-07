"""
veritas_engine.explanation
==========================
Generates per-ratio tables (prior, current, direction, effect) and
plain-language "why" explanations naming top drivers in beginner and
technical modes.

Strict Policy:
- Signals, never verdicts. Never declare fraud or bankruptcy.
- Pure functions, 100% deterministic, zero web dependencies.
- Handles missing or single-period data gracefully.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple, TypedDict

from .constants import (
    ALTMAN_COEFFICIENTS,
    ALTMAN_THRESHOLDS,
    BENEISH_COEFFICIENTS,
    BENEISH_THRESHOLDS,
)
from .types import AltmanComponents, BeneishComponents


class RatioRow(TypedDict):
    ratio_name: str
    display_name: str
    prior: Optional[float]
    current: Optional[float]
    direction: str   # "increased" | "decreased" | "unchanged" | "baseline"
    effect: str      # "increases_risk" | "decreases_risk" | "neutral"


class ExplanationResult(TypedDict):
    top_drivers: List[str]
    beginner: str
    technical: str


# Human-readable labels and descriptions
_ALTMAN_META: Dict[str, Dict[str, str]] = {
    "X1": {
        "display": "Working Capital / Total Assets",
        "concept": "short-term liquidity and buffer against operational hiccups",
        "beginner_bad": "short-term obligations exceed liquid assets, creating a cash squeeze",
        "beginner_good": "healthy cushion of liquid assets to cover short-term bills",
    },
    "X2": {
        "display": "Retained Earnings / Total Assets",
        "concept": "cumulative profitability and self-financing capability over time",
        "beginner_bad": "accumulated past losses leave no internal cushion",
        "beginner_good": "solid history of reinvested profits supporting the balance sheet",
    },
    "X3": {
        "display": "EBIT / Total Assets",
        "concept": "core operating earning power of the company's assets",
        "beginner_bad": "core operations generated an operating loss before interest and tax",
        "beginner_good": "productive operating earnings generated from asset base",
    },
    "X4": {
        "display": "Market Value of Equity / Total Liabilities",
        "concept": "market capitalization leverage buffer against total obligations",
        "beginner_bad": "total debt heavily outweighs the company's market equity value",
        "beginner_good": "equity market value provides a substantial buffer over debt",
    },
    "X5": {
        "display": "Sales / Total Assets",
        "concept": "asset turnover and efficiency in generating revenue from assets",
        "beginner_bad": "low revenue generation relative to invested asset base",
        "beginner_good": "efficient revenue generation across operating assets",
    },
}

_BENEISH_META: Dict[str, Dict[str, str]] = {
    "DSRI": {
        "display": "Days Sales in Receivables Index",
        "concept": "balance between receivables growth and sales growth",
        "beginner_bad": "uncollected customer bills grew faster than sales, tying up cash",
        "beginner_good": "cash collections tracked sales growth normally",
    },
    "GMI": {
        "display": "Gross Margin Index",
        "concept": "gross margin stability year-over-year",
        "beginner_bad": "profit margins deteriorated compared to the prior year",
        "beginner_good": "profit margins held steady or expanded",
    },
    "AQI": {
        "display": "Asset Quality Index",
        "concept": "capitalization of non-current operating expenses",
        "beginner_bad": "higher proportion of costs may be capitalized rather than expensed",
        "beginner_good": "asset composition remained clean and consistent",
    },
    "SGI": {
        "display": "Sales Growth Index",
        "concept": "top-line revenue expansion rate",
        "beginner_bad": "rapid revenue expansion creates pressure to sustain market expectations",
        "beginner_good": "moderate, sustainable revenue trajectory",
    },
    "DEPI": {
        "display": "Depreciation Index",
        "concept": "depreciation rate [Dep / (Dep + Net PPE)] relative to prior year",
        "beginner_bad": "depreciation slowed down relative to fixed assets, potentially flattering current profits",
        "beginner_good": "depreciation schedule maintained at consistent rates",
    },
    "SGAI": {
        "display": "Sales, General & Admin Index",
        "concept": "SG&A expense ratio (SGA / Sales) relative to prior year",
        "beginner_bad": "overhead expenses expanded disproportionately",
        "beginner_good": "overhead expenses remained controlled relative to revenue",
    },
    "LVGI": {
        "display": "Leverage Index",
        "concept": "leverage change in (current liabilities + long-term debt) / total assets",
        "beginner_bad": "debt and short-term obligations grew relative to total assets",
        "beginner_good": "leverage ratio declined or remained stable relative to assets",
    },
    "TATA": {
        "display": "Total Accruals to Total Assets (Cash-Flow Variant)",
        "concept": "cash-flow accrual gap (Net Profit - CFO) / Total Assets",
        "beginner_bad": "reported profit exceeded actual operating cash flow, indicating high accrual reliance",
        "beginner_good": "earnings are supported by real operating cash inflows",
    },
}


def _determine_direction(cur: Optional[float], pri: Optional[float]) -> str:
    if cur is None or math.isnan(cur):
        return "baseline"
    if pri is None or math.isnan(pri):
        return "baseline"
    diff = cur - pri
    if abs(diff) < 1e-6:
        return "unchanged"
    return "increased" if diff > 0 else "decreased"


# ---------------------------------------------------------------------------
# Ratio Tables
# ---------------------------------------------------------------------------

def generate_ratio_table_altman(
    current_components: Optional[Dict[str, float]],
    prior_components: Optional[Dict[str, float]] = None,
) -> List[RatioRow]:
    """Build per-ratio table (prior, current, direction, effect) for Altman Z."""
    rows: List[RatioRow] = []
    if not current_components:
        return rows

    for k in ("X1", "X2", "X3", "X4", "X5"):
        cur = current_components.get(k)
        pri = prior_components.get(k) if prior_components else None
        cur_val = float(cur) if cur is not None and not math.isnan(cur) else None
        pri_val = float(pri) if pri is not None and not math.isnan(pri) else None

        direction = _determine_direction(cur_val, pri_val)

        # In Altman Z: All coefficients are positive.
        # Higher Z = lower distress risk.
        # Decreased ratio = drops Z = increases distress risk.
        if direction == "decreased":
            effect = "increases_risk"
        elif direction == "increased":
            effect = "decreases_risk"
        elif direction == "unchanged":
            effect = "neutral"
        else:  # baseline
            # If no prior, check if level is negative (destructive to Z)
            if cur_val is not None and cur_val < 0:
                effect = "increases_risk"
            elif cur_val is not None and cur_val > 0.5:
                effect = "decreases_risk"
            else:
                effect = "neutral"

        rows.append(
            RatioRow(
                ratio_name=k,
                display_name=_ALTMAN_META.get(k, {}).get("display", k),
                prior=round(pri_val, 4) if pri_val is not None else None,
                current=round(cur_val, 4) if cur_val is not None else None,
                direction=direction,
                effect=effect,
            )
        )
    return rows


def generate_ratio_table_beneish(
    current_components: Optional[Dict[str, float]],
    prior_components: Optional[Dict[str, float]] = None,
) -> List[RatioRow]:
    """Build per-ratio table (prior, current, direction, effect) for Beneish M."""
    rows: List[RatioRow] = []
    if not current_components:
        return rows

    # Coefficients sign mapping
    positive_indices = {"DSRI", "GMI", "AQI", "SGI", "DEPI", "TATA"}
    negative_indices = {"SGAI", "LVGI"}

    for k in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"):
        cur = current_components.get(k)
        pri = prior_components.get(k) if prior_components else None
        cur_val = float(cur) if cur is not None and not math.isnan(cur) else None
        pri_val = float(pri) if pri is not None and not math.isnan(pri) else None

        direction = _determine_direction(cur_val, pri_val)

        if direction == "increased":
            effect = "increases_risk" if k in positive_indices else "decreases_risk"
        elif direction == "decreased":
            effect = "decreases_risk" if k in positive_indices else "increases_risk"
        elif direction == "unchanged":
            effect = "neutral"
        else:  # baseline (compare to neutral 1.0 or 0.0 for TATA)
            if cur_val is None:
                effect = "neutral"
            elif k == "TATA":
                effect = "increases_risk" if cur_val > 0.05 else ("decreases_risk" if cur_val < -0.05 else "neutral")
            elif k in positive_indices:
                effect = "increases_risk" if cur_val > 1.05 else ("decreases_risk" if cur_val < 0.95 else "neutral")
            else:  # negative weights: higher index lowers M
                effect = "decreases_risk" if cur_val > 1.05 else ("increases_risk" if cur_val < 0.95 else "neutral")

        rows.append(
            RatioRow(
                ratio_name=k,
                display_name=_BENEISH_META.get(k, {}).get("display", k),
                prior=round(pri_val, 4) if pri_val is not None else None,
                current=round(cur_val, 4) if cur_val is not None else None,
                direction=direction,
                effect=effect,
            )
        )
    return rows


# ---------------------------------------------------------------------------
# Plain-Language "Why" Explanations
# ---------------------------------------------------------------------------

def explain_altman(
    score: Optional[float],
    zone: Optional[str],
    components: Optional[Dict[str, float]],
    prior_components: Optional[Dict[str, float]] = None,
) -> ExplanationResult:
    """Produce plain-language explanation for Altman Z-Score."""
    if score is None or components is None:
        return ExplanationResult(
            top_drivers=[],
            beginner="Insufficient data or inapplicable sector for Altman Z-Score evaluation.",
            technical="Model computation returned incomplete status due to missing required line items or sector ineligibility.",
        )

    coeffs = ALTMAN_COEFFICIENTS
    # Calculate each component's weighted contribution to Z: c_i * X_i
    contributions: Dict[str, float] = {
        k: float(coeffs[k]) * float(components.get(k, 0.0))
        for k in ("X1", "X2", "X3", "X4", "X5")
    }

    # Identify top drivers:
    # If in distress or gray zone: look for lowest contributions or biggest negative values
    # If safe: look for highest positive contributions
    if zone == "distress":
        # Sort ascending: lowest contribution = biggest drag on Z
        sorted_keys = sorted(contributions.keys(), key=lambda k: contributions[k])
    elif zone == "safe":
        sorted_keys = sorted(contributions.keys(), key=lambda k: contributions[k], reverse=True)
    else:  # gray
        # Focus on ratios below healthy baseline (X1 < 0, X3 < 0, or lowest contribution)
        sorted_keys = sorted(contributions.keys(), key=lambda k: contributions[k])

    top_keys = sorted_keys[:2]
    top_driver_names = [_ALTMAN_META[k]["display"] for k in top_keys]

    # --- Beginner Explanation ---
    beginner_points: List[str] = []
    for k in top_keys:
        val = components.get(k, 0.0)
        meta = _ALTMAN_META[k]
        if zone in ("distress", "gray") and val < 0.15:
            beginner_points.append(meta["beginner_bad"])
        elif zone == "safe":
            beginner_points.append(meta["beginner_good"])
        else:
            beginner_points.append(f"{meta['concept']} is currently at {val:.2f}")

    if zone == "distress":
        b_summary = (
            f"The company shows elevated financial distress signals (Altman Z: {score:.2f}). "
            f"Key pressure points: {'; '.join(beginner_points)}. "
            f"Note: This reflects public statement ratios and is a financial signal, not an insolvency verdict."
        )
    elif zone == "safe":
        b_summary = (
            f"The company shows healthy balance sheet buffers (Altman Z: {score:.2f}). "
            f"Key strengths: {'; '.join(beginner_points)}."
        )
    else:
        b_summary = (
            f"The company sits in the intermediate gray zone (Altman Z: {score:.2f}). "
            f"Performance shows mixed indicators: {'; '.join(beginner_points)}."
        )

    # --- Technical Explanation ---
    cutoff_distress = ALTMAN_THRESHOLDS["distress_cutoff"]
    cutoff_safe = ALTMAN_THRESHOLDS["safe_cutoff"]
    tech_details = [
        f"{k} ({_ALTMAN_META[k]['display']}) = {components[k]:.3f} (weighted contribution: {contributions[k]:+.3f})"
        for k in top_keys
    ]
    t_summary = (
        f"Altman Z-Score of {score:.3f} classifies into the '{zone}' zone "
        f"(Distress cutoff < {cutoff_distress}, Safe cutoff > {cutoff_safe}). "
        f"Dominant drivers: {'; '.join(tech_details)}. "
        f"Formula: Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5."
    )

    return ExplanationResult(
        top_drivers=top_driver_names,
        beginner=b_summary,
        technical=t_summary,
    )


def explain_beneish(
    score: Optional[float],
    zone: Optional[str],
    components: Optional[Dict[str, float]],
    prior_components: Optional[Dict[str, float]] = None,
) -> ExplanationResult:
    """Produce plain-language explanation for Beneish M-Score."""
    if score is None or components is None:
        return ExplanationResult(
            top_drivers=[],
            beginner="Insufficient comparative data for Beneish M-Score evaluation (complete prior year required).",
            technical="Beneish M-Score computation returned incomplete status: comparative financial statement line items are missing.",
        )

    coeffs = BENEISH_COEFFICIENTS
    # Calculate weighted contribution of each index to M
    # Higher contribution -> pushes M higher -> elevates manipulation signal
    contributions: Dict[str, float] = {
        k: float(coeffs[k]) * float(components.get(k, 0.0))
        for k in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA")
    }

    # Sort descending by contribution: highest contribution pushes M highest
    sorted_keys = sorted(contributions.keys(), key=lambda k: contributions[k], reverse=True)
    top_keys = sorted_keys[:2]
    top_driver_names = [_BENEISH_META[k]["display"] for k in top_keys]

    # --- Beginner Explanation ---
    beginner_points: List[str] = []
    for k in top_keys:
        meta = _BENEISH_META[k]
        val = components.get(k, 0.0)
        if zone == "elevated":
            beginner_points.append(meta["beginner_bad"])
        elif zone == "lower":
            beginner_points.append(meta["beginner_good"])
        else:
            beginner_points.append(f"{meta['concept']} index is at {val:.2f}")

    if zone == "elevated":
        b_summary = (
            f"The model flags an elevated probability of earnings distortion (Beneish M: {score:.2f}). "
            f"Primary factors: {'; '.join(beginner_points)}. "
            f"Note: This is an analytical screening signal based on published empirical indices, not an accusation of fraud."
        )
    elif zone == "lower":
        b_summary = (
            f"The earnings profile appears normal with lower distortion risk (Beneish M: {score:.2f}). "
            f"Key indicators: {'; '.join(beginner_points)}."
        )
    else:
        b_summary = (
            f"The earnings distortion indicators are in the indeterminate gray zone (Beneish M: {score:.2f}). "
            f"Observed patterns: {'; '.join(beginner_points)}."
        )

    # --- Technical Explanation ---
    cutoff_elevated = BENEISH_THRESHOLDS["manipulation_cutoff"]
    cutoff_gray = BENEISH_THRESHOLDS["gray_lower"]
    tech_details = [
        f"{k} = {components[k]:.3f} (weight {coeffs[k]:+.3f}, contribution {contributions[k]:+.3f})"
        for k in top_keys
    ]
    t_summary = (
        f"Beneish M-Score of {score:.3f} falls into the '{zone}' category "
        f"(Cutoff > {cutoff_elevated} elevated, < {cutoff_gray} lower). "
        f"Primary positive contributors to M: {'; '.join(tech_details)}. "
        f"TATA uses cash-flow variant (Net Profit - CFO)/Total Assets (weight 4.679); LVGI weight is -0.327."
    )

    return ExplanationResult(
        top_drivers=top_driver_names,
        beginner=b_summary,
        technical=t_summary,
    )
