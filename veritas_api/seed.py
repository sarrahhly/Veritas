"""
veritas_api.seed
================
Seeds the database from existing canonical data:
- `data/canonical.csv` (28 company-years)
- `events.json` (CaseStudy records)
- Executes scoring via `veritas_engine` for all company-years

Safe to run repeatedly (idempotent).
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import SessionLocal, create_all_tables
from .ingest.screener_csv import ingest_screener_dataframe
from .models import CaseStudy, Company


ROOT_DIR = Path(__file__).resolve().parent.parent
CANONICAL_CSV = ROOT_DIR / "data" / "canonical.csv"
EVENTS_JSON = ROOT_DIR / "events.json"


def seed_database(db: Optional[Session] = None) -> dict:
    """Populate database from canonical.csv and events.json."""
    own_session = False
    if db is None:
        create_all_tables()
        db = SessionLocal()
        own_session = True

    try:
        results = {
            "canonical_rows": 0,
            "companies": 0,
            "case_studies": 0,
        }

        # 1. Ingest canonical.csv
        if CANONICAL_CSV.exists():
            df = pd.read_csv(CANONICAL_CSV)
            results["canonical_rows"] = len(df)
            summary = ingest_screener_dataframe(
                df=df,
                db=db,
                source="screener_csv",
                retrieval_date=date(2026, 4, 1),
            )
            results["companies"] = summary["companies_processed"]
            results["years"] = summary["years_processed"]
            results["scores"] = summary["scores_computed"]

        # 2. Ingest events.json -> CaseStudy
        if EVENTS_JSON.exists():
            with open(EVENTS_JSON, "r", encoding="utf-8") as f:
                events_data = json.load(f)

            for comp_name, ev_info in events_data.items():
                comp = db.scalar(select(Company).where(Company.name == comp_name))
                if not comp:
                    continue

                cs = db.scalar(select(CaseStudy).where(CaseStudy.company_id == comp.id))
                if not cs:
                    cs = CaseStudy(company_id=comp.id, role=ev_info.get("role", "case"))
                    db.add(cs)

                cs.role = ev_info.get("role", "case")
                cs.event_description = ev_info.get("event")
                ev_date_str = ev_info.get("event_date")
                if ev_date_str:
                    cs.event_date = date.fromisoformat(ev_date_str)
                else:
                    cs.event_date = None
                cs.verified = bool(ev_info.get("verified", False))
                results["case_studies"] += 1

            db.commit()

        # 3. Seed DHFL as Bank/NBFC entity (FR-7, FR-8: incompatible_type)
        # Skip adding DHFL only when VERITAS_SKIP_DHFL_SEED=1 (set by API test suite).
        if os.getenv("VERITAS_SKIP_DHFL_SEED", "0") != "1":
            dhfl = db.scalar(select(Company).where(Company.name == "Dewan Housing Finance Corporation"))
            if not dhfl:
                dhfl = Company(
                    name="Dewan Housing Finance Corporation",
                    sector="nbfc",
                    bse_code="511072",
                    nse_symbol="DHFL",
                    consolidated_or_standalone="standalone",
                )
                db.add(dhfl)
                db.flush()

                # Add FY2019 data pending row (no fabricated numbers, pure nulls)
                from .models import CompanyYear, ScoreResult
                cy_dhfl = CompanyYear(
                    company_id=dhfl.id,
                    fiscal_year=2019,
                    period_end=date(2019, 3, 31),
                    period_months=12,
                    source="manual",
                    flags="data pending; nbfc entity type",
                    data_quality="incompatible_type",
                )
                db.add(cy_dhfl)
                db.flush()

                # Altman score: incompatible_type
                sr_alt = ScoreResult(
                    company_year_id=cy_dhfl.id,
                    model_name="altman_z",
                    model_version="veritas-0.1.0",
                    score=None,
                    zone=None,
                    label="not applicable",
                    status="incompatible_type",
                    data_quality="incompatible_type",
                    warnings_json=json.dumps(["Altman Z-Score model is structurally inapplicable to banks and NBFCs."]),
                )
                # Beneish score: not_computable (data pending)
                sr_ben = ScoreResult(
                    company_year_id=cy_dhfl.id,
                    model_name="beneish_m",
                    model_version="veritas-0.1.0",
                    score=None,
                    zone=None,
                    label="not computable",
                    status="not_computable",
                    data_quality="not_computable",
                    warnings_json=json.dumps(["Data pending — statement inputs not available"]),
                )
                db.add(sr_alt)
                db.add(sr_ben)
                db.commit()
                results["companies"] += 1

        return results

    finally:
        if own_session:
            db.close()


if __name__ == "__main__":
    res = seed_database()
    print("Seed complete:", res)
