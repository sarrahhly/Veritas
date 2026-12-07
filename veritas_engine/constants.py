"""
veritas_engine.constants
========================
Single versioned source of truth for all quantitative model parameters,
thresholds, and categorization taxonomies.

NON-NEGOTIABLE POLICY:
All coefficients and cutoffs are derived from peer-reviewed literature
and must NEVER be tuned or calibrated to fit sample data.
"""

from typing import Final, Dict

MODEL_VERSION: Final[str] = "veritas-0.1.0"

# ==============================================================================
# ALTMAN Z-SCORE (1968 Original Manufacturing Model)
# Altman, Edward I. (1968). "Financial Ratios, Discriminant Analysis and the
# Prediction of Corporate Bankruptcy". The Journal of Finance, 23(4), 589-609.
#
# Formula: Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
#
# 3-State Zones:
#   Distress Zone (Elevated Risk): Z < 1.81
#   Gray Zone (Indeterminate):    1.81 <= Z <= 2.99
#   Safe Zone (Lower Risk):       Z > 2.99
# ==============================================================================
ALTMAN_COEFFICIENTS: Final[Dict[str, float]] = {
    "X1": 1.2,  # Working Capital / Total Assets
    "X2": 1.4,  # Retained Earnings / Total Assets
    "X3": 3.3,  # EBIT / Total Assets
    "X4": 0.6,  # Market Value of Equity / Total Liabilities
    "X5": 1.0,  # Sales / Total Assets
}

ALTMAN_THRESHOLDS: Final[Dict[str, float]] = {
    "distress_cutoff": 1.81,  # Z < 1.81
    "safe_cutoff": 2.99,      # Z > 2.99
}

# 3-State Zone Names for Altman
ALTMAN_ZONE_DISTRESS: Final[str] = "distress"
ALTMAN_ZONE_GRAY: Final[str] = "gray"
ALTMAN_ZONE_SAFE: Final[str] = "safe"

# ==============================================================================
# BENEISH M-SCORE (1999 8-Variable Model)
# Beneish, Messod D. (1999). "The Detection of Earnings Manipulation".
# Financial Analysts Journal, 55(5), 24-36.
#
# Formula:
# M = -4.84 + 0.920*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI
#     + 0.115*DEPI - 0.172*SGAI - 0.327*LVGI + 4.679*TATA
#
# 3-State Zones:
#   Elevated (High Manipulation Probability): M > -1.78
#   Gray Zone (Indeterminate):                -2.22 <= M <= -1.78
#   Lower (Low Manipulation Probability):     M < -2.22
# ==============================================================================
BENEISH_COEFFICIENTS: Final[Dict[str, float]] = {
    "intercept": -4.84,
    "DSRI": 0.920,   # Days Sales in Receivables Index
    "GMI": 0.528,    # Gross Margin Index (Beneish 1999 Table 3)
    "AQI": 0.404,    # Asset Quality Index
    "SGI": 0.892,    # Sales Growth Index
    "DEPI": 0.115,   # Depreciation Index
    "SGAI": -0.172,  # Sales, General and Administrative expenses Index
    "LVGI": -0.327,  # Leverage Index
    "TATA": 4.679,   # Total Accruals to Total Assets (explicit non-negotiable weight: 4.679)
}

BENEISH_THRESHOLDS: Final[Dict[str, float]] = {
    "manipulation_cutoff": -1.78,  # M > -1.78
    "gray_lower": -2.22,           # M < -2.22 is lower probability
}

# 3-State Zone Names for Beneish
BENEISH_ZONE_ELEVATED: Final[str] = "elevated"
BENEISH_ZONE_GRAY: Final[str] = "gray"
BENEISH_ZONE_LOWER: Final[str] = "lower"

# ==============================================================================
# DATA QUALITY STATES (Standardized 4-State Taxonomy)
# ==============================================================================
DATA_QUALITY_HIGH: Final[str] = "high_quality"
DATA_QUALITY_PARTIAL: Final[str] = "partial"
DATA_QUALITY_NOT_COMPUTABLE: Final[str] = "not_computable"
DATA_QUALITY_INCOMPATIBLE: Final[str] = "incompatible_type"

# Status values
STATUS_COMPUTED: Final[str] = "computed"
STATUS_NOT_COMPUTABLE: Final[str] = "not_computable"
STATUS_INCOMPATIBLE: Final[str] = "incompatible_type"

# Sectors strictly barred from Altman Z-score calculation
INCOMPATIBLE_ALTMAN_SECTORS: Final[frozenset[str]] = frozenset({
    "bank",
    "banking",
    "nbfc",
    "financial_services",
    "insurance",
    "finance",
})
