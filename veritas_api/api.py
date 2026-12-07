"""
veritas_api.api
===============
FastAPI router providing JSON API endpoints for Veritas.
Every response carries data_quality information.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from veritas_engine.constants import MODEL_VERSION

from .database import get_db
from .enrichment import enrich_company_years, enrich_score
from .ingest.screener_csv import ingest_screener_csv
from .ingest.yfinance_batch import ingest_yfinance_ticker
from .models import CaseStudy, Company, CompanyYear, ScoreResult
from .pdf_report import generate_company_pdf_report
from .schemas import (
    CaseStudyResponse,
    CompanyResponse,
    CompanySummary,
    CompanyYearResponse,
    HealthResponse,
    IngestResponse,
    ScoreResponse,
    YfinanceBatchRequest,
)

EVENTS_PATH = Path(__file__).resolve().parent.parent / "events.json"

def _get_company_role(name: str) -> str:
    if EVENTS_PATH.exists():
        try:
            with open(EVENTS_PATH, "r", encoding="utf-8") as f:
                evs = json.load(f)
                if name in evs:
                    return evs[name].get("role", "case")
        except Exception:
            pass
    return "peer_only"

router = APIRouter(prefix="/api", tags=["veritas"])


@router.get("/health", response_model=HealthResponse)
def get_health(db: Session = Depends(get_db)) -> HealthResponse:
    """System health check and diagnostic summary."""
    company_count = db.scalar(select(func.count(Company.id))) or 0
    year_count = db.scalar(select(func.count(CompanyYear.id))) or 0

    return HealthResponse(
        status="healthy",
        engine_version=MODEL_VERSION,
        database="connected",
        total_companies=company_count,
        total_years=year_count,
        data_quality="high_quality",
    )


@router.get("/companies", response_model=List[CompanySummary])
def list_companies(db: Session = Depends(get_db)) -> List[CompanySummary]:
    """List all registered companies with data quality indicators and latest scores."""
    stmt = (
        select(Company)
        .options(
            joinedload(Company.years).joinedload(CompanyYear.scores),
        )
        .order_by(Company.name)
    )
    companies = db.scalars(stmt).unique().all()

    results = []
    for comp in companies:
        has_computed = False
        all_scores_list = []
        for y in comp.years:
            for s in y.scores:
                if s.score is not None:
                    has_computed = True
                all_scores_list.append(
                    ScoreResponse(
                        id=s.id,
                        company_id=comp.id,
                        company_year_id=y.id,
                        fiscal_year=y.fiscal_year,
                        model="altman" if s.model_name in ("altman_z", "altman") else ("beneish" if s.model_name in ("beneish_m", "beneish") else s.model_name),
                        model_name=s.model_name,
                        model_version=s.model_version,
                        score=s.score,
                        zone=s.zone,
                        label=s.label,
                        status=s.status,
                        data_quality=s.data_quality,
                        flags=y.flags,
                        computed_at=s.computed_at,
                    )
                )
        all_scores_list.sort(key=lambda x: (x.fiscal_year or 0), reverse=True)
        ticker = comp.nse_symbol or comp.bse_code or comp.isin
        dq = "high_quality" if has_computed else "not_computable"
        role = _get_company_role(comp.name)
        results.append(
            CompanySummary(
                id=comp.id,
                name=comp.name,
                ticker=ticker,
                role=role,
                sector=comp.sector,
                consolidated_or_standalone=comp.consolidated_or_standalone,
                data_quality=dq,
                scores=all_scores_list,
                score_results=all_scores_list,
            )
        )
    return results


@router.get("/companies/{company_id}", response_model=CompanyResponse)
def get_company(company_id: int, db: Session = Depends(get_db)) -> CompanyResponse:
    """Retrieve complete financial statement history and scores for a company with percentiles and explanations."""
    stmt = (
        select(Company)
        .options(
            joinedload(Company.years).joinedload(CompanyYear.scores),
            joinedload(Company.case_studies),
        )
        .where(Company.id == company_id)
    )
    company = db.scalar(stmt)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )

    years_enriched = enrich_company_years(company, db)
    comp_dict = {k: getattr(company, k) for k in company.__dict__ if not k.startswith("_")}
    comp_dict["years"] = years_enriched
    comp_dict["company_years"] = years_enriched
    comp_dict["ticker"] = company.nse_symbol or company.bse_code or company.isin
    comp_dict["role"] = _get_company_role(company.name)
    comp_dict["case_studies"] = [CaseStudyResponse.model_validate(cs) for cs in company.case_studies]
    has_computed = any(
        s.get("score") is not None for y in years_enriched for s in y.get("scores", [])
    )
    comp_dict["data_quality"] = "high_quality" if has_computed else "not_computable"
    return CompanyResponse.model_validate(comp_dict)


@router.get("/companies/{company_id}/pdf")
def get_company_pdf_report_endpoint(
    company_id: int,
    db: Session = Depends(get_db),
):
    """Generate and download a comprehensive ReportLab PDF dossier with provenance."""
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )
    try:
        pdf_bytes = generate_company_pdf_report(company_id, db)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF report: {e}",
        )
    clean_name = company.name.lower().replace(" ", "_")
    filename = f"veritas_{clean_name}_report.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )


@router.get("/companies/{company_id}/years/{fiscal_year}", response_model=CompanyYearResponse)
def get_company_year(
    company_id: int,
    fiscal_year: int,
    db: Session = Depends(get_db),
) -> CompanyYearResponse:
    """Retrieve single fiscal-year financials and scores with percentiles and explanations."""
    # Fetch company for sector
    company = db.scalar(select(Company).where(Company.id == company_id))
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )

    stmt = (
        select(CompanyYear)
        .options(joinedload(CompanyYear.scores))
        .where(
            CompanyYear.company_id == company_id,
            CompanyYear.fiscal_year == fiscal_year,
        )
    )
    cy = db.scalar(stmt)
    if not cy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Fiscal year {fiscal_year} not found for company {company_id}",
        )

    # Fetch prior year to provide prior ratio components
    prior_cy = db.scalar(
        select(CompanyYear)
        .options(joinedload(CompanyYear.scores))
        .where(
            CompanyYear.company_id == company_id,
            CompanyYear.fiscal_year == fiscal_year - 1,
        )
    )
    prior_components_map = {}
    if prior_cy:
        import json
        for ps in prior_cy.scores:
            if ps.components_json:
                try:
                    prior_components_map[ps.model_name] = json.loads(ps.components_json)
                except Exception:
                    pass

    scores_enriched = []
    for sr in sorted(cy.scores, key=lambda s: s.model_name):
        prior_comp = prior_components_map.get(sr.model_name)
        scores_enriched.append(
            enrich_score(
                sr=sr,
                company_year=cy,
                sector=company.sector,
                db=db,
                prior_components=prior_comp,
            )
        )

    cy_dict = {k: getattr(cy, k) for k in cy.__dict__ if not k.startswith("_")}
    cy_dict["scores"] = scores_enriched
    return CompanyYearResponse.model_validate(cy_dict)


@router.get("/scores/{company_id}", response_model=List[ScoreResponse])
def get_company_scores(
    company_id: int,
    model_name: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[ScoreResponse]:
    """Retrieve all scores for a company across all fiscal years with percentiles and explanations."""
    company = db.scalar(
        select(Company)
        .options(joinedload(Company.years).joinedload(CompanyYear.scores))
        .where(Company.id == company_id)
    )
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )

    years_enriched = enrich_company_years(company, db)
    all_scores = []
    valid_models = None
    if model_name:
        if model_name in ("altman", "altman_z"):
            valid_models = {"altman", "altman_z"}
        elif model_name in ("beneish", "beneish_m"):
            valid_models = {"beneish", "beneish_m"}
        else:
            valid_models = {model_name}

    for y in years_enriched:
        for s in y.get("scores", []):
            if valid_models is None or s.get("model_name") in valid_models or s.get("model") in valid_models:
                all_scores.append(ScoreResponse.model_validate(s))

    return all_scores


@router.get("/case-studies", response_model=List[CaseStudyResponse])
def list_case_studies(db: Session = Depends(get_db)) -> List[CaseStudyResponse]:
    """List all case and control reference studies."""
    stmt = select(CaseStudy).order_by(CaseStudy.company_id)
    studies = db.scalars(stmt).all()
    return [CaseStudyResponse.model_validate(s) for s in studies]


@router.get("/backtest")
def get_backtest_summary(db: Session = Depends(get_db)) -> dict:
    """Return retrospective backtest summary with DB fiscal-year spans per company."""
    bt_path = Path(__file__).resolve().parent.parent / "backtest_summary.json"
    if not bt_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="backtest_summary.json not found",
        )
    with open(bt_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Attach first/last fiscal year in DB per company for lead-time bound transparency
    spans = {}
    rows = db.execute(
        select(
            Company.name,
            func.min(CompanyYear.fiscal_year),
            func.max(CompanyYear.fiscal_year),
        )
        .join(CompanyYear, CompanyYear.company_id == Company.id)
        .group_by(Company.id, Company.name)
    ).all()
    for name, min_fy, max_fy in rows:
        spans[name] = {"first_fiscal_year": min_fy, "last_fiscal_year": max_fy}

    data["company_year_spans"] = spans
    data["data_quality"] = "high_quality"
    return data


@router.post("/ingest/screener-csv", response_model=IngestResponse)
async def upload_screener_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> IngestResponse:
    """
    Ingest a Screener.in / canonical CSV file.
    Parses statements, updates database, and computes scores via veritas_engine.
    """
    try:
        content = await file.read()
        summary = ingest_screener_csv(file_content=content, db=db)
        return IngestResponse(
            status="success",
            message=f"Successfully ingested {summary['companies_processed']} companies and {summary['years_processed']} fiscal years.",
            details=summary,
            data_quality="high_quality",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV ingestion failed: {str(e)}",
        )


@router.post("/ingest/yfinance", response_model=IngestResponse)
def trigger_yfinance_batch(
    payload: YfinanceBatchRequest,
    background_tasks: BackgroundTasks,
) -> IngestResponse:
    """
    Enqueue a background batch ingestion job from Yahoo Finance.
    
    NON-NEGOTIABLE:
    - Never fetches while a user waits.
    - Background task isolation protects existing DB data against upstream failure.
    """
    background_tasks.add_task(
        ingest_yfinance_ticker,
        ticker_symbol=payload.ticker,
        company_name=payload.company_name,
        sector=payload.sector,
    )

    return IngestResponse(
        status="accepted",
        message=f"Background ingestion initiated for {payload.company_name} ({payload.ticker}).",
        details={"ticker": payload.ticker, "company": payload.company_name},
        data_quality="high_quality",
    )
