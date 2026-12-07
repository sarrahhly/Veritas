"""
Veritas Scoring Engine — Canonical Model Constants & Thresholds
Package Version: veritas-0.1.0

NON-NEGOTIABLE POLICY:
All coefficients, parameters, and classification thresholds are drawn
directly from published academic literature and MUST NEVER be modified,
re-weighted, or calibrated to fit empirical test samples.
"""

MODEL_VERSION = "veritas-0.1.0"

# ==============================================================================
# ALTMAN Z-SCORE (1968 Original Manufacturing Model)
# Altman, Edward I. (1968). "Financial Ratios, Discriminant Analysis and the
# Prediction of Corporate Bankruptcy". Journal of Finance, 23(4), 589-609.
#
# Formula: Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
# ==============================================================================
ALTMAN_COEFFICIENTS = {
    "X1": 1.2,  # Working Capital / Total Assets
    "X2": 1.4,  # Retained Earnings / Total Assets
    "X3": 3.3,  # EBIT / Total Assets
    "X4": 0.6,  # Market Value of Equity / Total Liabilities
    "X5": 1.0,  # Sales / Total Assets
}

ALTMAN_THRESHOLDS = {
    "distress_cutoff": 1.81,  # Z < 1.81: Elevated distress signal (Distress zone)
    "safe_cutoff": 2.99,      # Z > 2.99: Lower distress signal (Safe zone)
    # 1.81 <= Z <= 2.99: Indeterminate / Gray zone
}

# ==============================================================================
# BENEISH M-SCORE (1999 8-Variable Model)
# Beneish, Messod D. (1999). "The Detection of Earnings Manipulation".
# Financial Analysts Journal, 55(5), 24-36.
#
# Formula:
# M = -4.84 + 0.920*DSRI + 0.528*GMI + 0.404*AQI + 0.892*SGI
#     + 0.115*DEPI - 0.172*SGAI - 0.327*LVGI + 4.679*TATA
# ==============================================================================
BENEISH_COEFFICIENTS = {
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

BENEISH_THRESHOLDS = {
    "manipulation_cutoff": -1.78,  # M > -1.78: Elevated manipulation probability
    "gray_lower": -2.22,           # -2.22 <= M <= -1.78: Gray zone; M < -2.22: Lower probability
}

# ==============================================================================
# DATA QUALITY STATES (Standardized Taxonomy)
# ==============================================================================
DATA_QUALITY_HIGH = "high_quality"
DATA_QUALITY_PARTIAL = "partial"
DATA_QUALITY_NOT_COMPUTABLE = "not_computable"
DATA_QUALITY_INCOMPATIBLE = "incompatible_type"

# Status values
STATUS_COMPUTED = "computed"
STATUS_NOT_COMPUTABLE = "not_computable"
STATUS_INCOMPATIBLE = "incompatible_type"
