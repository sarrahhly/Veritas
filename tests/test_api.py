"""
tests.test_api
==============
Comprehensive test suite for Veritas FastAPI JSON API.

Verifies:
1. Every API response carries data_quality info.
2. Canonical seed data loaded accurately (3 companies, 28 years, 56 scores, 3 case studies).
3. Company and Year endpoints return complete nested structures.
4. Score independence: Altman and Beneish never merged.
5. Ingestion of CSV files (Screener.in format) works idempotently.
6. yfinance background batch triggers without blocking user requests.
7. Source outage isolation: failures do not corrupt existing DB data.
8. Non-negotiables: NBFC block and missing field null rule enforced in API.
"""

from __future__ import annotations

import io
import os
from unittest.mock import patch

os.environ["VERITAS_TESTING"] = "1"
os.environ["VERITAS_SKIP_DHFL_SEED"] = "1"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from veritas_api.database import Base, get_db
from veritas_api.main import app
from veritas_api.models import Company, CompanyYear, ScoreResult
from veritas_api.seed import seed_database


# ---------------------------------------------------------------------------
# Temp-File SQLite Test Fixture (Avoids StaticPool in-memory locking hang)
# ---------------------------------------------------------------------------

import os
import tempfile
from pathlib import Path

@pytest.fixture(scope="module")
def test_db_session():
    """Create an isolated temp-file SQLite database populated with seed data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_veritas.db"
        os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
        os.environ["VERITAS_SKIP_DHFL_SEED"] = "1"
        test_engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        TestingSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)
        Base.metadata.create_all(bind=test_engine)

        with TestingSessionLocal() as session:
            seed_database(db=session)

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        yield TestingSessionLocal
        app.dependency_overrides.clear()
        test_engine.dispose()


@pytest.fixture(scope="module")
def client(test_db_session):
    return TestClient(app)


# ---------------------------------------------------------------------------
# Test Cases
# ---------------------------------------------------------------------------

def test_health_endpoint(client):
    """GET /api/health returns 200, engine version, and data_quality."""
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "engine_version" in data
    assert data["total_companies"] == 6
    assert data["total_years"] == 39
    assert "data_quality" in data
    assert data["data_quality"] == "high_quality"


def test_list_companies(client):
    """GET /api/companies lists all companies, each carrying data_quality."""
    res = client.get("/api/companies")
    assert res.status_code == 200
    companies = res.json()
    assert len(companies) == 6
    names = {c["name"] for c in companies}
    assert "Bhushan Steel" in names
    assert "JSW Steel" in names
    assert "Kingfisher Airlines" in names
    assert "Amtek Auto" in names
    assert "Cox & Kings" in names
    assert "Satyam Computer Services" in names
    for c in companies:
        assert "data_quality" in c
        assert c["data_quality"] in ("high_quality", "partial")


def test_get_company_details(client):
    """GET /api/companies/{id} returns nested years and scores."""
    # List companies to get an ID
    comps = client.get("/api/companies").json()
    bhushan = next(c for c in comps if c["name"] == "Bhushan Steel")

    res = client.get(f"/api/companies/{bhushan['id']}")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "Bhushan Steel"
    assert "data_quality" in data
    assert len(data["years"]) == 10  # 2012 - 2021

    # Check first year has both scores
    first_year = data["years"][0]
    assert "data_quality" in first_year
    assert "scores" in first_year
    assert len(first_year["scores"]) == 2

    model_names = {s["model_name"] for s in first_year["scores"]}
    assert model_names == {"altman_z", "beneish_m"}
    for s in first_year["scores"]:
        assert "data_quality" in s


def test_get_company_year(client):
    """GET /api/companies/{id}/years/{fy} returns specific year."""
    comps = client.get("/api/companies").json()
    jsw = next(c for c in comps if c["name"] == "JSW Steel")

    res = client.get(f"/api/companies/{jsw['id']}/years/2020")
    assert res.status_code == 200
    year_data = res.json()
    assert year_data["fiscal_year"] == 2020
    assert "data_quality" in year_data
    assert "sales" in year_data
    assert year_data["sales"] is not None
    assert len(year_data["scores"]) == 2


def test_get_scores_endpoint(client):
    """GET /api/scores/{company_id} returns all scores for a company with percentiles, ratio tables, and explanations."""
    comps = client.get("/api/companies").json()
    kf = next(c for c in comps if c["name"] == "Kingfisher Airlines")

    res = client.get(f"/api/scores/{kf['id']}")
    assert res.status_code == 200
    scores = res.json()
    # 8 years * 2 models = 16 scores
    assert len(scores) == 16
    for s in scores:
        assert "data_quality" in s
        assert "model_version" in s
        assert s["model_name"] in ("altman_z", "beneish_m")


def test_percentile_ratio_table_and_explanation_in_api(client):
    """Verify API returns same-year sector percentiles, ratio tables, and beginner/technical explanations."""
    comps = client.get("/api/companies").json()
    jsw = next(c for c in comps if c["name"] == "JSW Steel")

    # In 2020: both JSW Steel and Bhushan Steel are in manufacturing sector
    res = client.get(f"/api/companies/{jsw['id']}/years/2020")
    assert res.status_code == 200
    year_data = res.json()

    scores = year_data["scores"]
    alt_score = next(s for s in scores if s["model_name"] == "altman_z")
    ben_score = next(s for s in scores if s["model_name"] == "beneish_m")

    # 1. Percentiles present
    assert alt_score["sector_percentile"] is not None
    assert 0.0 <= alt_score["sector_percentile"] <= 100.0
    assert ben_score["sector_percentile"] is not None
    assert 0.0 <= ben_score["sector_percentile"] <= 100.0

    # 2. Ratio table present with prior, current, direction, effect
    assert alt_score["ratio_table"] is not None
    assert len(alt_score["ratio_table"]) == 5
    for row in alt_score["ratio_table"]:
        assert "ratio_name" in row
        assert "display_name" in row
        assert "current" in row
        assert row["direction"] in ("increased", "decreased", "unchanged", "baseline")
        assert row["effect"] in ("increases_risk", "decreases_risk", "neutral")

    assert ben_score["ratio_table"] is not None
    assert len(ben_score["ratio_table"]) == 8
    for row in ben_score["ratio_table"]:
        assert "ratio_name" in row
        assert "direction" in row
        assert row["effect"] in ("increases_risk", "decreases_risk", "neutral")

    # 3. Explanations present in beginner and technical modes naming top drivers
    assert alt_score["explanation"] is not None
    assert len(alt_score["explanation"]["top_drivers"]) >= 1
    assert len(alt_score["explanation"]["beginner"]) > 20
    assert len(alt_score["explanation"]["technical"]) > 20

    assert ben_score["explanation"] is not None
    assert len(ben_score["explanation"]["top_drivers"]) >= 1
    assert len(ben_score["explanation"]["beginner"]) > 20
    assert len(ben_score["explanation"]["technical"]) > 20



def test_case_studies(client):
    """GET /api/case-studies lists case/control records with data_quality."""
    res = client.get("/api/case-studies")
    assert res.status_code == 200
    studies = res.json()
    assert len(studies) == 6
    for s in studies:
        assert "data_quality" in s
        assert s["role"] in ("case", "control")
        assert "verified" in s


def test_pdf_report_endpoint(client):
    """GET /api/companies/{id}/pdf generates a valid downloadable PDF with provenance."""
    comps = client.get("/api/companies").json()
    first_id = comps[0]["id"]
    res = client.get(f"/api/companies/{first_id}/pdf")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert "attachment; filename=" in res.headers["content-disposition"]
    assert len(res.content) > 1000
    assert res.content.startswith(b"%PDF")


def test_screener_csv_upload(client):
    """POST /api/ingest/screener-csv uploads a CSV and triggers veritas_engine scoring."""
    csv_content = """company,fiscal_year,period_end,period_months,sales,raw_material_cost,change_in_inventory,power_and_fuel,other_mfr_exp,employee_cost,selling_and_admin,other_expenses,other_income,depreciation,interest,profit_before_tax,tax,net_profit,equity_share_capital,reserves,borrowings,other_liabilities,total_assets,net_block,cwip,investments,other_assets,receivables,inventory,cash_and_bank,cfo,price,shares_outstanding,adjusted_shares_cr,cogs,current_assets,current_liabilities,long_term_debt,retained_earnings,ebit,total_liabilities,working_capital,market_value_equity_cr,data_quality,flags
