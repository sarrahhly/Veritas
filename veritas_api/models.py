"""
veritas_api.models
==================
SQLAlchemy ORM models with full provenance columns.

Tables
------
- **Company**     — master entity (sector, identifiers, statement type)
- **CompanyYear** — one row per fiscal year per company (all line items + provenance)
- **ScoreResult** — one row per model per company-year (score, zone, components, warnings)
- **CaseStudy**   — event metadata for case/control classification
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

# ---------------------------------------------------------------------------
# Company
# ---------------------------------------------------------------------------

class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    sector: Mapped[str] = mapped_column(String(100), nullable=False, default="manufacturing")
    bse_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    nse_symbol: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    isin: Mapped[Optional[str]] = mapped_column(String(12), nullable=True)
    screener_slug: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    consolidated_or_standalone: Mapped[str] = mapped_column(
        String(20), nullable=False, default="standalone",
    )  # "consolidated" | "standalone" | "unknown"

    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now(), nullable=False,
    )

    # relationships
    years: Mapped[list["CompanyYear"]] = relationship(
        back_populates="company", cascade="all, delete-orphan",
    )
    case_studies: Mapped[list["CaseStudy"]] = relationship(
        back_populates="company", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Company id={self.id} name={self.name!r}>"


# ---------------------------------------------------------------------------
# CompanyYear
# ---------------------------------------------------------------------------

class CompanyYear(Base):
    __tablename__ = "company_years"
    __table_args__ = (
        UniqueConstraint("company_id", "fiscal_year", name="uq_company_fiscal_year"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False,
    )
    fiscal_year: Mapped[int] = mapped_column(Integer, nullable=False)
    period_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    period_months: Mapped[int] = mapped_column(Integer, nullable=False, default=12)

    # ---- P&L line items (all nullable) ----
    sales: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    raw_material_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    change_in_inventory: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    power_and_fuel: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    other_mfr_exp: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    employee_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    selling_and_admin: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    other_expenses: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    other_income: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    depreciation: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    interest: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    profit_before_tax: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tax: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    net_profit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ---- Balance Sheet line items ----
    equity_share_capital: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reserves: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    borrowings: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    other_liabilities: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_assets: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    net_block: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cwip: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    investments: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    other_assets: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    receivables: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    inventory: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cash_and_bank: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ---- Cash Flow ----
    cfo: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ---- Market data ----
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    shares_outstanding: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    adjusted_shares_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ---- Derived columns (computed on ingest, stored for audit trail) ----
    cogs: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_assets: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_liabilities: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    long_term_debt: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    retained_earnings: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ebit: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    total_liabilities: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    working_capital: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    market_value_equity_cr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ---- Provenance ----
    source: Mapped[str] = mapped_column(
        String(50), nullable=False, default="screener_csv",
    )  # "screener_csv" | "yfinance" | "manual"
    retrieval_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    consolidated_or_standalone: Mapped[str] = mapped_column(
        String(20), nullable=False, default="standalone",
    )

    # ---- Data quality ----
    statement_fields_complete: Mapped[str] = mapped_column(
        String(30), nullable=False, default="complete",
    )  # "complete" | "uses proxy" | "insufficient"
    data_quality: Mapped[str] = mapped_column(
        String(30), nullable=False, default="high_quality",
    )  # "high_quality" | "partial" | "not_computable" | "incompatible_type"
    flags: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # relationships
    company: Mapped["Company"] = relationship(back_populates="years")
    scores: Mapped[list["ScoreResult"]] = relationship(
        back_populates="company_year", cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<CompanyYear company_id={self.company_id} fy={self.fiscal_year}>"


# ---------------------------------------------------------------------------
# ScoreResult
# ---------------------------------------------------------------------------

class ScoreResult(Base):
    __tablename__ = "score_results"
    __table_args__ = (
        UniqueConstraint(
            "company_year_id", "model_name",
            name="uq_company_year_model",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_year_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("company_years.id", ondelete="CASCADE"), nullable=False,
    )

    model_name: Mapped[str] = mapped_column(
        String(30), nullable=False,
    )  # "altman_z" | "beneish_m"
    model_version: Mapped[str] = mapped_column(
        String(30), nullable=False,
    )  # e.g. "veritas-0.1.0"

    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    zone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    label: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    data_quality: Mapped[str] = mapped_column(String(30), nullable=False)

    # JSON-serialized fields stored as TEXT (portable across SQLite and PostgreSQL)
    components_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    missing_fields_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    warnings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False,
    )

    # relationship
    company_year: Mapped["CompanyYear"] = relationship(back_populates="scores")

    def __repr__(self) -> str:
        return f"<ScoreResult cy={self.company_year_id} model={self.model_name}>"


# ---------------------------------------------------------------------------
# CaseStudy
# ---------------------------------------------------------------------------

class CaseStudy(Base):
    __tablename__ = "case_studies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(20), nullable=False,
    )  # "case" | "control"
    event_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    event_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # relationship
    company: Mapped["Company"] = relationship(back_populates="case_studies")

    def __repr__(self) -> str:
        return f"<CaseStudy company_id={self.company_id} role={self.role!r}>"
