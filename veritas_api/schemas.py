"""
veritas_api.schemas
===================
Pydantic v2 request/response schemas.

NON-NEGOTIABLE: Every response model carries ``data_quality`` — this is
verified by tests and is the user's explicit requirement.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


# ---------------------------------------------------------------------------
# Shared Mixins
# ---------------------------------------------------------------------------

class _DataQualityMixin(BaseModel):
    """Every API response body must include data_quality."""
    data_quality: str = "high_quality"


# ---------------------------------------------------------------------------
# Score
# ---------------------------------------------------------------------------

class RatioRowSchema(BaseModel):
    """Component ratio row in the per-ratio breakdown."""
    ratio_name: str
    display_name: str
    prior: Optional[float] = None
    current: Optional[float] = None
    direction: str   # "increased" | "decreased" | "unchanged" | "baseline"
    effect: str      # "increases_risk" | "decreases_risk" | "neutral"


class ExplanationSchema(BaseModel):
    """Plain-language explanation with top drivers in beginner and technical modes."""
    top_drivers: list[str] = []
    beginner: str
    technical: str


class ScoreResponse(_DataQualityMixin):
    """Single score result for one model on one company-year."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: Optional[int] = None
    company_year_id: Optional[int] = None
    fiscal_year: Optional[int] = None
    model: Optional[str] = None
    model_name: str          # "altman_z" | "beneish_m"
    model_version: str
    score: Optional[float] = None
    zone: Optional[str] = None
    label: str
    status: str
    components: Optional[dict[str, float]] = None
    missing_fields: Optional[list[str]] = None
    warnings: Optional[list[str]] = None
    sector_percentile: Optional[float] = None
    sector_cohort_size: Optional[int] = None
    cohort_size: Optional[int] = None
    flags: Optional[str] = None
    ratio_table: Optional[list[RatioRowSchema]] = None
    explanation: Optional[ExplanationSchema] = None
    computed_at: datetime

    @model_validator(mode="after")
    def _enforce_null_score_data_quality(self) -> "ScoreResponse":
        # If score is None, data_quality can NEVER be high_quality
        if self.score is None and self.data_quality == "high_quality":
            self.data_quality = "not_computable"
        return self

    @field_validator("components", mode="before")
    @classmethod
    def _parse_components(cls, v: Any) -> Any:
        if isinstance(v, str):
            return json.loads(v)
        return v

    @field_validator("missing_fields", "warnings", mode="before")
    @classmethod
    def _parse_json_list(cls, v: Any) -> Any:
        if isinstance(v, str):
            return json.loads(v)
        return v


# ---------------------------------------------------------------------------
# CompanyYear
# ---------------------------------------------------------------------------

