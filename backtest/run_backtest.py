"""
backtest/run_backtest.py
========================
Retrospective backtest of Altman Z-Score and Beneish M-Score across
known distress cases, control peers, and documented failure cases.

Non-negotiable reporting standard:
- Report strictly contingency COUNTS: TP, FP, FN, TN under both:
  1. Primary / Headline Definition: Elevated only (Altman Z < 1.81, Beneish M > -1.78)
  2. Inclusive Definition: Elevated + Gray (Altman Z <= 2.99, Beneish M >= -2.22)
- Intentionally omit precision, recall, and F1 calculations: sample size
  is too small for meaningful percentages, avoiding misleading claims
  ("signals, never verdicts").
- Limitations:
  (a) Lead times are bounded by each company's first year of data in canonical.csv.
  (b) "Any flagged year" counts as TP for cases vs FP for controls, favouring detection.
"""

import json
import csv
from datetime import datetime
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RESULTS_PATH = PROJECT_ROOT / "results.json"
CANONICAL_PATH = PROJECT_ROOT / "data" / "canonical.csv"
EVENTS_PATH = PROJECT_ROOT / "events.json"
SUMMARY_PATH = PROJECT_ROOT / "backtest_summary.json"

# Load results (dict of companies -> years -> data)
with open(RESULTS_PATH, "r", encoding="utf-8") as f:
    results_dict = json.load(f)

# Load canonical periods for date comparison
period_ends = {}
with open(CANONICAL_PATH, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        company = row["company"]
        year = int(row["fiscal_year"])
        period_end = datetime.strptime(row["period_end"], "%Y-%m-%d").date()
        period_ends[(company, year)] = period_end

# Load events
with open(EVENTS_PATH, "r", encoding="utf-8") as f:
    events = json.load(f)

def run_evaluation(include_gray: bool = False):
    """Run backtest evaluation under either Elevated Only or Elevated + Gray."""
    summary = {
        "Beneish": {"TP": 0, "FP": 0, "FN": 0, "TN": 0},
        "Altman": {"TP": 0, "FP": 0, "FN": 0, "TN": 0},
    }
    cases = {}

    def is_flagged(label: str) -> bool:
        if not label:
            return False
        l = label.lower()
        if include_gray:
            return l in {"high", "elevated", "medium", "gray"}
        return l in {"high", "elevated"}

    for model in ["beneish", "altman"]:
        model_cap = model.capitalize()
        for company, ev in events.items():
            role = ev.get("role")
            event_date_str = ev.get("event_date")
            event_date = datetime.strptime(event_date_str, "%Y-%m-%d").date() if event_date_str else None
            
            company_years = results_dict.get(company, {})
            pre_event_positive = False
            post_event_positive = False
            first_flagged_year = None
            first_flagged_period_end = None
            
            for year_str, year_data in sorted(company_years.items(), key=lambda x: int(x[0])):
                year = int(year_str)
                period_end = period_ends.get((company, year))
                if not period_end:
                    continue
                model_info = year_data.get(model)
                if isinstance(model_info, dict):
                    label = model_info.get("label") or model_info.get("zone")
                else:
                    label = year_data.get(f"{model}_label")
                if not label:
                    continue
                
                if is_flagged(label):
                    if first_flagged_year is None:
                        first_flagged_year = year
                        first_flagged_period_end = period_end
                    if event_date and period_end < event_date:
                        pre_event_positive = True
                    else:
                        post_event_positive = True

            lead_years = None
            if event_date and first_flagged_period_end and first_flagged_period_end < event_date:
                lead_days = (event_date - first_flagged_period_end).days
                lead_years = round(lead_days / 365.25, 2)

            outcome = ""
            if role == "case":
                if pre_event_positive:
                    summary[model_cap]["TP"] += 1
                    outcome = "TP"
                else:
                    summary[model_cap]["FN"] += 1
                    outcome = "FN"
            else:  # control
                if pre_event_positive or post_event_positive:
                    summary[model_cap]["FP"] += 1
                    outcome = "FP"
                else:
                    summary[model_cap]["TN"] += 1
                    outcome = "TN"

            if company not in cases:
                cases[company] = {
                    "role": role,
                    "event": ev.get("event"),
                    "event_date": ev.get("event_date"),
                }
            cases[company][f"{model}_outcome"] = outcome
            cases[company][f"{model}_first_flagged_year"] = first_flagged_year
            cases[company][f"{model}_lead_years"] = lead_years

    return summary, cases

# Compute both definitions
summary_elevated, cases_elevated = run_evaluation(include_gray=False)
summary_gray, cases_gray = run_evaluation(include_gray=True)

backtest_output = {
    "headline_elevated_only": {
        "contingency_table": summary_elevated,
        "cases": cases_elevated,
    },
    "inclusive_elevated_and_gray": {
        "contingency_table": summary_gray,
        "cases": cases_gray,
    },
    # Backwards compatibility key
    "Beneish": summary_elevated["Beneish"],
    "Altman": summary_elevated["Altman"],
}

with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
    json.dump(backtest_output, f, indent=2)

print("\n" + "=" * 80)
print("VERITAS DUAL RETROSPECTIVE BACKTEST SUMMARY")
print("=" * 80)
print("Policy: Raw contingency counts ONLY (TP / FP / FN / TN). Precision/Recall/F1 omitted.\n")

print("DEFINITION 1: HEADLINE (Elevated Only -- Altman Z < 1.81, Beneish M > -1.78)")
print("-" * 80)
for m in ["Altman", "Beneish"]:
    counts = summary_elevated[m]
    print(f"  {m:<8} -> TP: {counts['TP']} | FP: {counts['FP']} | FN: {counts['FN']} | TN: {counts['TN']}")

print("\nDEFINITION 2: INCLUSIVE (Elevated + Gray -- Altman Z <= 2.99, Beneish M >= -2.22)")
print("-" * 80)
for m in ["Altman", "Beneish"]:
    counts = summary_gray[m]
    print(f"  {m:<8} -> TP: {counts['TP']} | FP: {counts['FP']} | FN: {counts['FN']} | TN: {counts['TN']}")

print("\n" + "=" * 80)
print("CASE-BY-CASE BREAKDOWN (First Flagged Year & Lead Years)")
print("=" * 80)
for comp in events.keys():
    ev = events[comp]
    c_el = cases_elevated[comp]
    c_gr = cases_gray[comp]
    date_str = ev.get('event_date') or "N/A (Control)"
    print(f"\n* {comp} (Role: {ev.get('role')}, Event Date: {date_str})")
    print(f"  - Altman (Elevated Only): {c_el['altman_outcome']} | First Flagged: FY{c_el['altman_first_flagged_year']} | Lead: {c_el['altman_lead_years']} yrs")
    print(f"  - Altman (Elevated+Gray): {c_gr['altman_outcome']} | First Flagged: FY{c_gr['altman_first_flagged_year']} | Lead: {c_gr['altman_lead_years']} yrs")
    print(f"  - Beneish (Elevated Only): {c_el['beneish_outcome']} | First Flagged: FY{c_el['beneish_first_flagged_year']} | Lead: {c_el['beneish_lead_years']} yrs")
    print(f"  - Beneish (Elevated+Gray): {c_gr['beneish_outcome']} | First Flagged: FY{c_gr['beneish_first_flagged_year']} | Lead: {c_gr['beneish_lead_years']} yrs")
print("\n" + "=" * 80)
