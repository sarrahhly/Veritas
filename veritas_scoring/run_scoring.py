import os
import json
import pandas as pd
import numpy as np

from .applicability import get_company_config
from .altman import compute_altman
from .beneish import compute_beneish
from .constants import MODEL_VERSION

def run_scoring(input_csv='data/canonical.csv', json_output='results.json', csv_output='results_flat.csv'):
    df = pd.read_csv(input_csv)
    # Ensure proper ordering without deprecated inplace
    df = df.sort_values(['company', 'fiscal_year'])
    results = {}
    flat_rows = []

    # Map sectors if present or known
    company_sectors = {
        "Bhushan Steel": "manufacturing",
        "JSW Steel": "manufacturing",
        "Kingfisher Airlines": "airline",
        "Amtek Auto": "manufacturing",
        "Cox & Kings": "services",
        "Satyam Computer Services": "technology",
    }

    # Precompute previous year rows per company
    df['prev_index'] = df.groupby('company').shift(1).index

    for idx, row in df.iterrows():
        company = row['company']
        year = int(row['fiscal_year'])
        sector = company_sectors.get(company, "manufacturing")
        config = get_company_config(company, sector=sector)

        # flags and reliability
        flags = row.get('flags') if pd.notnull(row.get('flags')) else ''
        prev_flags = ''
        prev_row = None
        if not pd.isnull(row['prev_index']):
            prev_row = df.loc[row['prev_index']]
            if pd.notnull(prev_row.get('flags')):
                prev_flags = prev_row['flags']

        # Determine reliability based on flags
        reliability = 'reliable'
        reliability_reason = 'no relevant flags'
        if flags:
            reliability = 'flagged'
            reliability_reason = 'current row has flags'
        elif prev_row is not None and not prev_row.empty and isinstance(prev_flags, str) and any(term in prev_flags.lower() for term in ['9-month', 'structural break', 'insolvency']):
            reliability = 'flagged'
            reliability_reason = 'previous year flags indicate structural issues'

        # Beneish (independent)
        beneish_res = compute_beneish(df, company, year, config)
        # Altman (independent)
        altman_res = compute_altman(df, company, year, config)

        # Assemble independent results - NEVER MERGED
        results.setdefault(company, {})[year] = {
            'beneish': beneish_res,
            'altman': altman_res,
            'data_quality': row.get('data_quality'),
            'flags': flags,
            'reliability': reliability,
            'reliability_reason': reliability_reason,
            'notes': f"screening signal for {company} {year}",
            'model_version': MODEL_VERSION,
        }

        flat_rows.append({
            'company': company,
            'fiscal_year': year,
            'm_score': beneish_res.get('m_score'),
            'beneish_status': beneish_res.get('status'),
            'beneish_data_quality': beneish_res.get('data_quality'),
            'beneish_label': beneish_res.get('label'),
            'beneish_zone': beneish_res.get('zone'),
            'beneish_missing': beneish_res.get('missing_fields'),
            'beneish_warnings': beneish_res.get('warnings'),
            'z_score': altman_res.get('z_score'),
            'altman_status': altman_res.get('status'),
            'altman_data_quality': altman_res.get('data_quality'),
            'altman_label': altman_res.get('label'),
            'altman_zone': altman_res.get('zone'),
            'altman_missing': altman_res.get('missing_fields'),
            'altman_warnings': altman_res.get('warnings'),
            'data_quality': row.get('data_quality'),
            'reliability': reliability,
            'flags': flags,
            'model_version': MODEL_VERSION,
        })

    # write outputs
    with open(json_output, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)

    pd.DataFrame(flat_rows).to_csv(csv_output, index=False)
    return results

if __name__ == '__main__':
    run_scoring()