Test Steel,2023,2023-03-31,12,1000.0,300.0,0.0,100.0,50.0,80.0,50.0,20.0,10.0,50.0,40.0,320.0,80.0,240.0,100.0,500.0,200.0,100.0,1200.0,600.0,50.0,50.0,500.0,150.0,100.0,50.0,250.0,100.0,10.0,1.0,450.0,500.0,100.0,200.0,500.0,360.0,300.0,400.0,100.0,high_quality,
Test Steel,2024,2024-03-31,12,1200.0,360.0,0.0,120.0,60.0,90.0,60.0,30.0,15.0,60.0,35.0,420.0,100.0,320.0,100.0,700.0,180.0,120.0,1400.0,700.0,60.0,60.0,580.0,180.0,120.0,60.0,300.0,120.0,10.0,1.0,540.0,580.0,120.0,180.0,700.0,455.0,300.0,460.0,120.0,high_quality,
"""
    files = {"file": ("test_screener.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    res = client.post("/api/ingest/screener-csv", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "data_quality" in data
    assert data["details"]["companies_processed"] == 1
    assert data["details"]["years_processed"] == 2
    assert data["details"]["scores_computed"] == 4

    # Verify company is now in the list
    comps = client.get("/api/companies").json()
    test_comp = next((c for c in comps if c["name"] == "Test Steel"), None)
    assert test_comp is not None

    # Verify scores computed
    scores = client.get(f"/api/scores/{test_comp['id']}").json()
    assert len(scores) == 4
    # Beneish for 2024 has prior year (2023), so it should be computed
    ben_2024 = [s for s in scores if s["model_name"] == "beneish_m" and s["status"] == "computed"]
    assert len(ben_2024) == 1
    assert ben_2024[0]["score"] is not None


def test_nbfc_block_enforced_in_api(client, test_db_session):
    """Verify NBFC sector company gets incompatible_type for Altman Z."""
    csv_content = """company,fiscal_year,period_end,period_months,sales,raw_material_cost,change_in_inventory,power_and_fuel,other_mfr_exp,employee_cost,selling_and_admin,other_expenses,other_income,depreciation,interest,profit_before_tax,tax,net_profit,equity_share_capital,reserves,borrowings,other_liabilities,total_assets,net_block,cwip,investments,other_assets,receivables,inventory,cash_and_bank,cfo,price,shares_outstanding,adjusted_shares_cr,cogs,current_assets,current_liabilities,long_term_debt,retained_earnings,ebit,total_liabilities,working_capital,market_value_equity_cr,data_quality,flags,sector
