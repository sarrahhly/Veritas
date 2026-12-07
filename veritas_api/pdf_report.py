"""
veritas_api.pdf_report
======================
Generates publication-quality per-company PDF reports with full provenance
using ReportLab.

Enforces project non-negotiables:
- Prominent disclaimer on every report: "Signals, never verdicts".
- Clear data quality labels and applicability notices.
- Explicit academic citations and versioned formula constants.
- Provenance details (source, retrieval date, model version, statement type).
- The two scores are NEVER merged.
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from veritas_engine.constants import (
    ALTMAN_COEFFICIENTS,
    ALTMAN_THRESHOLDS,
    BENEISH_COEFFICIENTS,
    BENEISH_THRESHOLDS,
    MODEL_VERSION,
)
from .enrichment import enrich_company_years
from .models import CaseStudy, Company, CompanyYear, ScoreResult


# Color palette for publication PDF
INK = colors.HexColor("#0D1714")
SHEET = colors.HexColor("#13211D")
BONE = colors.HexColor("#E8E2D0")
AMBER = colors.HexColor("#B45309")       # Muted amber/gold
SAGE = colors.HexColor("#15803D")        # Muted green
VIOLET = colors.HexColor("#6D28D9")      # Muted violet
TEXT_DARK = colors.HexColor("#1F2937")
TEXT_MUTED = colors.HexColor("#4B5563")
BG_CARD = colors.HexColor("#F8FAFC")
BORDER_LIGHT = colors.HexColor("#E2E8F0")


def _get_styles():
    styles = getSampleStyleSheet()
    
    styles.add(ParagraphStyle(
        name="VeritasTitle",
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=INK,
    ))
    styles.add(ParagraphStyle(
        name="VeritasSubtitle",
        fontName="Helvetica",
        fontSize=10,
        leading=13,
        textColor=AMBER,
    ))
    styles.add(ParagraphStyle(
        name="VeritasDisclaimer",
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=AMBER,
        alignment=1,  # Center
    ))
    styles.add(ParagraphStyle(
        name="SectionHeader",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=INK,
        spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="BodySmall",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=TEXT_DARK,
    ))
    styles.add(ParagraphStyle(
        name="BodySmallBold",
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11.5,
        textColor=TEXT_DARK,
    ))
    styles.add(ParagraphStyle(
        name="MutedText",
        fontName="Helvetica",
        fontSize=7.5,
        leading=10,
        textColor=TEXT_MUTED,
    ))
    styles.add(ParagraphStyle(
        name="TableCell",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=TEXT_DARK,
    ))
    styles.add(ParagraphStyle(
        name="TableCellBold",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=TEXT_DARK,
    ))
    styles.add(ParagraphStyle(
        name="TableCellRight",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=TEXT_DARK,
        alignment=2,
    ))
    styles.add(ParagraphStyle(
        name="TableCellCenter",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=TEXT_DARK,
        alignment=1,
    ))
    return styles


def generate_company_pdf_report(company_id: int, db: Session) -> bytes:
    """Generate a comprehensive ReportLab PDF report for a single company."""
    company = db.scalar(
        select(Company)
        .options(
            joinedload(Company.years).joinedload(CompanyYear.scores),
            joinedload(Company.case_studies)
        )
        .where(Company.id == company_id)
    )
    if not company:
        raise ValueError(f"Company ID {company_id} not found.")

    case_study = company.case_studies[0] if company.case_studies else None

    # Enrich years with percentiles, ratio tables, and explanations
    enriched_years = enrich_company_years(company, db)

    # Flatten all enriched scores
    enriched_scores = []
    for y in enriched_years:
        for s in y.get("scores", []):
            s_copy = dict(s)
            s_copy["fiscal_year"] = y["fiscal_year"]
            enriched_scores.append(s_copy)

    # Sort reverse chronological for display
    enriched_scores.sort(key=lambda x: x["fiscal_year"], reverse=True)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = _get_styles()
    story = []

    # 1. Header Banner
    story.append(Paragraph("VERITAS // FINANCIAL SCREENING DOSSIER", styles["VeritasTitle"]))
    story.append(Paragraph("Independent Quantitative Screening — Signals, Never Verdicts", styles["VeritasSubtitle"]))
    story.append(Spacer(1, 6))

    # Disclaimer Box
    disclaimer_text = (
        "<b>LEGAL & METHODOLOGICAL NOTICE:</b> Veritas is an objective academic screening tool. "
        "It provides quantitative statistical indicators, NOT fraud detection, bankruptcy predictions, or investment advice. "
        "The Altman Z-Score and Beneish M-Score models are evaluated independently and are NEVER combined into a composite verdict."
    )
    disclaimer_table = Table(
        [[Paragraph(disclaimer_text, styles["VeritasDisclaimer"])]],
        colWidths=[540],
    )
    disclaimer_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#F59E0B")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(disclaimer_table)
    story.append(Spacer(1, 10))

    # 2. Provenance & Metadata Box
    provenance_data = [
        [
            Paragraph("<b>Company:</b> " + company.name, styles["TableCell"]),
            Paragraph("<b>Sector:</b> " + (company.sector or "manufacturing").capitalize(), styles["TableCell"]),
            Paragraph("<b>Reporting:</b> " + (company.consolidated_or_standalone or "standalone").capitalize(), styles["TableCell"]),
        ],
        [
            Paragraph("<b>Source:</b> Screener.in CSV Export", styles["TableCell"]),
            Paragraph("<b>Ingestion Date:</b> 2026-04-01", styles["TableCell"]),
            Paragraph("<b>Engine Version:</b> " + MODEL_VERSION, styles["TableCell"]),
        ],
        [
            Paragraph("<b>Data Quality:</b> Non-imputation enforced (null preserved)", styles["TableCell"]),
            Paragraph("<b>Altman Block:</b> Banks/NBFCs excluded", styles["TableCell"]),
            Paragraph("<b>Beneish Rule:</b> Requires prior comparative year", styles["TableCell"]),
        ]
    ]
    prov_table = Table(provenance_data, colWidths=[180, 180, 180])
    prov_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), BG_CARD),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(prov_table)
    story.append(Spacer(1, 10))

    # 3. Model Specifications & Versioned Parameters
    story.append(Paragraph("1. Model Formulae & Versioned Constants", styles["SectionHeader"]))
    formula_data = [
        [
            Paragraph("<b>Model</b>", styles["TableCellBold"]),
            Paragraph("<b>Canonical Formula & Versioned Coefficients</b>", styles["TableCellBold"]),
            Paragraph("<b>Thresholds & Classification Zones</b>", styles["TableCellBold"]),
        ],
        [
            Paragraph("<b>Altman Z</b><br/>(1968)", styles["TableCell"]),
            Paragraph("Z = 1.2·X<sub>1</sub> + 1.4·X<sub>2</sub> + 3.3·X<sub>3</sub> + 0.6·X<sub>4</sub> + 1.0·X<sub>5</sub><br/><font color='#4B5563' size=7>X<sub>1</sub>: WC/TA, X<sub>2</sub>: RE/TA, X<sub>3</sub>: EBIT/TA, X<sub>4</sub>: MktEq/TL, X<sub>5</sub>: Sales/TA</font>", styles["TableCell"]),
            Paragraph("• Distress: Z &lt; 1.81<br/>• Gray Zone: 1.81 ≤ Z ≤ 2.99<br/>• Safe Zone: Z &gt; 2.99", styles["TableCell"]),
        ],
        [
            Paragraph("<b>Beneish M</b><br/>(1999)", styles["TableCell"]),
            Paragraph("M = -4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI<br/>&nbsp;&nbsp;&nbsp;&nbsp;+ 0.115·DEPI - 0.172·SGAI - 0.327·LVGI + 4.679·TATA<br/><font color='#4B5563' size=7>Weights: GMI=0.528, TATA=4.679 (Cash-Flow Variant: (Net Profit - CFO)/TA), LVGI=-0.327</font>", styles["TableCell"]),
            Paragraph("• Elevated Probability: M &gt; -1.78<br/>• Gray Zone: -2.22 ≤ M ≤ -1.78<br/>• Lower Probability: M &lt; -2.22", styles["TableCell"]),
        ],
    ]
    formula_table = Table(formula_data, colWidths=[70, 310, 160])
    formula_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(formula_table)
    story.append(Spacer(1, 10))

    # 4. Latest Comparable Assessment Summary (exclude post-acquisition / structural break years by default)
    def _is_comparable(s_item: Dict[str, Any]) -> bool:
        fl = (s_item.get("flags") or "").lower()
        return not any(tok in fl for tok in ("post-acquisition", "structural break", "structural-break"))

    def _pick_comparable(model_names: tuple[str, ...]) -> Optional[Dict[str, Any]]:
        cands = [s for s in enriched_scores if s["model_name"] in model_names]
        comp_only = [s for s in cands if _is_comparable(s)]
        return comp_only[0] if comp_only else (cands[0] if cands else None)

    latest_altman = _pick_comparable(("altman", "altman_z"))
    latest_beneish = _pick_comparable(("beneish", "beneish_m"))

    story.append(Paragraph("2. Latest Comparable Financial Year Evaluation (Never Merged)", styles["SectionHeader"]))
    
    def format_score_row(model_title, s):
        if not s:
            return [Paragraph(model_title, styles["TableCellBold"]), Paragraph("No score available", styles["TableCell"]), "-", "-", "-"]
        
        score_val = f"{s['score']:.2f}" if s.get("score") is not None else "N/A"
        zone_val = (s.get("zone") or "N/A").capitalize()
        dq_val = (s.get("data_quality") or "N/A").replace("_", " ").capitalize()
        pct_val = f"{s['sector_percentile']:.0f}th pct" if s.get("sector_percentile") is not None else "N/A"
        
        # Color coding zone
        zone_color = "#15803D" if s.get("zone") in ["safe", "lower"] else ("#B45309" if s.get("zone") in ["distress", "elevated"] else "#6D28D9")
        zone_p = Paragraph(f"<font color='{zone_color}'><b>{zone_val}</b></font>", styles["TableCellCenter"])
        
        return [
            Paragraph(f"<b>{model_title}</b><br/><font size=7 color='#4B5563'>FY {s.get('fiscal_year')}</font>", styles["TableCell"]),
            Paragraph(f"<b>{score_val}</b>", styles["TableCellCenter"]),
            zone_p,
            Paragraph(pct_val, styles["TableCellCenter"]),
            Paragraph(dq_val, styles["TableCellCenter"]),
        ]

    latest_data = [
        [
            Paragraph("<b>Model</b>", styles["TableCellBold"]),
            Paragraph("<b>Score</b>", styles["TableCellCenter"]),
            Paragraph("<b>Classification Zone</b>", styles["TableCellCenter"]),
            Paragraph("<b>Sector Risk Rank</b>", styles["TableCellCenter"]),
            Paragraph("<b>Data Quality</b>", styles["TableCellCenter"]),
        ],
        format_score_row("Altman Z-Score", latest_altman),
        format_score_row("Beneish M-Score", latest_beneish),
    ]
    latest_table = Table(latest_data, colWidths=[120, 80, 120, 110, 110])
    latest_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(latest_table)
    story.append(Spacer(1, 10))

    # 5. Multi-Year Historical Scoring Table
    story.append(Paragraph("3. Multi-Year Historical Ledger", styles["SectionHeader"]))
    
    # Collate by fiscal year
    years_dict = {}
    for s in enriched_scores:
        fy = s["fiscal_year"]
        mname = "altman" if "altman" in s["model_name"] else "beneish"
        years_dict.setdefault(fy, {})[mname] = s

    hist_data = [
        [
            Paragraph("<b>FY</b>", styles["TableCellCenter"]),
            Paragraph("<b>Altman Z</b>", styles["TableCellCenter"]),
            Paragraph("<b>Altman Zone</b>", styles["TableCellCenter"]),
            Paragraph("<b>Z Risk Pct</b>", styles["TableCellCenter"]),
            Paragraph("<b>Beneish M</b>", styles["TableCellCenter"]),
            Paragraph("<b>Beneish Zone</b>", styles["TableCellCenter"]),
            Paragraph("<b>M Risk Pct</b>", styles["TableCellCenter"]),
            Paragraph("<b>Data Quality</b>", styles["TableCellCenter"]),
        ]
    ]

    for fy in sorted(years_dict.keys(), reverse=True):
        entry = years_dict[fy]
        az = entry.get("altman", {})
        bm = entry.get("beneish", {})

        z_val = f"{az['score']:.2f}" if az.get("score") is not None else "—"
        z_zone = (az.get("zone") or "—").capitalize()
        z_pct = f"{az['sector_percentile']:.0f}th" if az.get("sector_percentile") is not None else "—"

        m_val = f"{bm['score']:.2f}" if bm.get("score") is not None else "—"
        m_zone = (bm.get("zone") or "—").capitalize()
        m_pct = f"{bm['sector_percentile']:.0f}th" if bm.get("sector_percentile") is not None else "—"

        dq = az.get("data_quality") or bm.get("data_quality") or "high_quality"

        hist_data.append([
            Paragraph(str(fy), styles["TableCellCenter"]),
            Paragraph(z_val, styles["TableCellCenter"]),
            Paragraph(z_zone, styles["TableCellCenter"]),
            Paragraph(z_pct, styles["TableCellCenter"]),
            Paragraph(m_val, styles["TableCellCenter"]),
            Paragraph(m_zone, styles["TableCellCenter"]),
            Paragraph(m_pct, styles["TableCellCenter"]),
            Paragraph(dq.replace("_", " "), styles["TableCellCenter"]),
        ])

    hist_table = Table(hist_data, colWidths=[40, 65, 75, 65, 65, 75, 65, 90])
    hist_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
        ("PADDING", (0, 0), (-1, -1), 3.5),
    ]))
    story.append(hist_table)
    story.append(Spacer(1, 10))

    # 6. Factor Decomposition & Top Drivers (Altman Z and Beneish M on comparable year)
    def _arrow_for_dir(direction: Optional[str]) -> str:
        d = (direction or "").lower()
        if d in ("up", "increased"):
            return "↑"
        if d in ("down", "decreased"):
            return "↓"
        return "→"

    def _render_factor_section(title_prefix: str, score_obj: Optional[Dict[str, Any]]):
        if not score_obj:
            return
        if score_obj.get("ratio_table"):
            story.append(Paragraph(f"{title_prefix} — FY {score_obj.get('fiscal_year')}", styles["SectionHeader"]))
            ratio_rows = [
                [
                    Paragraph("<b>Ratio Code</b>", styles["TableCellBold"]),
                    Paragraph("<b>Component Name</b>", styles["TableCellBold"]),
                    Paragraph("<b>Prior</b>", styles["TableCellCenter"]),
                    Paragraph("<b>Current</b>", styles["TableCellCenter"]),
                    Paragraph("<b>Direction</b>", styles["TableCellCenter"]),
                    Paragraph("<b>Effect</b>", styles["TableCellCenter"]),
                ]
            ]
            for r in score_obj["ratio_table"]:
                prior_s = f"{r['prior']:.3f}" if r.get("prior") is not None else "—"
                curr_s = f"{r['current']:.3f}" if r.get("current") is not None else "—"
                dir_s = _arrow_for_dir(r.get("direction"))
                ratio_rows.append([
                    Paragraph(r.get("ratio_name", ""), styles["TableCell"]),
                    Paragraph(r.get("display_name", ""), styles["TableCell"]),
                    Paragraph(prior_s, styles["TableCellCenter"]),
                    Paragraph(curr_s, styles["TableCellCenter"]),
                    Paragraph(dir_s, styles["TableCellCenter"]),
                    Paragraph(r.get("effect", ""), styles["TableCellCenter"]),
                ])
            r_table = Table(ratio_rows, colWidths=[65, 210, 62, 62, 58, 83])
            r_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
                ("PADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(r_table)
            story.append(Spacer(1, 6))

        if score_obj.get("explanation"):
            exp = score_obj["explanation"]
            story.append(Paragraph("<b>Primary Drivers:</b> " + ", ".join(exp.get("top_drivers", [])), styles["BodySmallBold"]))
            story.append(Spacer(1, 2))
            story.append(Paragraph(exp.get("beginner", ""), styles["BodySmall"]))
            story.append(Spacer(1, 4))
            story.append(Paragraph("<b>Technical Note:</b> " + exp.get("technical", ""), styles["MutedText"]))
            story.append(Spacer(1, 8))

    _render_factor_section("4a. Factor Breakdown & Driver Analysis (Altman Z)", latest_altman)
    _render_factor_section("4b. Factor Breakdown & Driver Analysis (Beneish M)", latest_beneish)

    # 7. Case Study Context (if applicable) — description and date only
    if case_study:
        story.append(Paragraph("5. Academic Case Study Context", styles["SectionHeader"]))
        cs_box = [
            [
                Paragraph("<b>Case Role:</b> " + case_study.role.upper(), styles["TableCellBold"]),
                Paragraph("<b>Event Date:</b> " + (case_study.event_date.isoformat() if case_study.event_date else "N/A (Control)"), styles["TableCell"]),
            ],
            [
                Paragraph("<b>Documented Event:</b> " + (case_study.event_description or "N/A"), styles["TableCell"]),
                Paragraph("", styles["TableCell"]),
            ]
        ]
        cs_table = Table(cs_box, colWidths=[240, 300])
        cs_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), BG_CARD),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_LIGHT),
            ("SPAN", (0, 1), (1, 1)),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(cs_table)
        story.append(Spacer(1, 10))

    # Footer note
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER_LIGHT, spaceAfter=6, spaceBefore=4))
    gen_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    footer_text = f"Report generated: {gen_time} | Veritas B.Tech CSE Major Project | Signals, Never Verdicts"
    story.append(Paragraph(footer_text, styles["MutedText"]))

    doc.build(story)
    return buf.getvalue()
