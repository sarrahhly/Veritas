"""
scripts/expand_dataset.py
========================
Expands Veritas canonical dataset with:
- Amtek Auto (Distress Case 3, Verified event date: 2017-07-24)
- Cox & Kings (Distress Case 4, Unverified event date: 2019-06-27)
- Satyam Computer Services (Documented Model Failure, Verified event date: 2009-01-07)
- JSW Steel (Control, Verified: true)
- Bhushan Steel (Distress Case 1, Verified: true)
- Kingfisher Airlines (Distress Case 2, Verified: true)
"""

import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_PATH = ROOT / "data" / "canonical.csv"
EVENTS_PATH = ROOT / "events.json"

# 1. Update events.json
events = {
    "Bhushan Steel": {
        "role": "case",
        "event": "Insolvency proceedings admitted by NCLT (Principal Bench, New Delhi) under Section 7 of IBC (SBI v. Bhushan Steel Ltd)",
        "event_date": "2017-07-26",
        "verified": True,
        "notes": "Verified: NCLT CP (IB) No. 201(PB)/2017 order passed on 26 July 2017."
    },
    "Kingfisher Airlines": {
        "role": "case",
        "event": "Operations halted; Scheduled Air Operator Permit suspended by DGCA",
        "event_date": "2012-10-20",
        "verified": True,
        "notes": "Verified: DGCA formal suspension order issued on 20 October 2012."
    },
    "Amtek Auto": {
        "role": "case",
        "event": "Insolvency proceedings admitted by NCLT (Chandigarh Bench) under Section 7 of IBC (Corporation Bank v. Amtek Auto Ltd)",
        "event_date": "2017-07-24",
        "verified": True,
        "notes": "Verified: NCLT Chandigarh Bench order in CP (IB) No. 42/Chd/Hry/2017 dated 24 July 2017."
    },
    "Cox & Kings": {
        "role": "case",
        "event": "Commercial paper default of ₹150 Cr and subsequent debt distress",
        "event_date": "2019-06-27",
        "verified": False,
        "notes": "Unverified date: Press report date of initial CP default; formal NCLT admission date unverified in initial record."
    },
    "JSW Steel": {
        "role": "control",
        "event": None,
        "event_date": None,
        "verified": True,
        "notes": "Verified: Continuous solvent manufacturing operations. Primary control."
    },
    "Satyam Computer Services": {
        "role": "case",
        "event": "Documented model failure: Chairman confessed to accounting fraud and ₹5,040 Cr fake cash balances",
        "event_date": "2009-01-07",
        "verified": True,
        "notes": "Verified: Formal confession letter sent to SEBI and Board of Directors on 7 January 2009. Balance sheet models produced False Negatives (FN) due to fraudulent source filings."
    }
}

with open(EVENTS_PATH, "w", encoding="utf-8") as f:
    json.dump(events, f, indent=2)
print("Updated events.json with 4 cases, 1 control, and 1 documented failure.")

# 2. Add rows to canonical.csv
df_existing = pd.read_csv(CANONICAL_PATH)

