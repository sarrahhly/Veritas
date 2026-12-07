"""
veritas_api.enrichment
======================
Enriches ScoreResult records with:
1. Same-year sector percentiles per model (Altman flipped so higher always means riskier).
2. Per-ratio table (prior, current, direction, effect).
3. Plain-language "why" explanation with top drivers in beginner and technical modes.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from veritas_engine import (
    calculate_sector_percentile,
    explain_altman,
    explain_beneish,
    generate_ratio_table_altman,
    generate_ratio_table_beneish,
)
from .models import Company, CompanyYear, ScoreResult


def _parse_json(val: Any) -> Any:
    if not val:
        return None
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return None
    return val


def get_sector_cohort_scores(
    db: Session,
    model_name: str,
    fiscal_year: int,
    sector: str,
) -> List[float]:
    """Fetch all valid scores for a model, fiscal year, and sector."""
    stmt = (
        select(ScoreResult.score)
        .join(CompanyYear, ScoreResult.company_year_id == CompanyYear.id)
        .join(Company, CompanyYear.company_id == Company.id)
        .where(
            ScoreResult.model_name == model_name,
            CompanyYear.fiscal_year == fiscal_year,
            Company.sector == sector,
            ScoreResult.score.is_not(None),
        )
    )
    return [float(s) for s in db.scalars(stmt).all() if s is not None]


def enrich_score(
    sr: ScoreResult,
    company_year: CompanyYear,
    sector: str,
    db: Session,
    prior_components: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Enrich a single ScoreResult with percentile, ratio_table, and explanation."""
    components = _parse_json(sr.components_json)
    missing_fields = _parse_json(sr.missing_fields_json) or []
    warnings = _parse_json(sr.warnings_json) or []

    # 1. Same-year sector percentile (Altman flipped so higher always means riskier)
    sector_percentile: Optional[float] = None
    cohort_size: Optional[int] = None
    if sr.score is not None:
        cohort = get_sector_cohort_scores(
            db=db,
            model_name=sr.model_name,
            fiscal_year=company_year.fiscal_year,
            sector=sector,
        )
        cohort_size = len(cohort)
        sector_percentile = calculate_sector_percentile(
            model_name=sr.model_name,
            target_score=sr.score,
            cohort_scores=cohort,
        )

    # 2. Per-ratio table & 3. Explanation
    ratio_table: List[Dict[str, Any]] = []
    explanation: Dict[str, Any] = {
        "top_drivers": [],
        "beginner": "",
        "technical": "",
    }

    if sr.model_name in ("altman_z", "altman"):
        ratio_table = generate_ratio_table_altman(
            current_components=components,
            prior_components=prior_components,
        )
        explanation = explain_altman(
            score=sr.score,
            zone=sr.zone,
            components=components,
            prior_components=prior_components,
        )
    elif sr.model_name in ("beneish_m", "beneish"):
        ratio_table = generate_ratio_table_beneish(
            current_components=components,
            prior_components=prior_components,
        )
        explanation = explain_beneish(
            score=sr.score,
            zone=sr.zone,
            components=components,
            prior_components=prior_components,
        )

    dq = sr.data_quality
    if sr.score is None and dq == "high_quality":
        dq = "not_computable"

    model_short = "altman" if sr.model_name in ("altman_z", "altman") else ("beneish" if sr.model_name in ("beneish_m", "beneish") else sr.model_name)
    return {
        "id": sr.id,
        "company_id": getattr(company_year, "company_id", None),
        "company_year_id": sr.company_year_id,
        "fiscal_year": getattr(company_year, "fiscal_year", None),
        "model": model_short,
        "model_name": sr.model_name,
        "model_version": sr.model_version,
        "score": sr.score,
        "zone": sr.zone,
        "label": sr.label,
        "status": sr.status,
        "data_quality": dq,
        "components": components,
        "missing_fields": missing_fields,
        "warnings": warnings,
        "sector_percentile": sector_percentile,
        "sector_cohort_size": cohort_size,
        "cohort_size": cohort_size,
        "flags": getattr(company_year, "flags", None),
        "ratio_table": ratio_table,
        "explanation": explanation,
        "computed_at": sr.computed_at,
    }


def enrich_company_years(
    company: Company,
    db: Session,
) -> List[Dict[str, Any]]:
    """Enrich all years and scores for a company with chronological prior linkage."""
    years_sorted = sorted(company.years, key=lambda y: y.fiscal_year)
    result_years = []

    # Keep track of prior components per model
    last_components: Dict[str, Optional[Dict[str, float]]] = {
        "altman_z": None,
        "beneish_m": None,
    }

    for cy in years_sorted:
        cy_dict = {k: getattr(cy, k) for k in cy.__dict__ if not k.startswith("_")}
        scores_dict_list = []

        # Sort scores predictably
        scores_sorted = sorted(cy.scores, key=lambda s: s.model_name)
        for sr in scores_sorted:
            prior_comp = last_components.get(sr.model_name)
            enriched_sr = enrich_score(
                sr=sr,
                company_year=cy,
                sector=company.sector,
                db=db,
                prior_components=prior_comp,
            )
            scores_dict_list.append(enriched_sr)

            # Update prior components tracker for next year
            if enriched_sr.get("components"):
                last_components[sr.model_name] = enriched_sr["components"]

        cy_dict["scores"] = scores_dict_list
        result_years.append(cy_dict)

    return result_years
