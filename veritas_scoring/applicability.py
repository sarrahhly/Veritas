"""
Veritas Scoring Engine — Industry & Model Applicability Rules
"""

from typing import Dict, Any

# Sectors strictly incompatible with Altman Z-score original manufacturing model
INCOMPATIBLE_ALTMAN_SECTORS = {
    "bank",
    "banking",
    "nbfc",
    "financial_services",
    "insurance",
    "finance",
}

def check_model_applicability(sector: str) -> Dict[str, bool]:
    """Check whether Altman and Beneish models are applicable to a given sector.
    
    Args:
        sector: Sector identifier or name (case-insensitive).
        
    Returns:
        Dict with boolean flags 'apply_altman' and 'apply_beneish'.
    """
    clean_sector = (sector or "").strip().lower()
    
    apply_altman = clean_sector not in INCOMPATIBLE_ALTMAN_SECTORS
    # Beneish model is designed for operating non-financial firms
    apply_beneish = clean_sector not in INCOMPATIBLE_ALTMAN_SECTORS

    return {
        "apply_altman": apply_altman,
        "apply_beneish": apply_beneish,
        "reason_altman": (
            "Altman Z-Score (1968) is structurally inapplicable to banks and NBFCs "
            "as working capital and debt leverage metrics do not carry the same economic meaning."
            if not apply_altman else ""
        ),
        "reason_beneish": (
            "Beneish M-Score is designed for non-financial operating firms."
            if not apply_beneish else ""
        ),
    }

def get_company_config(company: str, sector: str = "manufacturing") -> Dict[str, Any]:
    """Return applicability configuration for a company.
    
    Default sector is manufacturing unless specified.
    """
    applicability = check_model_applicability(sector)
    return {
        "company": company,
        "sector": sector,
        "apply_altman": applicability["apply_altman"],
        "apply_beneish": applicability["apply_beneish"],
        "reason_altman": applicability["reason_altman"],
        "reason_beneish": applicability["reason_beneish"],
    }
