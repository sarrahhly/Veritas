import os
import json
import pandas as pd
import numpy as np

from veritas_scoring.run_scoring import run_scoring
from veritas_scoring.beneish import compute_beneish
from veritas_scoring.altman import compute_altman
from veritas_scoring.applicability import check_model_applicability, get_company_config
from veritas_scoring.constants import (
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

# Load canonical data for reference
DATA_CSV = os.path.join(os.path.dirname(__file__), '..', 'data', 'canonical.csv')
DF = pd.read_csv(DATA_CSV)

def test_constants_definitions():
    """Verify coefficients match non-negotiable specifications and peer-reviewed literature."""
    # Altman Z = 1.2*X1 + 1.4*X2 + 3.3*X3 + 0.6*X4 + 1.0*X5
    assert ALTMAN_COEFFICIENTS["X1"] == 1.2
    assert ALTMAN_COEFFICIENTS["X2"] == 1.4
    assert ALTMAN_COEFFICIENTS["X3"] == 3.3
    assert ALTMAN_COEFFICIENTS["X4"] == 0.6
    assert ALTMAN_COEFFICIENTS["X5"] == 1.0

    # Beneish M 8-variable model with TATA weight 4.679
    assert len(BENEISH_COEFFICIENTS) == 9  # intercept + 8 indices
    assert BENEISH_COEFFICIENTS["TATA"] == 4.679
    assert BENEISH_COEFFICIENTS["LVGI"] == -0.327
    assert BENEISH_COEFFICIENTS["intercept"] == -4.84
    assert BENEISH_COEFFICIENTS["DSRI"] == 0.920
    assert BENEISH_COEFFICIENTS["GMI"] == 0.528
    assert BENEISH_COEFFICIENTS["AQI"] == 0.404
    assert BENEISH_COEFFICIENTS["SGI"] == 0.892
    assert BENEISH_COEFFICIENTS["DEPI"] == 0.115
    assert BENEISH_COEFFICIENTS["SGAI"] == -0.172

def test_compute_beneish_hand_worked_agreement():
    """Hand-worked example verifying veritas_scoring.beneish matches published definitions + CF TATA:
      t-1: Sales=1000, Rec=100, COGS=600, CA=400, NetBlock=400, TA=1000, Dep=100, SGA=100, CL=200, LTD=300
      t:   Sales=1500, Rec=225, COGS=1200, CA=450, NetBlock=450, TA=1500, Dep=50, SGA=180, CL=450, LTD=450, NP=150, CFO=0
      -> DSRI=1.5, GMI=2.0, AQI=2.0, SGI=1.5, DEPI=2.0, SGAI=1.2, LVGI=1.2, TATA=0.1
      -> M = -0.1589 (elevated / high)
    """
    df_hand = pd.DataFrame([
        {
            'company': 'HandCo', 'fiscal_year': 2022, 'sales': 1000.0, 'receivables': 100.0,
            'cogs': 600.0, 'current_assets': 400.0, 'net_block': 400.0, 'total_assets': 1000.0,
            'depreciation': 100.0, 'selling_and_admin': 100.0, 'current_liabilities': 200.0,
            'long_term_debt': 300.0, 'net_profit': 120.0, 'cfo': 120.0,
        },
        {
            'company': 'HandCo', 'fiscal_year': 2023, 'sales': 1500.0, 'receivables': 225.0,
            'cogs': 1200.0, 'current_assets': 450.0, 'net_block': 450.0, 'total_assets': 1500.0,
            'depreciation': 50.0, 'selling_and_admin': 180.0, 'current_liabilities': 450.0,
            'long_term_debt': 450.0, 'net_profit': 150.0, 'cfo': 0.0,
        },
    ])
    res = compute_beneish(df_hand, 'HandCo', 2023)
    assert res['status'] == STATUS_COMPUTED
    assert abs(res['components']['DSRI'] - 1.5) < 1e-9
    assert abs(res['components']['GMI'] - 2.0) < 1e-9
    assert abs(res['components']['AQI'] - 2.0) < 1e-9
    assert abs(res['components']['SGI'] - 1.5) < 1e-9
    assert abs(res['components']['DEPI'] - 2.0) < 1e-9
    assert abs(res['components']['SGAI'] - 1.2) < 1e-9
    assert abs(res['components']['LVGI'] - 1.2) < 1e-9
    assert abs(res['components']['TATA'] - 0.1) < 1e-9
    assert abs(res['m_score'] - (-0.1589)) < 1e-6
    assert res['zone'] == 'elevated'


def test_compute_beneish_known_row():
    # Use Bhushan Steel 2018 which has complete data
    result = compute_beneish(DF, 'Bhushan Steel', 2018)
    assert result['m_score'] is not None
    assert isinstance(result['m_score'], float)
    assert result['label'] in ('low', 'medium', 'high')
    assert result['missing_fields'] == []
    assert result['status'] == STATUS_COMPUTED
    assert result['data_quality'] in (DATA_QUALITY_HIGH, DATA_QUALITY_PARTIAL)
    assert result['model_version'] == MODEL_VERSION
    assert isinstance(result['warnings'], list)

def test_compute_altman_known_row():
    # Use JSW Steel 2022 which has full data
    result = compute_altman(DF, 'JSW Steel', 2022, {})
    assert result['z_score'] is not None
    assert -5.0 < result['z_score'] < 10.0
    assert result['label'] in ('low', 'medium', 'high')
    assert result['missing_fields'] == []
    assert result['status'] == STATUS_COMPUTED
    assert result['data_quality'] in (DATA_QUALITY_HIGH, DATA_QUALITY_PARTIAL)
    assert result['model_version'] == MODEL_VERSION
    assert isinstance(result['warnings'], list)

def test_missing_data_handling():
    # Missing required field in current year
    df_missing = pd.DataFrame({
        'company': ['TestCo'],
        'fiscal_year': [2020],
        'sales': [np.nan],
        'cogs': [1000],
        'receivables': [200],
        'current_assets': [500],
        'current_liabilities': [300],
        'net_block': [100],
        'total_assets': [1500],
        'depreciation': [50],
        'selling_and_admin': [80],
        'long_term_debt': [400],
        'net_profit': [120],
        'cfo': [140],
    })
    res = compute_beneish(df_missing, 'TestCo', 2020)
    assert res['m_score'] is None
    assert res['label'] == 'insufficient data'
    assert res['status'] == STATUS_NOT_COMPUTABLE
    assert res['data_quality'] == DATA_QUALITY_NOT_COMPUTABLE
    assert 'sales' in res['missing_fields']

def test_altman_bank_nbfc_exclusion():
    """No Altman for banks/NBFCs non-negotiable."""
    bank_config = get_company_config("HDFC Bank", sector="bank")
    assert bank_config["apply_altman"] is False

    res = compute_altman(DF, "JSW Steel", 2022, bank_config)
    assert res["z_score"] is None
    assert res["status"] == STATUS_INCOMPATIBLE
    assert res["data_quality"] == DATA_QUALITY_INCOMPATIBLE
    assert len(res["warnings"]) > 0

def test_beneish_missing_prior_year():
    """No Beneish without a complete prior year non-negotiable."""
    # Year 2012 for Bhushan Steel has no 2011 in dataset
    res = compute_beneish(DF, "Bhushan Steel", 2012)
    assert res["m_score"] is None
    assert res["status"] == STATUS_NOT_COMPUTABLE
    assert res["data_quality"] == DATA_QUALITY_NOT_COMPUTABLE
    assert "previous_year" in res["missing_fields"]

def test_run_scoring_outputs():
    # Run scoring and verify output integrity
    results = run_scoring()
    json_path = os.path.join(os.path.dirname(__file__), '..', 'results.json')
    csv_path = os.path.join(os.path.dirname(__file__), '..', 'results_flat.csv')
    assert os.path.exists(json_path)
    assert os.path.exists(csv_path)

    # Verify row count matches canonical dataset (39 company-year rows)
    flat = pd.read_csv(csv_path)
    canonical = pd.read_csv(os.path.join(os.path.dirname(__file__), '..', 'data', 'canonical.csv'))
    assert len(flat) == len(canonical)

    # Verify scores are never merged
    for company, years in results.items():
        for year, year_data in years.items():
            assert "beneish" in year_data
            assert "altman" in year_data
            # Distinct independent scores
            assert "merged_score" not in year_data
            assert "composite_score" not in year_data

            b = year_data["beneish"]
            a = year_data["altman"]
            for s in (b, a):
                assert "status" in s
                assert "data_quality" in s
                assert "model_version" in s
                assert "warnings" in s
                assert s["data_quality"] in (
                    DATA_QUALITY_HIGH,
                    DATA_QUALITY_PARTIAL,
                    DATA_QUALITY_NOT_COMPUTABLE,
                    DATA_QUALITY_INCOMPATIBLE,
                )