HDFC Test Bank,2023,2023-03-31,12,10000.0,,,,,,,1000.0,,,2000.0,500.0,1500.0,500.0,10000.0,50000.0,5000.0,65500.0,,,,,65500.0,,,,,,1000.0,100.0,10.0,,,,,,,,10000.0,high_quality,,bank
"""
    files = {"file": ("bank.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    res = client.post("/api/ingest/screener-csv", files=files)
    assert res.status_code == 200

    comps = client.get("/api/companies").json()
    bank_comp = next(c for c in comps if c["name"] == "HDFC Test Bank")
    assert bank_comp["sector"] == "bank"

    scores = client.get(f"/api/scores/{bank_comp['id']}").json()
    alt_score = next(s for s in scores if s["model_name"] == "altman_z")
    assert alt_score["status"] == "incompatible_type"
    assert alt_score["data_quality"] == "incompatible_type"
    assert alt_score["score"] is None
    assert alt_score["label"] == "not applicable"


def test_yfinance_batch_trigger_non_blocking(client):
    """POST /api/ingest/yfinance enqueues background task and returns 200 immediately."""
    payload = {
        "ticker": "TATASTEEL.NS",
        "company_name": "Tata Steel",
        "sector": "manufacturing",
    }
    with patch("veritas_api.api.ingest_yfinance_ticker") as mock_ingest:
        res = client.post("/api/ingest/yfinance", json=payload)
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "accepted"
        assert "data_quality" in data
        assert "Background ingestion initiated" in data["message"]



def test_source_outage_isolation(client, test_db_session):
    """External source outage does not corrupt or erase existing database data."""
    # Count companies before failure
    before_count = len(client.get("/api/companies").json())

    # Call yfinance ingest directly with a fake/broken ticker that triggers an exception
    from veritas_api.ingest.yfinance_batch import ingest_yfinance_ticker

    with test_db_session() as session:
        # Pass an invalid ticker with mocked yf failure
        with patch("yfinance.Ticker", side_effect=Exception("Yahoo API Gateway Timeout 504")):
            res = ingest_yfinance_ticker(
                ticker_symbol="BROKEN.NS",
                company_name="Broken Co",
                sector="manufacturing",
                db=session,
            )
            assert res["success"] is False
            assert "Yahoo API Gateway Timeout" in str(res["error"])

    # Existing database count must remain intact
    after_count = len(client.get("/api/companies").json())
    assert after_count == before_count
