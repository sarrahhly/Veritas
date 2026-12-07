"""
veritas_api.ingest.yfinance_batch
=================================
Batch ingestion from Yahoo Finance (yfinance) for listed companies.

Strict Policy:
- Background-only execution. Never fetch while a user waits.
- No scraping.
- Source isolation: Network or provider outages (e.g. rate limits, network down)
  are caught and logged, leaving already-ingested data completely untouched.
- Scores every successfully fetched company-year with veritas_engine.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from veritas_engine import (
    calculate_altman,
    calculate_beneish,
)
from ..database import SessionLocal
from ..models import Company, CompanyYear
from .screener_csv import _upsert_score_result

logger = logging.getLogger(__name__)


def ingest_yfinance_ticker(
    ticker_symbol: str,
    company_name: str,
    sector: str = "manufacturing",
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    """
    Ingest financial history for a single ticker via yfinance.
    Safe against network and provider failures.
    """
    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True

    result: Dict[str, Any] = {
        "ticker": ticker_symbol,
        "company": company_name,
        "success": False,
        "years_processed": 0,
        "error": None,
    }

    try:
        import yfinance as yf
    except ImportError as e:
        result["error"] = f"yfinance not installed: {e}"
        logger.error(result["error"])
        if own_session:
            db.close()
        return result

    try:
        logger.info(f"Starting yfinance batch ingest for {ticker_symbol} ({company_name})")
        ticker = yf.Ticker(ticker_symbol)

        # Retrieve statements - yfinance returns DataFrames indexed by statement items
        income_stmt = ticker.financials
        balance_sheet = ticker.balance_sheet
        cashflow = ticker.cashflow

        if income_stmt is None or income_stmt.empty:
            result["error"] = f"No financials returned by yfinance for {ticker_symbol}"
            logger.warning(result["error"])
            if own_session:
                db.close()
            return result

        # 1. Ensure Company exists
        company_stmt = select(Company).where(Company.name == company_name)
        company = db.scalar(company_stmt)
        if not company:
            company = Company(
                name=company_name,
                sector=sector,
                nse_symbol=ticker_symbol.replace(".NS", "") if ticker_symbol.endswith(".NS") else None,
                bse_code=ticker_symbol.replace(".BO", "") if ticker_symbol.endswith(".BO") else None,
                consolidated_or_standalone="consolidated",
            )
            db.add(company)
            db.flush()
        else:
            if sector and company.sector != sector:
                company.sector = sector
                db.flush()

        # Dates in yfinance columns are Timestamps, typically ordered latest to oldest
        all_dates = sorted(list(income_stmt.columns))

        prior_stmt_dict: Optional[Dict[str, Any]] = None

        for col_date in all_dates:
            dt = col_date.date() if hasattr(col_date, "date") else None
            fy = col_date.year if hasattr(col_date, "year") else int(str(col_date)[:4])

            # Helper to safely extract value across variations of line item names
            def _get(df: Any, *keys: str) -> Optional[float]:
                if df is None or df.empty:
                    return None
                for k in keys:
                    if k in df.index:
                        val = df.loc[k, col_date]
                        try:
                            f = float(val)
                            import math
                            if not math.isnan(f):
                                # Convert raw currency to ₹ Crore if Indian rupee, or standard unit
                                # In yfinance, INR amounts are raw rupees. 1 Crore = 10^7.
                                # Let's convert to Crore (divide by 1e7)
                                return f / 10_000_000.0
                        except (ValueError, TypeError):
                            pass
                return None

            # Extract fields
            sales = _get(income_stmt, "Total Revenue", "Operating Revenue", "Revenue")
            ebit = _get(income_stmt, "EBIT", "Operating Income")
            pbt = _get(income_stmt, "Pretax Income", "Income Before Tax")
            tax = _get(income_stmt, "Tax Provision", "Income Tax Expense")
            net_profit = _get(income_stmt, "Net Income", "Net Income Common Stockholders")
            interest = _get(income_stmt, "Interest Expense", "Interest Expense Non Operating")
            depreciation = _get(income_stmt, "Reconciled Depreciation", "Depreciation And Amortization")
            sga = _get(income_stmt, "Selling General And Administration", "Selling And Marketing Expense")

            total_assets = _get(balance_sheet, "Total Assets")
            current_assets = _get(balance_sheet, "Current Assets", "Total Current Assets")
            current_liab = _get(balance_sheet, "Current Liabilities", "Total Current Liabilities")
            total_liab = _get(balance_sheet, "Total Liabilities Net Minority Interest", "Total Liabilities")
            reserves = _get(balance_sheet, "Retained Earnings", "Stockholders Equity")
            receivables = _get(balance_sheet, "Receivables", "Accounts Receivable")
            inventory = _get(balance_sheet, "Inventory")
            cash = _get(balance_sheet, "Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments")
            net_block = _get(balance_sheet, "Net PPE", "Gross PPE")
            borrowings = _get(balance_sheet, "Total Debt", "Long Term Debt")

            cfo = _get(cashflow, "Operating Cash Flow", "Cash Flow From Continuing Operating Activities")

            # Derived
            wc = None
            if current_assets is not None and current_liab is not None:
                wc = current_assets - current_liab

            # Market cap from ticker fast_info or info (scaled to Crore)
            market_cap_cr = None
            try:
                mcap = getattr(ticker.fast_info, "market_cap", None)
                if mcap:
                    market_cap_cr = float(mcap) / 10_000_000.0
            except Exception:
                pass

            # Upsert CompanyYear
            cy_stmt = select(CompanyYear).where(
                CompanyYear.company_id == company.id,
                CompanyYear.fiscal_year == fy,
            )
            cy = db.scalar(cy_stmt)
            if not cy:
                cy = CompanyYear(company_id=company.id, fiscal_year=fy)
                db.add(cy)

            cy.period_end = dt
            cy.period_months = 12
            cy.sales = sales
            cy.depreciation = depreciation
            cy.interest = interest
            cy.profit_before_tax = pbt
            cy.tax = tax
            cy.net_profit = net_profit
            cy.selling_and_admin = sga or 0.0

            cy.reserves = reserves
            cy.retained_earnings = reserves
            cy.borrowings = borrowings
            cy.total_assets = total_assets
            cy.net_block = net_block
            cy.receivables = receivables
            cy.inventory = inventory
            cy.cash_and_bank = cash
            cy.cfo = cfo

            cy.current_assets = current_assets
            cy.current_liabilities = current_liab
            cy.working_capital = wc
            cy.total_liabilities = total_liab
            cy.ebit = ebit
            cy.market_value_equity_cr = market_cap_cr

            # Provenance
            cy.source = "yfinance"
            cy.retrieval_date = date.today()
            cy.consolidated_or_standalone = "consolidated"
            cy.data_quality = "high_quality" if (total_assets and sales and ebit) else "partial"
            cy.flags = "ingested from yfinance"

            db.flush()

            # Build statement dict for engine scoring (preserve nulls, no COGS estimation)
            long_term_debt = _get(balance_sheet, "Long Term Debt")
            cost_of_rev = _get(income_stmt, "Cost Of Revenue")
            cy.cogs = cost_of_rev
            cy.long_term_debt = long_term_debt

            current_stmt_dict = {
                "sales": cy.sales,
                "working_capital": cy.working_capital,
                "retained_earnings": cy.retained_earnings,
                "ebit": cy.ebit,
                "market_value_equity_cr": cy.market_value_equity_cr,
                "total_liabilities": cy.total_liabilities,
                "total_assets": cy.total_assets,
                "cogs": cy.cogs,
                "receivables": cy.receivables,
                "current_assets": cy.current_assets,
                "current_liabilities": cy.current_liabilities,
                "long_term_debt": cy.long_term_debt,
                "net_block": cy.net_block,
                "depreciation": cy.depreciation,
                "selling_and_admin": cy.selling_and_admin,
                "net_profit": cy.net_profit,
                "cfo": cy.cfo,
                "flags": cy.flags,
                "data_quality": cy.data_quality,
            }

            # Score Altman Z
            alt_res = calculate_altman(current_stmt_dict, sector=company.sector)
            _upsert_score_result(db, cy.id, "altman_z", alt_res)

            # Score Beneish M
            ben_res = calculate_beneish(
                current_statement=current_stmt_dict,
                prior_statement=prior_stmt_dict,
                sector=company.sector,
            )
            _upsert_score_result(db, cy.id, "beneish_m", ben_res)

            prior_stmt_dict = current_stmt_dict
            result["years_processed"] += 1

        db.commit()
        result["success"] = True
        logger.info(f"Successfully finished yfinance batch for {ticker_symbol} ({result['years_processed']} years)")

    except Exception as exc:
        db.rollback()
        result["error"] = str(exc)
        logger.error(f"Error during yfinance ingest for {ticker_symbol}: {exc}", exc_info=True)
    finally:
        if own_session:
            db.close()

    return result
