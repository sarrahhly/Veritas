"""
veritas_engine
==============
Standalone Financial Screening Engine for Indian Listed Companies.
Signals, Never Verdicts.

Pure functions, zero web imports, 100% deterministic mathematical evaluation.
"""

from .constants import (
    MODEL_VERSION,
    ALTMAN_COEFFICIENTS,
    ALTMAN_THRESHOLDS,
    ALTMAN_ZONE_DISTRESS,
    ALTMAN_ZONE_GRAY,
    ALTMAN_ZONE_SAFE,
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
from .altman import calculate_altman, calculate_altman_from_components
from .beneish import calculate_beneish, calculate_beneish_from_components
from .explanation import (
    RatioRow,
    ExplanationResult,
    generate_ratio_table_altman,
    generate_ratio_table_beneish,
    explain_altman,
    explain_beneish,
)
from .percentiles import calculate_sector_percentile
from .types import (
    AltmanResult,
    AltmanComponents,
    BeneishResult,
    BeneishComponents,
)

__all__ = [
    "MODEL_VERSION",
    "ALTMAN_COEFFICIENTS",
    "ALTMAN_THRESHOLDS",
    "ALTMAN_ZONE_DISTRESS",
    "ALTMAN_ZONE_GRAY",
    "ALTMAN_ZONE_SAFE",
    "BENEISH_COEFFICIENTS",
    "BENEISH_THRESHOLDS",
    "BENEISH_ZONE_ELEVATED",
    "BENEISH_ZONE_GRAY",
    "BENEISH_ZONE_LOWER",
    "DATA_QUALITY_HIGH",
    "DATA_QUALITY_PARTIAL",
    "DATA_QUALITY_NOT_COMPUTABLE",
    "DATA_QUALITY_INCOMPATIBLE",
    "STATUS_COMPUTED",
    "STATUS_NOT_COMPUTABLE",
    "STATUS_INCOMPATIBLE",
    "INCOMPATIBLE_ALTMAN_SECTORS",
    "calculate_altman",
    "calculate_altman_from_components",
    "calculate_beneish",
    "calculate_beneish_from_components",
    "calculate_sector_percentile",
    "RatioRow",
    "ExplanationResult",
    "generate_ratio_table_altman",
    "generate_ratio_table_beneish",
    "explain_altman",
    "explain_beneish",
    "AltmanResult",
    "AltmanComponents",
    "BeneishResult",
    "BeneishComponents",
]
