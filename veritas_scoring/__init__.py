"""
Veritas Scoring Engine — Core Package
Signals, Never Verdicts
"""

from .constants import (
    MODEL_VERSION,
    ALTMAN_COEFFICIENTS,
    ALTMAN_THRESHOLDS,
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
from .altman import compute_altman
from .beneish import compute_beneish
from .applicability import check_model_applicability

__all__ = [
    "MODEL_VERSION",
    "ALTMAN_COEFFICIENTS",
    "ALTMAN_THRESHOLDS",
    "BENEISH_COEFFICIENTS",
    "BENEISH_THRESHOLDS",
    "DATA_QUALITY_HIGH",
    "DATA_QUALITY_PARTIAL",
    "DATA_QUALITY_NOT_COMPUTABLE",
    "DATA_QUALITY_INCOMPATIBLE",
    "STATUS_COMPUTED",
    "STATUS_NOT_COMPUTABLE",
    "STATUS_INCOMPATIBLE",
    "compute_altman",
    "compute_beneish",
    "check_model_applicability",
]