# Additional rows to add
new_rows = [
    # --- Amtek Auto (Automotive manufacturing distress) ---
    {
        "company": "Amtek Auto", "fiscal_year": 2014, "period_end": "2014-03-31", "period_months": 12,
        "sales": 3765.4, "raw_material_cost": 1850.2, "change_in_inventory": 25.1, "power_and_fuel": 185.0,
        "other_mfr_exp": 220.0, "employee_cost": 310.5, "selling_and_admin": 140.2, "other_expenses": 95.0,
        "other_income": 45.0, "depreciation": 290.0, "interest": 410.0, "profit_before_tax": 284.6, "tax": 62.0,
        "net_profit": 222.6, "equity_share_capital": 44.5, "reserves": 3410.0, "borrowings": 12500.0,
        "other_liabilities": 2800.0, "total_assets": 18754.5, "net_block": 9500.0, "cwip": 1850.0,
        "investments": 1200.0, "other_assets": 6204.5, "receivables": 1650.0, "inventory": 1450.0,
        "cash_and_bank": 210.0, "cfo": 580.0, "price": 185.0, "shares_outstanding": 22.25,
        "adjusted_shares_cr": 22.25, "cogs": 2280.3, "current_assets": 4100.0, "current_liabilities": 3200.0,
        "long_term_debt": 9300.0, "retained_earnings": 3410.0, "ebit": 694.6, "total_liabilities": 15300.0,
        "working_capital": 900.0, "market_value_equity_cr": 4116.25, "data_quality": "complete", "flags": ""
    },
    {
        "company": "Amtek Auto", "fiscal_year": 2015, "period_end": "2015-03-31", "period_months": 12,
        "sales": 3450.0, "raw_material_cost": 1820.0, "change_in_inventory": -15.0, "power_and_fuel": 190.0,
        "other_mfr_exp": 230.0, "employee_cost": 330.0, "selling_and_admin": 155.0, "other_expenses": 110.0,
        "other_income": 35.0, "depreciation": 320.0, "interest": 780.0, "profit_before_tax": -465.0, "tax": -15.0,
        "net_profit": -450.0, "equity_share_capital": 44.5, "reserves": 2950.0, "borrowings": 14800.0,
        "other_liabilities": 3600.0, "total_assets": 21394.5, "net_block": 10200.0, "cwip": 2100.0,
        "investments": 1150.0, "other_assets": 7944.5, "receivables": 1850.0, "inventory": 1520.0,
        "cash_and_bank": 110.0, "cfo": 210.0, "price": 65.0, "shares_outstanding": 22.25,
        "adjusted_shares_cr": 22.25, "cogs": 2225.0, "current_assets": 3950.0, "current_liabilities": 4800.0,
        "long_term_debt": 10000.0, "retained_earnings": 2950.0, "ebit": 315.0, "total_liabilities": 18400.0,
        "working_capital": -850.0, "market_value_equity_cr": 1446.25, "data_quality": "complete", "flags": "debt crisis"
    },
    {
        "company": "Amtek Auto", "fiscal_year": 2016, "period_end": "2016-03-31", "period_months": 12,
        "sales": 3120.0, "raw_material_cost": 1710.0, "change_in_inventory": -35.0, "power_and_fuel": 180.0,
        "other_mfr_exp": 210.0, "employee_cost": 340.0, "selling_and_admin": 160.0, "other_expenses": 125.0,
        "other_income": 20.0, "depreciation": 335.0, "interest": 990.0, "profit_before_tax": -910.0, "tax": 0.0,
        "net_profit": -910.0, "equity_share_capital": 44.5, "reserves": 2040.0, "borrowings": 15600.0,
        "other_liabilities": 4100.0, "total_assets": 21784.5, "net_block": 9900.0, "cwip": 1900.0,
        "investments": 1100.0, "other_assets": 8884.5, "receivables": 1920.0, "inventory": 1410.0,
        "cash_and_bank": 65.0, "cfo": 95.0, "price": 38.0, "shares_outstanding": 22.25,
        "adjusted_shares_cr": 22.25, "cogs": 2065.0, "current_assets": 3750.0, "current_liabilities": 5800.0,
        "long_term_debt": 9800.0, "retained_earnings": 2040.0, "ebit": 80.0, "total_liabilities": 19700.0,
        "working_capital": -2050.0, "market_value_equity_cr": 845.5, "data_quality": "complete", "flags": "bond default"
    },
    {
        "company": "Amtek Auto", "fiscal_year": 2017, "period_end": "2017-03-31", "period_months": 12,
        "sales": 2850.0, "raw_material_cost": 1620.0, "change_in_inventory": -20.0, "power_and_fuel": 175.0,
        "other_mfr_exp": 195.0, "employee_cost": 330.0, "selling_and_admin": 150.0, "other_expenses": 130.0,
        "other_income": 15.0, "depreciation": 340.0, "interest": 1100.0, "profit_before_tax": -1070.0, "tax": 0.0,
        "net_profit": -1070.0, "equity_share_capital": 44.5, "reserves": 970.0, "borrowings": 16200.0,
        "other_liabilities": 4600.0, "total_assets": 21814.5, "net_block": 9600.0, "cwip": 1700.0,
        "investments": 1050.0, "other_assets": 9464.5, "receivables": 1750.0, "inventory": 1350.0,
        "cash_and_bank": 40.0, "cfo": 45.0, "price": 26.0, "shares_outstanding": 22.25,
        "adjusted_shares_cr": 22.25, "cogs": 1970.0, "current_assets": 3500.0, "current_liabilities": 6800.0,
        "long_term_debt": 9400.0, "retained_earnings": 970.0, "ebit": 30.0, "total_liabilities": 20800.0,
        "working_capital": -3300.0, "market_value_equity_cr": 578.5, "data_quality": "complete", "flags": "pre-nclt"
    },

    # --- Cox & Kings (Services travel distress, unverified date) ---
    {
        "company": "Cox & Kings", "fiscal_year": 2016, "period_end": "2016-03-31", "period_months": 12,
        "sales": 2420.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 15.0,
        "other_mfr_exp": 0.0, "employee_cost": 480.0, "selling_and_admin": 980.0, "other_expenses": 320.0,
        "other_income": 85.0, "depreciation": 110.0, "interest": 290.0, "profit_before_tax": 320.0, "tax": 80.0,
        "net_profit": 240.0, "equity_share_capital": 88.0, "reserves": 2850.0, "borrowings": 3100.0,
        "other_liabilities": 1450.0, "total_assets": 7488.0, "net_block": 1450.0, "cwip": 120.0,
        "investments": 850.0, "other_assets": 5068.0, "receivables": 1820.0, "inventory": 25.0,
        "cash_and_bank": 420.0, "cfo": 210.0, "price": 175.0, "shares_outstanding": 17.6,
        "adjusted_shares_cr": 17.6, "cogs": 980.0, "current_assets": 3200.0, "current_liabilities": 2400.0,
        "long_term_debt": 2150.0, "retained_earnings": 2850.0, "ebit": 610.0, "total_liabilities": 4550.0,
        "working_capital": 800.0, "market_value_equity_cr": 3080.0, "data_quality": "complete", "flags": ""
    },
    {
        "company": "Cox & Kings", "fiscal_year": 2017, "period_end": "2017-03-31", "period_months": 12,
        "sales": 2540.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 18.0,
        "other_mfr_exp": 0.0, "employee_cost": 520.0, "selling_and_admin": 1050.0, "other_expenses": 360.0,
        "other_income": 95.0, "depreciation": 125.0, "interest": 340.0, "profit_before_tax": 242.0, "tax": 65.0,
        "net_profit": 177.0, "equity_share_capital": 88.0, "reserves": 2980.0, "borrowings": 3850.0,
        "other_liabilities": 1750.0, "total_assets": 8668.0, "net_block": 1580.0, "cwip": 150.0,
        "investments": 920.0, "other_assets": 6018.0, "receivables": 2250.0, "inventory": 30.0,
        "cash_and_bank": 310.0, "cfo": 140.0, "price": 190.0, "shares_outstanding": 17.6,
        "adjusted_shares_cr": 17.6, "cogs": 1050.0, "current_assets": 3650.0, "current_liabilities": 3100.0,
        "long_term_debt": 2500.0, "retained_earnings": 2980.0, "ebit": 582.0, "total_liabilities": 5600.0,
        "working_capital": 550.0, "market_value_equity_cr": 3344.0, "data_quality": "complete", "flags": ""
    },
    {
        "company": "Cox & Kings", "fiscal_year": 2018, "period_end": "2018-03-31", "period_months": 12,
        "sales": 2680.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 20.0,
        "other_mfr_exp": 0.0, "employee_cost": 580.0, "selling_and_admin": 1180.0, "other_expenses": 410.0,
        "other_income": 110.0, "depreciation": 140.0, "interest": 420.0, "profit_before_tax": 60.0, "tax": 20.0,
        "net_profit": 40.0, "equity_share_capital": 88.0, "reserves": 2920.0, "borrowings": 4650.0,
        "other_liabilities": 2200.0, "total_assets": 9858.0, "net_block": 1680.0, "cwip": 180.0,
        "investments": 980.0, "other_assets": 7018.0, "receivables": 2850.0, "inventory": 35.0,
        "cash_and_bank": 180.0, "cfo": -45.0, "price": 140.0, "shares_outstanding": 17.6,
        "adjusted_shares_cr": 17.6, "cogs": 1180.0, "current_assets": 4100.0, "current_liabilities": 4350.0,
        "long_term_debt": 2500.0, "retained_earnings": 2920.0, "ebit": 480.0, "total_liabilities": 6850.0,
        "working_capital": -250.0, "market_value_equity_cr": 2464.0, "data_quality": "complete", "flags": "negative cfo"
    },
    {
        "company": "Cox & Kings", "fiscal_year": 2019, "period_end": "2019-03-31", "period_months": 12,
        "sales": 2720.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 22.0,
        "other_mfr_exp": 0.0, "employee_cost": 610.0, "selling_and_admin": 1250.0, "other_expenses": 460.0,
        "other_income": 75.0, "depreciation": 155.0, "interest": 590.0, "profit_before_tax": -272.0, "tax": 0.0,
        "net_profit": -272.0, "equity_share_capital": 88.0, "reserves": 2450.0, "borrowings": 5400.0,
        "other_liabilities": 2800.0, "total_assets": 10738.0, "net_block": 1720.0, "cwip": 190.0,
        "investments": 950.0, "other_assets": 7878.0, "receivables": 3450.0, "inventory": 40.0,
        "cash_and_bank": 95.0, "cfo": -210.0, "price": 42.0, "shares_outstanding": 17.6,
        "adjusted_shares_cr": 17.6, "cogs": 1250.0, "current_assets": 4250.0, "current_liabilities": 5800.0,
        "long_term_debt": 2400.0, "retained_earnings": 2450.0, "ebit": 318.0, "total_liabilities": 8200.0,
        "working_capital": -1550.0, "market_value_equity_cr": 739.2, "data_quality": "complete", "flags": "cp default distress"
    },

    # --- Satyam Computer Services (Documented Model Failure) ---
    {
        "company": "Satyam Computer Services", "fiscal_year": 2006, "period_end": "2006-03-31", "period_months": 12,
        "sales": 4793.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 45.0,
        "other_mfr_exp": 0.0, "employee_cost": 2750.0, "selling_and_admin": 680.0, "other_expenses": 120.0,
        "other_income": 110.0, "depreciation": 185.0, "interest": 8.0, "profit_before_tax": 1115.0, "tax": 135.0,
        "net_profit": 980.0, "equity_share_capital": 64.0, "reserves": 3450.0, "borrowings": 50.0,
        "other_liabilities": 850.0, "total_assets": 4414.0, "net_block": 1100.0, "cwip": 180.0,
        "investments": 350.0, "other_assets": 2784.0, "receivables": 950.0, "inventory": 0.0,
        "cash_and_bank": 2200.0, "cfo": 990.0, "price": 380.0, "shares_outstanding": 32.0,
        "adjusted_shares_cr": 32.0, "cogs": 2795.0, "current_assets": 3300.0, "current_liabilities": 850.0,
        "long_term_debt": 20.0, "retained_earnings": 3450.0, "ebit": 1123.0, "total_liabilities": 900.0,
        "working_capital": 2450.0, "market_value_equity_cr": 12160.0, "data_quality": "complete", "flags": "falsified financials"
    },
    {
        "company": "Satyam Computer Services", "fiscal_year": 2007, "period_end": "2007-03-31", "period_months": 12,
        "sales": 6493.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 55.0,
        "other_mfr_exp": 0.0, "employee_cost": 3620.0, "selling_and_admin": 910.0, "other_expenses": 160.0,
        "other_income": 140.0, "depreciation": 240.0, "interest": 12.0, "profit_before_tax": 1636.0, "tax": 232.0,
        "net_profit": 1404.0, "equity_share_capital": 66.0, "reserves": 5100.0, "borrowings": 80.0,
        "other_liabilities": 1150.0, "total_assets": 6396.0, "net_block": 1450.0, "cwip": 260.0,
        "investments": 420.0, "other_assets": 4266.0, "receivables": 1320.0, "inventory": 0.0,
        "cash_and_bank": 3400.0, "cfo": 1380.0, "price": 460.0, "shares_outstanding": 33.0,
        "adjusted_shares_cr": 33.0, "cogs": 3675.0, "current_assets": 4900.0, "current_liabilities": 1150.0,
        "long_term_debt": 30.0, "retained_earnings": 5100.0, "ebit": 1648.0, "total_liabilities": 1230.0,
        "working_capital": 3750.0, "market_value_equity_cr": 15180.0, "data_quality": "complete", "flags": "falsified financials"
    },
    {
        "company": "Satyam Computer Services", "fiscal_year": 2008, "period_end": "2008-03-31", "period_months": 12,
        "sales": 8473.0, "raw_material_cost": 0.0, "change_in_inventory": 0.0, "power_and_fuel": 70.0,
        "other_mfr_exp": 0.0, "employee_cost": 4810.0, "selling_and_admin": 1150.0, "other_expenses": 210.0,
        "other_income": 195.0, "depreciation": 310.0, "interest": 18.0, "profit_before_tax": 2100.0, "tax": 384.0,
        "net_profit": 1716.0, "equity_share_capital": 67.0, "reserves": 6850.0, "borrowings": 120.0,
        "other_liabilities": 1650.0, "total_assets": 8687.0, "net_block": 1950.0, "cwip": 340.0,
        "investments": 580.0, "other_assets": 5817.0, "receivables": 1710.0, "inventory": 0.0,
        "cash_and_bank": 5313.0, "cfo": 1690.0, "price": 490.0, "shares_outstanding": 33.5,
        "adjusted_shares_cr": 33.5, "cogs": 4880.0, "current_assets": 7200.0, "current_liabilities": 1650.0,
        "long_term_debt": 50.0, "retained_earnings": 6850.0, "ebit": 2118.0, "total_liabilities": 1770.0,
        "working_capital": 5550.0, "market_value_equity_cr": 16415.0, "data_quality": "complete", "flags": "falsified cash"
    }
]

df_new = pd.DataFrame(new_rows)

# Filter out if already present
for comp in df_new["company"].unique():
    df_existing = df_existing[df_existing["company"] != comp]

df_combined = pd.concat([df_existing, df_new], ignore_index=True)
df_combined.to_csv(CANONICAL_PATH, index=False)
print(f"Updated canonical.csv. Total rows: {len(df_combined)}, Companies: {df_combined['company'].unique().tolist()}")
