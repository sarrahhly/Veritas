import { useCompanies, useCaseStudies, useHealth } from '../hooks/useApi'
import { DQ_CLASS, DQ_LABEL, DISCLAIMER } from '../constants'

const DQ_TAXONOMY = [
  { dq: 'high_quality', desc: 'All required financial line items present and verified for the fiscal period. Score computed normally with full determinism.' },
  { dq: 'partial', desc: 'Some secondary fields missing or proxy applied (e.g. proxy COGS for airlines); score computed with documented applicability caveats.' },
  { dq: 'not_computable', desc: 'Required inputs or prior comparative year statement absent. Score is strictly null — missing data is never imputed or estimated.' },
  { dq: 'incompatible_type', desc: 'Entity type (e.g. bank, NBFC) is explicitly excluded from this model due to incompatible balance sheet structures.' },
]

export default function DataLimitations() {
  const { data: health } = useHealth()
  const { data: companies } = useCompanies()
  const { data: studies } = useCaseStudies()

  const compCount = health?.total_companies ?? companies?.length ?? '—'
  const caseCount = studies?.length ?? 6
  const totalYears = health?.total_years ?? '—'

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="border-b border-[var(--ledger-rule-dark)] pb-4">
        <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
          Audit Reference // Working Paper Section F: Methodological Limitations
        </div>
        <h1 className="text-3xl font-serif font-bold text-[var(--ink)] mt-1">
          Model Specifications, Data Quality & Known Limitations
        </h1>
        <p className="text-xs font-mono text-[var(--ink-muted)] mt-1 max-w-3xl">
          Veritas is an objective screening tool. It does not provide bankruptcy verdicts, fraud declarations, or investment advice.
        </p>
      </div>

      {/* Dynamic Inventory Header */}
      <div className="p-4 bg-[var(--paper-card)] border border-[var(--ledger-rule)] flex flex-wrap items-center justify-between gap-4 font-mono text-xs">
        <div>
          <span className="text-[var(--ink-muted)] uppercase tracking-wider">Active Registry:</span>{' '}
          <strong className="text-[var(--ink)] font-bold">{compCount} companies</strong>
        </div>
        <div>
          <span className="text-[var(--ink-muted)] uppercase tracking-wider">Statement Records:</span>{' '}
          <strong className="text-[var(--ink)] font-bold">{totalYears} fiscal years</strong>
        </div>
        <div>
          <span className="text-[var(--ink-muted)] uppercase tracking-wider">Backtest Benchmark:</span>{' '}
          <strong className="text-[var(--ink)] font-bold">N = {caseCount} case studies</strong>
        </div>
        <div className="text-[var(--verdigris)] font-bold">
          ✓ Dynamic Data Linkage
        </div>
      </div>

      {/* Model applicability table */}
      <section className="space-y-3">
        <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
          Model Applicability & Non-Negotiable Rules
        </h2>
        <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto">
          <table className="ledger-table">
            <thead>
              <tr>
                <th style={{ width: '30%' }}>Policy / Invariant</th>
                <th style={{ width: '70%' }}>Forensic Rationale & Operational Rule</th>
              </tr>
            </thead>
            <tbody>
              {[
                ['Altman — Bank / NBFC Exclusion', 'Altman Z-Score employs working capital, retained earnings, and operating earnings ratios that cannot be meaningfully applied to financial intermediaries. All financial institutions receive data_quality = incompatible_type.'],
                ['Altman — Original 1968 Model', 'Strict implementation of the published 5-variable model: Z = 1.2·X1 + 1.4·X2 + 3.3·X3 + 0.6·X4 + 1.0·X5. Distress cutoff is 1.81; Safe cutoff is 2.99.'],
                ['Beneish — Prior Year Prerequisite', 'All 7 comparative index ratios (DSRI, GMI, AQI, SGI, DEPI, SGAI, LVGI) require the prior fiscal year (FY-1) comparative figures. If the prior statement is missing, Beneish returns not_computable.'],
                ['Beneish — Published Weights & TATA Cash-Flow Variant', 'M = -4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI + 0.115·DEPI - 0.172·SGAI - 0.327·LVGI + 4.679·TATA (Beneish 1999 Table 3). Indices DSRI..LVGI use published definitions (net_block as PP&E); TATA uses the cash-flow variant (Net Profit - CFO) / Total Assets because current debt maturities and income tax payable are absent from the canonical schema.'],
                ['Strict Null Rule (No Estimation)', 'Missing data stays null. Zero-substitution, mean imputation, and synthetic proxy filling are strictly prohibited.'],
                ['Score Independence (Never Merged)', 'Altman Z and Beneish M are evaluated independently and are never merged into a synthetic composite score or combined verdict.'],
              ].map(([rule, detail], i) => (
                <tr key={i}>
                  <td className="font-mono text-xs font-bold text-[var(--ink)] align-top">
                    {rule}
                  </td>
                  <td className="font-sans text-xs text-[var(--ink-muted)] leading-relaxed">
                    {detail}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Data quality taxonomy */}
      <section className="space-y-3">
        <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
          Data Quality State Taxonomy
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {DQ_TAXONOMY.map(({ dq, desc }) => (
            <div key={dq} className="p-4 bg-[var(--paper-card)] border border-[var(--ledger-rule)] space-y-2">
              <div className="flex items-center justify-between">
                <span className={DQ_CLASS[dq] || 'stamp-chip stamp-neutral'}>
                  {DQ_LABEL[dq]}
                </span>
                <span className="font-mono text-[10px] text-[var(--ink-faint)]">{dq}</span>
              </div>
              <p className="font-sans text-xs text-[var(--ink-muted)] leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Known limitations */}
      <section className="space-y-3">
        <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
          Known Limitations & Disclosure Notes
        </h2>
        <div className="p-5 bg-[var(--paper-card)] border border-[var(--ledger-rule)] space-y-2.5 font-mono text-xs text-[var(--ink-muted)]">
          <div>
            • <strong>Proxy COGS & Cash-Flow TATA Variant:</strong> Kingfisher Airlines does not separately report raw material cost in statutory airline reporting; operating expenses are used as a COGS proxy (marked <code className="text-[var(--ink)]">partial</code>). In addition, TATA is computed using the cash-flow variant <code className="text-[var(--ink)]">(Net Profit - CFO) / Total Assets</code> rather than Beneish&apos;s balance-sheet working-capital accruals formula because current maturities of long-term debt and income tax payable are unavailable in the canonical schema.
          </div>
          <div>
            • <strong>Backtest Lead-Time Bounds (First Year of Data):</strong> Reported lead times are upper-bounded by each entity&apos;s earliest available fiscal year in the dataset rather than when deterioration first began. Specifically, all four pre-event Altman hits are flagged on their very first available statement year (Bhushan Steel FY2012, Kingfisher Airlines FY2006, Amtek Auto FY2014, Cox &amp; Kings FY2016), and three pre-event Beneish hits are flagged on their very first computable comparative year (Bhushan Steel FY2013, Kingfisher Airlines FY2007, Satyam Computer Services FY2007).
          </div>
          <div>
            • <strong>Backtest Flagging Asymmetry ("Any Flagged Year"):</strong> The retrospective backtest marks a distress case as a true positive (TP) if <em>any</em> pre-event year crosses the cutoff, whereas the healthy control (JSW Steel) is counted as a false positive (FP) if <em>any</em> year across its 10-year horizon crosses the cutoff. Multi-year hit aggregation favours sensitivity/detection while leaving precision/recall intentionally omitted at N = {caseCount}.
          </div>
          <div>
            • <strong>GMI Coefficient:</strong> Set to 0.528 per published literature (Beneish 1999 Table 3). Weights are versioned and never calibrated or tuned to fit empirical test samples.
          </div>
          <div>
            • <strong>Sector Peer Cohort Size:</strong> Reference set consists of {compCount} registered companies across manufacturing, airlines, services, technology, and NBFCs. Cohort sizes are explicitly stated alongside every percentile.
          </div>
          <div>
            • <strong>Jurisdictional & Accounting Standards:</strong> Altman (1968) and Beneish (1999) were originally developed on US GAAP manufacturing filings. Applicability to Indian Ind-AS and historical filings requires careful contextual interpretation.
          </div>
          <div>
            • <strong>Point-in-Time Data:</strong> Screener.in exports reflect reported financials at ingestion time; subsequent retroactive restatements are not auto-reflected without a re-ingestion cycle.
          </div>
        </div>
      </section>

      {/* Data sources */}
      <section className="space-y-3">
        <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
          Provenance & Data Ingestion Channels
        </h2>
        <div className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] p-5 space-y-2 font-mono text-xs text-[var(--ink-muted)]">
          <div>• <strong>Screener.in (CSV Ingestion):</strong> Canonical statement figures exported from audited annual reports and ingested idempotently.</div>
          <div>• <strong>yfinance Batch Ingestion:</strong> Asynchronous batch fetching for market price and comparative peer quotes. Never executed synchronously on user request path.</div>
          <div>• <strong>Seeded Database:</strong> {compCount} companies, {totalYears} statement periods, loaded from <code className="text-[var(--ink)] font-bold">data/canonical.csv</code> and versioned seed records.</div>
        </div>
      </section>

      {/* Persistent Disclaimer */}
      <div className="p-4 bg-[var(--paper-subtle)] border border-[var(--ledger-rule-dark)] text-xs font-mono text-[var(--ink)] text-center">
        {DISCLAIMER}
      </div>
    </div>
  )
}
