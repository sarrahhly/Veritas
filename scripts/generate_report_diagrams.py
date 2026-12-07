"""
Generate publication-grade 300-DPI diagrams for Chapter 3 of the Veritas B.Tech report
directly from the real database schema, pipeline gates, and system modules.
"""
import os
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = Path(os.environ.get("VERITAS_DIAGRAMS_DIR", ROOT / "reports" / "diagrams"))
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Serif"


def draw_box(ax, x, y, w, h, title, lines=None, fc="#F8FAFC", ec="#1E293B", title_fc="#1E293B", title_tc="#FFFFFF", lw=1.3, fontsize=8.5):
    box = patches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2
    )
    ax.add_patch(box)
    if title and lines:
        hdr_h = min(0.42, h * 0.28)
        hdr = patches.FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h,
            boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor=title_fc, edgecolor=ec, linewidth=lw, zorder=3
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center",
                fontsize=fontsize + 0.5, fontweight="bold", color=title_tc, zorder=4)
        body_y = y + (h - hdr_h) / 2
        ax.text(x + w / 2, body_y, "\n".join(lines), ha="center", va="center",
                fontsize=fontsize - 0.3, color="#0F172A", linespacing=1.35, zorder=4)
    elif title:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=fontsize, fontweight="bold", color="#0F172A", linespacing=1.3, zorder=4)


def arrow(ax, x1, y1, x2, y2, label="", rad=0.0, ls="-", color="#334155"):
    ax.annotate(
        "", xy=(x2, y2), xytext=(x1, y1),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", lw=1.3, color=color,
                        linestyle=ls, connectionstyle=f"arc3,rad={rad}"),
        zorder=5
    )
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 0.12, label, ha="center", va="bottom", fontsize=7.5,
                color="#1E293B", bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.88), zorder=6)


