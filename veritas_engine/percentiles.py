"""
veritas_engine.percentiles
==========================
Pure function calculating same-year, same-sector percentiles per model.

NON-NEGOTIABLE RULE:
Altman Z is flipped so higher percentile always means riskier.
- Beneish M: Higher score = Higher risk of manipulation -> higher percentile.
- Altman Z:  Lower score  = Higher risk of financial distress.
             Flipped (-Z) so lower Z gets higher percentile (higher risk).

Uses standard midpoint empirical percentile ranking:
    Percentile = (count(peer_risk < target_risk) + 0.5 * count(peer_risk == target_risk)) / N * 100
"""

from __future__ import annotations

import math
from typing import List, Optional, Sequence


def calculate_sector_percentile(
    model_name: str,
    target_score: Optional[float],
    cohort_scores: Sequence[Optional[float]],
) -> Optional[float]:
    """Calculate the sector risk percentile for a target score within its cohort.
    
    Parameters
    ----------
    model_name : str
        "altman_z" or "beneish_m".
    target_score : float or None
        The company's score for the model. If None or NaN, returns None.
    cohort_scores : Sequence[float or None]
        All scores in the same model, sector, and fiscal year.

    Returns
    -------
    Optional[float]
        Risk percentile in [0.0, 100.0] rounded to 1 decimal place, where
        higher ALWAYS indicates higher risk. Returns None if target_score is None.
    """
    if target_score is None or math.isnan(target_score):
        return None

    # Filter out None and NaN values from cohort
    valid_scores: List[float] = [
        float(s) for s in cohort_scores
        if s is not None and not math.isnan(float(s))
    ]

    if not valid_scores:
        return None

    # Ensure target_score is included in cohort if not already present
    if not any(math.isclose(target_score, s, rel_tol=1e-9, abs_tol=1e-9) for s in valid_scores):
        valid_scores.append(float(target_score))

    clean_model = model_name.strip().lower()

    # Convert scores to risk metrics so higher risk metric always means riskier
    if clean_model in ("altman_z", "altman"):
        # Altman: lower Z means higher distress risk -> invert sign
        target_risk = -float(target_score)
        cohort_risks = [-s for s in valid_scores]
    elif clean_model in ("beneish_m", "beneish"):
        # Beneish: higher M means higher manipulation risk
        target_risk = float(target_score)
        cohort_risks = [s for s in valid_scores]
    else:
        raise ValueError(f"Unknown model_name: {model_name}. Expected 'altman_z' or 'beneish_m'.")

    n = len(cohort_risks)
    c_lower = sum(1 for r in cohort_risks if r < target_risk - 1e-9)
    c_equal = sum(1 for r in cohort_risks if math.isclose(r, target_risk, rel_tol=1e-9, abs_tol=1e-9))

    percentile = ((c_lower + 0.5 * c_equal) / n) * 100.0
    return round(percentile, 1)