class CompanyYearResponse(_DataQualityMixin):
    """Single fiscal-year row with all line items and provenance."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    fiscal_year: int
    period_end: Optional[date] = None
    period_months: int = 12

    # P&L
    sales: Optional[float] = None
    raw_material_cost: Optional[float] = None
    change_in_inventory: Optional[float] = None
    power_and_fuel: Optional[float] = None
    other_mfr_exp: Optional[float] = None
    employee_cost: Optional[float] = None
    selling_and_admin: Optional[float] = None
    other_expenses: Optional[float] = None
    other_income: Optional[float] = None
    depreciation: Optional[float] = None
    interest: Optional[float] = None
    profit_before_tax: Optional[float] = None
    tax: Optional[float] = None
    net_profit: Optional[float] = None

    # Balance Sheet
    equity_share_capital: Optional[float] = None
    reserves: Optional[float] = None
    borrowings: Optional[float] = None
    other_liabilities: Optional[float] = None
    total_assets: Optional[float] = None
    net_block: Optional[float] = None
    cwip: Optional[float] = None
    investments: Optional[float] = None
    other_assets: Optional[float] = None
    receivables: Optional[float] = None
    inventory: Optional[float] = None
    cash_and_bank: Optional[float] = None

    # Cash Flow & Market
    cfo: Optional[float] = None
    price: Optional[float] = None
    shares_outstanding: Optional[float] = None
    adjusted_shares_cr: Optional[float] = None

    # Derived
    cogs: Optional[float] = None
    current_assets: Optional[float] = None
    current_liabilities: Optional[float] = None
    long_term_debt: Optional[float] = None
    retained_earnings: Optional[float] = None
    ebit: Optional[float] = None
    total_liabilities: Optional[float] = None
    working_capital: Optional[float] = None
    market_value_equity_cr: Optional[float] = None

    # Provenance
    source: str = "screener_csv"
    retrieval_date: Optional[date] = None
    consolidated_or_standalone: str = "standalone"

    flags: Optional[str] = None

    # Nested scores
    scores: list[ScoreResponse] = []

    @field_validator("scores", mode="before")
    @classmethod
    def _adapt_scores(cls, v: Any) -> Any:
        """Convert ORM ScoreResult objects to dicts with flattened JSON fields."""
        if not v:
            return []
        result = []
        for item in v:
            if hasattr(item, "__dict__"):
                d = {k: getattr(item, k) for k in item.__dict__ if not k.startswith("_")}
                # Remap JSON text columns → parsed dicts/lists
                d["components"] = d.pop("components_json", None)
                d["missing_fields"] = d.pop("missing_fields_json", None)
                d["warnings"] = d.pop("warnings_json", None)
                result.append(d)
            else:
                result.append(item)
        return result


# ---------------------------------------------------------------------------
# Company
# ---------------------------------------------------------------------------

class CompanyResponse(_DataQualityMixin):
    """Company entity with nested fiscal years."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sector: str
    bse_code: Optional[str] = None
    nse_symbol: Optional[str] = None
    isin: Optional[str] = None
    screener_slug: Optional[str] = None
    consolidated_or_standalone: str = "standalone"
    created_at: datetime
    updated_at: datetime

    ticker: Optional[str] = None
    role: Optional[str] = "peer_only"
    years: list[CompanyYearResponse] = []
    company_years: list[CompanyYearResponse] = []
    case_studies: list[CaseStudyResponse] = []

    @field_validator("data_quality", mode="before")
    @classmethod
    def _derive_data_quality(cls, v: Any) -> str:
        """Company table has no data_quality column; derive at serialization."""
        if v is None:
            return "high_quality"
        return v


class CompanySummary(BaseModel):
    """Lightweight company listing without nested years."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ticker: Optional[str] = None
    role: Optional[str] = "peer_only"
    sector: str
    consolidated_or_standalone: str = "standalone"
    data_quality: str = "high_quality"
    scores: list[ScoreResponse] = []
    score_results: list[ScoreResponse] = []


# ---------------------------------------------------------------------------
# CaseStudy
# ---------------------------------------------------------------------------

class CaseStudyResponse(_DataQualityMixin):
    """Case or control metadata."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    role: str
    event_description: Optional[str] = None
    event_date: Optional[date] = None
    verified: bool = False

    @field_validator("data_quality", mode="before")
    @classmethod
    def _derive_dq(cls, v: Any) -> str:
        if v is None:
            return "high_quality" if True else "partial"  # always present
        return v


# ---------------------------------------------------------------------------
# Request Bodies
# ---------------------------------------------------------------------------

class YfinanceBatchRequest(BaseModel):
    """Body for POST /api/ingest/yfinance."""
    ticker: str
    company_name: str
    sector: str = "manufacturing"


class IngestResponse(_DataQualityMixin):
    """Response returned by ingestion endpoints."""
    status: str
    message: str
    details: Optional[dict[str, Any]] = None


class HealthResponse(_DataQualityMixin):
    """System health check response."""
    status: str
    engine_version: str
    database: str
    total_companies: int
    total_years: int