def make_architecture_pipeline():
    fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    ax.text(7, 8.15, "Veritas System Architecture and Two-Gate Screening Pipeline",
            ha="center", va="center", fontsize=12, fontweight="bold", color="#0F172A")

    # Layer 1: Sources & Ingest
    draw_box(ax, 0.4, 5.9, 3.0, 1.7, "1. Data Acquisition",
             ["Screener.in XLSX/CSV", "(loader/load_screener.py)", "Yahoo Finance API", "(yfinance_batch.py)"],
             fc="#F1F5F9", title_fc="#334155")

    # Layer 2: Canonical + Gate 1 & Gate 2
    draw_box(ax, 4.1, 5.9, 3.0, 1.7, "Gate 1: Sector Check",
             ["INCOMPATIBLE_ALTMAN_SECTORS", "{bank, banking, nbfc,", "financial_services, insurance}", "-> status: incompatible_type"],
             fc="#FEF2F2", ec="#991B1B", title_fc="#991B1B")

    draw_box(ax, 7.8, 5.9, 3.0, 1.7, "Gate 2: Strict Null Rule",
             ["Missing required fields or", "missing t-1 prior statement", "Zero/negative denominator", "-> status: not_computable"],
             fc="#FFFBEB", ec="#92400E", title_fc="#92400E")

    draw_box(ax, 11.4, 5.9, 2.2, 1.7, "Canonical Record",
             ["CompanyYear", "39 numeric cols", "statement_fields_", "complete & flags"],
             fc="#ECFDF5", ec="#065F46", title_fc="#065F46")

    arrow(ax, 3.42, 6.75, 4.08, 6.75, "CSV/YF")
    arrow(ax, 7.12, 6.75, 7.78, 6.75, "Pass")
    arrow(ax, 10.82, 6.75, 11.38, 6.75, "Pass")

    # Layer 3: Pure Engine
    draw_box(ax, 0.4, 2.9, 4.2, 2.0, "veritas_engine (Pure Math)",
             ["altman.py: 5-var Z-Score (1968)",
              "beneish.py: 8-var M-Score (GMI=0.528)",
              "percentiles.py: Flipped Z & M ranks",
              "explanation.py: Beginner & Technical"],
             fc="#EFF6FF", ec="#1D4ED8", title_fc="#1D4ED8", fontsize=8.0)

    # Layer 4: Persistence
    draw_box(ax, 5.2, 2.9, 3.6, 2.0, "Persistence Layer",
             ["SQLAlchemy 2.1.9 ORM", "SQLite (WAL) / PostgreSQL", "companies, company_years,", "score_results, case_studies"],
             fc="#F8FAFC", ec="#334155", title_fc="#334155", fontsize=8.0)

    # Layer 5: FastAPI
    draw_box(ax, 9.4, 2.9, 4.2, 2.0, "FastAPI REST & PDF Layer",
             ["/api/health, /api/companies", "/api/companies/{id}/years/{fy}",
              "/api/scores/{id}, /api/case-studies", "ReportLab PDF Dossier Exporter"],
             fc="#F1F5F9", ec="#334155", title_fc="#334155", fontsize=8.0)

    # Clean orthogonal drop from Canonical Record to veritas_engine through gap at y=5.4
    ax.plot([12.5, 12.5, 2.5, 2.5], [5.88, 5.42, 5.42, 4.96], color="#334155", lw=1.3, zorder=5)
    ax.annotate("", xy=(2.5, 4.92), xytext=(2.5, 5.05),
                arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", lw=1.3, color="#334155"), zorder=5)
    ax.text(7.5, 5.50, "Normalized Company-Year Statement Dict", ha="center", va="bottom", fontsize=7.5,
            color="#1E293B", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"), zorder=6)

    arrow(ax, 4.62, 3.9, 5.18, 3.9, "Store")
    arrow(ax, 8.82, 3.9, 9.38, 3.9, "Query")

    # Layer 6: Presentation
    draw_box(ax, 1.2, 0.4, 11.6, 1.85, "Presentation Layer: React 19 + Vite + Tailwind + Three.js (R3F)",
             ["8 Audited Screens: Landing | Search | Profile (Unmerged Altman/Beneish Chips) | Ratio Breakdown",
              "3D Risk Trajectory & Sector Cohort (WebGL SpriteLabels + SceneCleanup) paired with 2D Tabular Twins",
              "Backtest Case Studies (N=6 Contingency Counts) | Data & Methodological Limitations | Paper Ink Palette"],
             fc="#FAF7F0", ec="#5C5750", title_fc="#1C1B19", fontsize=8.2)

    arrow(ax, 11.5, 2.88, 7.0, 2.28, "REST JSON + PDF Stream")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_1_architecture_pipeline.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_use_case_diagram():
    fig, ax = plt.subplots(figsize=(10.5, 6.4), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    ax.text(7, 8.15, "Veritas Use Case Diagram",
            ha="center", va="center", fontsize=12, fontweight="bold", color="#0F172A")

    # System boundary
    boundary = patches.Rectangle((3.2, 0.5), 7.6, 7.2, linewidth=1.6, edgecolor="#1E293B", facecolor="#F8FAFC", zorder=1)
    ax.add_patch(boundary)
    ax.text(7.0, 7.45, "Veritas Financial Screening System", ha="center", va="center",
            fontsize=10, fontweight="bold", color="#1E293B")

    use_cases = [
        (7.0, 6.65, "UC1: Search Companies & Inspect Data Quality"),
        (7.0, 5.80, "UC2: View Unmerged Altman Z & Beneish M Profile"),
        (7.0, 4.95, "UC3: Inspect Ratio Drivers (Beginner / Technical)"),
        (7.0, 4.10, "UC4: Explore 3D Time-Travel & Sector Peer Views"),
        (7.0, 3.25, "UC5: Inspect Equivalent 2D Ledger Tables"),
        (7.0, 2.40, "UC6: Review Backtest Cases (N=6) & Limitations"),
        (7.0, 1.55, "UC7: Export Per-Company Audit PDF Dossier"),
        (7.0, 0.85, "UC8: Ingest Screener CSV / Trigger yfinance Batch"),
    ]
    for cx, cy, label in use_cases:
        ell = patches.Ellipse((cx, cy), 5.9, 0.62, facecolor="#FFFFFF", edgecolor="#334155", linewidth=1.1, zorder=2)
        ax.add_patch(ell)
        ax.text(cx, cy, label, ha="center", va="center", fontsize=8.3, color="#0F172A", zorder=3)

    def actor(x, y, name):
        circ = patches.Circle((x, y + 0.55), 0.22, facecolor="#E2E8F0", edgecolor="#1E293B", lw=1.3, zorder=3)
        ax.add_patch(circ)
        ax.plot([x, x], [y + 0.33, y - 0.15], color="#1E293B", lw=1.3, zorder=3)
        ax.plot([x - 0.3, x + 0.3], [y + 0.15, y + 0.15], color="#1E293B", lw=1.3, zorder=3)
        ax.plot([x, x - 0.24], [y - 0.15, y - 0.55], color="#1E293B", lw=1.3, zorder=3)
        ax.plot([x, x + 0.24], [y - 0.15, y - 0.55], color="#1E293B", lw=1.3, zorder=3)
        ax.text(x, y - 0.85, name, ha="center", va="top", fontsize=8.5, fontweight="bold", color="#0F172A")

    actor(1.4, 5.6, "Retail Investor\n(Primary)")
    actor(1.4, 2.4, "Finance /\nCommerce Student")
    actor(12.6, 5.2, "Academic Reviewer\n/ Evaluator")
    actor(12.6, 1.6, "External Data\n(Screener / yfinance)")

    # Connections
    for cy in [6.65, 5.80, 4.95, 3.25]:
        ax.plot([1.75, 4.05], [5.6, cy], color="#475569", lw=0.95)
    for cy in [5.80, 4.95, 4.10, 3.25]:
        ax.plot([1.75, 4.05], [2.4, cy], color="#475569", lw=0.95)
    for cy in [5.80, 3.25, 2.40, 1.55]:
        ax.plot([12.2, 9.95], [5.2, cy], color="#475569", lw=0.95)
    ax.plot([12.2, 9.95], [1.6, 0.85], color="#475569", lw=0.95)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_2_use_case.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_dfd_diagram():
    fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.5)
    ax.axis("off")

    ax.text(7, 8.15, "Veritas Level-1 Data Flow Diagram (DFD)",
            ha="center", va="center", fontsize=12, fontweight="bold", color="#0F172A")

    # External entities (rectangles)
    draw_box(ax, 0.4, 5.8, 2.5, 1.3, "External Sources\nScreener.in XLSX/CSV\nYahoo Finance", fc="#E2E8F0", ec="#1E293B", lw=1.4, fontsize=8)
    draw_box(ax, 11.1, 5.8, 2.5, 1.3, "User / Reviewer\nWeb Browser &\nPDF Consumer", fc="#E2E8F0", ec="#1E293B", lw=1.4, fontsize=8)

    # Processes (rounded circles/ovals)
    procs = [
        (4.8, 6.45, "1.0\nIngest &\nNormalize"),
        (8.8, 6.45, "2.0\nApplicability &\nNull Gates"),
        (6.8, 3.7, "3.0\nScore, Rank &\nExplain"),
        (11.6, 3.2, "4.0\nAPI Serve &\nPDF Export"),
    ]
    for px, py, txt in procs:
        c = patches.FancyBboxPatch((px - 1.15, py - 0.72), 2.3, 1.44,
                                   boxstyle="round,pad=0.05,rounding_size=0.55",
                                   facecolor="#EFF6FF", edgecolor="#1D4ED8", linewidth=1.4, zorder=2)
        ax.add_patch(c)
        ax.text(px, py, txt, ha="center", va="center", fontsize=8.3, fontweight="bold", color="#0F172A", zorder=3)

    # Data stores (open-right rectangles)
    def datastore(x, y, w, h, code, name):
        ax.plot([x, x + w], [y + h, y + h], color="#0F172A", lw=1.4)
        ax.plot([x, x + w], [y, y], color="#0F172A", lw=1.4)
        ax.plot([x, x], [y, y + h], color="#0F172A", lw=1.4)
        ax.plot([x + 0.65, x + 0.65], [y, y + h], color="#0F172A", lw=1.2)
        ax.text(x + 0.32, y + h / 2, code, ha="center", va="center", fontsize=8, fontweight="bold")
        ax.text(x + 0.78, y + h / 2, name, ha="left", va="center", fontsize=8)

    datastore(0.6, 2.6, 3.8, 0.85, "D1", "data/canonical.csv\n& events.json")
    datastore(4.8, 0.8, 5.2, 0.95, "D2", "veritas.db (SQLite/PostgreSQL)\ncompanies | company_years | score_results | case_studies")

    arrow(ax, 2.92, 6.45, 3.60, 6.45, "Raw Rows")
    arrow(ax, 2.5, 3.48, 4.1, 5.72, "Canonical")
    arrow(ax, 6.00, 6.45, 7.60, 6.45, "Canonical Dict")
    arrow(ax, 8.8, 5.68, 7.4, 4.46, "Eligible Year")
    arrow(ax, 6.8, 2.93, 6.8, 1.78, "Scores + Warnings")
    arrow(ax, 4.2, 5.75, 5.1, 1.78, "CompanyYear", rad=0.32)
    arrow(ax, 8.6, 1.78, 10.6, 2.7, "Query Enrich")
    arrow(ax, 8.0, 3.7, 10.4, 3.3, "Percentiles & Drivers")
    arrow(ax, 12.1, 3.96, 12.3, 5.78, "JSON & PDF")

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_3_dfd.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_erd_diagram():
    fig, ax = plt.subplots(figsize=(10.5, 6.6), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.8)
    ax.axis("off")

    ax.text(7, 8.45, "Veritas Entity-Relationship Diagram (SQLAlchemy Schema)",
            ha="center", va="center", fontsize=12, fontweight="bold", color="#0F172A")

    draw_box(ax, 0.5, 4.7, 3.8, 3.1, "companies",
             ["PK  id : Integer",
              "UQ  name : String(255)",
              "    sector : String(100)",
              "    bse_code : String(20)",
              "    nse_symbol : String(30)",
              "    isin : String(12)",
              "    consolidated_or_standalone",
              "    created_at, updated_at"],
             fc="#F8FAFC", title_fc="#1E293B", fontsize=7.8)

    draw_box(ax, 5.2, 4.0, 4.1, 3.8, "company_years",
             ["PK  id : Integer",
              "FK  company_id -> companies.id",
              "UQ  (company_id, fiscal_year)",
              "    period_end : Date, period_months",
              "    P&L (14 cols): sales .. net_profit",
              "    BS (12 cols): equity .. cash_and_bank",
              "    CF & Market (4): cfo, price, shares",
              "    Derived (9): cogs, wc, ebit, mve_cr",
              "    source, retrieval_date, flags",
              "    statement_fields_complete, data_quality"],
             fc="#F8FAFC", title_fc="#1D4ED8", fontsize=7.6)

    draw_box(ax, 10.0, 4.4, 3.6, 3.4, "score_results",
             ["PK  id : Integer",
              "FK  company_year_id -> company_years.id",
              "UQ  (company_year_id, model_name)",
              "    model_name : 'altman_z'|'beneish_m'",
              "    model_version : 'veritas-0.1.0'",
              "    score : Float (nullable)",
              "    zone, label, status, data_quality",
              "    components_json, missing_fields_json",
              "    warnings_json, computed_at"],
             fc="#F8FAFC", title_fc="#065F46", fontsize=7.6)

    draw_box(ax, 0.5, 0.9, 3.8, 2.5, "case_studies",
             ["PK  id : Integer",
              "FK  company_id -> companies.id",
              "    role : 'case' | 'control'",
              "    event_description : Text",
              "    event_date : Date (nullable)",
              "    verified : Boolean"],
             fc="#F8FAFC", title_fc="#92400E", fontsize=7.8)

    # Relationships with cardinality labels
    arrow(ax, 4.32, 6.25, 5.18, 6.25, "1 : N")
    arrow(ax, 9.32, 6.1, 9.98, 6.1, "1 : N")
    arrow(ax, 2.4, 4.68, 2.4, 3.45, "1 : N")

    # Legend note
    draw_box(ax, 5.0, 0.9, 8.7, 2.3, "Schema Integrity Constraints Enforced by ORM & Database",
             ["1. Cascade Deletes: Deleting a Company cascades to CompanyYear, ScoreResult, CaseStudy.",
              "2. Uniqueness: One CompanyYear per (company_id, fiscal_year); one ScoreResult per model.",
              "3. Non-Imputation: All 39 financial numeric columns in company_years allow SQL NULL.",
              "4. Score Independence: Altman Z and Beneish M reside in separate ScoreResult rows."],
             fc="#FFFBEB", ec="#92400E", title_fc="#78350F", fontsize=7.2)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_4_erd.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def make_flowchart():
    fig, ax = plt.subplots(figsize=(10.5, 6.6), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9.0)
    ax.axis("off")

    ax.text(7, 8.65, "Veritas Two-Gate Screening Decision Flowchart",
            ha="center", va="center", fontsize=12, fontweight="bold", color="#0F172A")

    def diamond(cx, cy, w, h, text):
        pts = [(cx, cy + h/2), (cx + w/2, cy), (cx, cy - h/2), (cx - w/2, cy)]
        poly = patches.Polygon(pts, closed=True, facecolor="#FFFBEB", edgecolor="#92400E", lw=1.3, zorder=3)
        ax.add_patch(poly)
        ax.text(cx, cy, text, ha="center", va="center", fontsize=7.8, fontweight="bold", color="#0F172A", zorder=4)

    # Start
    start = patches.FancyBboxPatch((3.6, 7.6), 6.8, 0.65, boxstyle="round,pad=0.05,rounding_size=0.3",
                                   facecolor="#E2E8F0", edgecolor="#1E293B", lw=1.3)
    ax.add_patch(start)
    ax.text(7.0, 7.92, "START: Input CompanyYear (t), Optional Prior (t-1), Sector",
            ha="center", va="center", fontsize=8.0, fontweight="bold")

    # Gate 1
    diamond(7.0, 6.3, 4.4, 1.4, "Gate 1: Sector in\nINCOMPATIBLE_ALTMAN_SECTORS?\n(bank, nbfc, insurance, finance)")
    draw_box(ax, 10.2, 5.75, 3.3, 1.1, "Return incompatible_type\nscore=None, zone=None\nlabel='not applicable'",
             fc="#FEF2F2", ec="#991B1B", fontsize=7.6)

    # Gate 2
    diamond(7.0, 4.2, 4.6, 1.5, "Gate 2: Required fields null,\nmissing t-1 (Beneish),\nor zero/invalid denominator?")
    draw_box(ax, 10.2, 3.65, 3.3, 1.1, "Return not_computable\nscore=None, missing_fields=[...]\nlabel='insufficient data'",
             fc="#FFFBEB", ec="#92400E", fontsize=7.6)

    # Compute & Classify
    draw_box(ax, 4.4, 2.0, 5.2, 1.15, "Compute Pure Formula (Altman Z or Beneish M)\nClassify 3-State Zone & Set data_quality\n('partial' if proxy/fallback else 'high_quality')",
             fc="#EFF6FF", ec="#1D4ED8", fontsize=7.8)

    # Enrich & End
    draw_box(ax, 4.4, 0.45, 5.2, 1.0, "Compute Same-Year Sector Percentile (Flipped Z)\nGenerate Ratio Table & Beginner/Technical Drivers",
             fc="#ECFDF5", ec="#065F46", fontsize=7.8)

    arrow(ax, 7.0, 7.58, 7.0, 7.02)
    arrow(ax, 9.22, 6.3, 10.18, 6.3, "YES")
    arrow(ax, 7.0, 5.58, 7.0, 4.98, "NO")
    arrow(ax, 9.32, 4.2, 10.18, 4.2, "YES")
    arrow(ax, 7.0, 3.43, 7.0, 3.18, "NO")
    arrow(ax, 7.0, 1.98, 7.0, 1.48)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_5_flowchart.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_architecture_pipeline()
    make_use_case_diagram()
    make_dfd_diagram()
    make_erd_diagram()
    make_flowchart()
    print("Generated all 5 diagrams in", OUT_DIR)
