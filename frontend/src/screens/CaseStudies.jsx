import { Link } from 'react-router-dom'
import { useBacktest, useCompanies } from '../hooks/useApi'

const FALLBACK_BACKTEST = {
  headline_elevated_only: {
    contingency_table: {
      Altman: { TP: 4, FP: 1, FN: 1, TN: 0 },
      Beneish: { TP: 3, FP: 0, FN: 2, TN: 1 },
    },
    cases: {
      'Bhushan Steel': {
        role: 'case',
        event: 'Insolvency proceedings admitted by the National Company Law Tribunal (NCLT)',
        event_date: '2017-07-26',
        altman_outcome: 'TP', altman_first_flagged_year: 2012, altman_lead_years: 5.32,
        beneish_outcome: 'TP', beneish_first_flagged_year: 2013, beneish_lead_years: 4.32,
      },
      'Kingfisher Airlines': {
        role: 'case',
        event: 'Operations halted; Scheduled Air Operator Permit suspended by the Directorate General of Civil Aviation (DGCA)',
        event_date: '2012-10-20',
        altman_outcome: 'TP', altman_first_flagged_year: 2006, altman_lead_years: 6.31,
        beneish_outcome: 'TP', beneish_first_flagged_year: 2007, beneish_lead_years: 5.31,
      },
      'Amtek Auto': {
        role: 'case',
        event: 'Insolvency proceedings admitted by the National Company Law Tribunal (NCLT)',
        event_date: '2017-07-24',
        altman_outcome: 'TP', altman_first_flagged_year: 2014, altman_lead_years: 3.32,
        beneish_outcome: 'FN', beneish_first_flagged_year: null, beneish_lead_years: null,
      },
      'Cox & Kings': {
        role: 'case',
        event: 'Commercial paper payment default followed by insolvency proceedings',
        event_date: '2019-06-27',
        altman_outcome: 'TP', altman_first_flagged_year: 2016, altman_lead_years: 3.24,
        beneish_outcome: 'FN', beneish_first_flagged_year: null, beneish_lead_years: null,
      },
      'JSW Steel': {
        role: 'control',
        event: 'Continuous solvent steel manufacturing operations (primary control benchmark)',
        event_date: null,
        altman_outcome: 'FP', altman_first_flagged_year: 2017, altman_lead_years: null,
        beneish_outcome: 'TN', beneish_first_flagged_year: null, beneish_lead_years: null,
      },
      'Satyam Computer Services': {
        role: 'case',
        event: 'Documented model failure: Chairman disclosed accounting misstatements and overstated cash balances',
        event_date: '2009-01-07',
        altman_outcome: 'FN', altman_first_flagged_year: null, altman_lead_years: null,
        beneish_outcome: 'TP', beneish_first_flagged_year: 2007, beneish_lead_years: 1.77,
      },
    },
  },
  inclusive_elevated_and_gray: {
    contingency_table: {
      Altman: { TP: 4, FP: 1, FN: 1, TN: 0 },
      Beneish: { TP: 4, FP: 1, FN: 1, TN: 0 },
    },
    cases: {
      'Bhushan Steel': { altman_outcome: 'TP', altman_first_flagged_year: 2012, altman_lead_years: 5.32, beneish_outcome: 'TP', beneish_first_flagged_year: 2013, beneish_lead_years: 4.32 },
      'Kingfisher Airlines': { altman_outcome: 'TP', altman_first_flagged_year: 2006, altman_lead_years: 6.31, beneish_outcome: 'TP', beneish_first_flagged_year: 2007, beneish_lead_years: 5.31 },
      'Amtek Auto': { altman_outcome: 'TP', altman_first_flagged_year: 2014, altman_lead_years: 3.32, beneish_outcome: 'FN', beneish_first_flagged_year: null, beneish_lead_years: null },
      'Cox & Kings': { altman_outcome: 'TP', altman_first_flagged_year: 2016, altman_lead_years: 3.24, beneish_outcome: 'TP', beneish_first_flagged_year: 2018, beneish_lead_years: 1.24 },
      'JSW Steel': { altman_outcome: 'FP', altman_first_flagged_year: 2017, altman_lead_years: null, beneish_outcome: 'FP', beneish_first_flagged_year: 2022, beneish_lead_years: null },
      'Satyam Computer Services': { altman_outcome: 'FN', altman_first_flagged_year: null, altman_lead_years: null, beneish_outcome: 'TP', beneish_first_flagged_year: 2007, beneish_lead_years: 1.77 },
    },
  },
}

function formatOutcome(c, prefix, isControl) {
  if (!c) return '—'
  const outcome = c[`${prefix}_outcome`]
  const yr = c[`${prefix}_first_flagged_year`]
  const lead = c[`${prefix}_lead_years`]
  if (isControl) {
    return outcome === 'FP' ? `Flagged (FP, FY${yr})` : 'Clean (TN)'
  }
  if (outcome === 'FN') return 'Missed (FN)'
  if (yr && lead != null) return `FY${yr} (${Number(lead).toFixed(2)} yrs)`
  return outcome || '—'
}

export default function CaseStudies() {
  const { data: companies } = useCompanies()
  const { data: liveBacktest } = useBacktest()
  const bt = liveBacktest || FALLBACK_BACKTEST

  const hCt = bt.headline_elevated_only?.contingency_table || FALLBACK_BACKTEST.headline_elevated_only.contingency_table
  const gCt = bt.inclusive_elevated_and_gray?.contingency_table || FALLBACK_BACKTEST.inclusive_elevated_and_gray.contingency_table
  const hCases = bt.headline_elevated_only?.cases || FALLBACK_BACKTEST.headline_elevated_only.cases
  const gCases = bt.inclusive_elevated_and_gray?.cases || FALLBACK_BACKTEST.inclusive_elevated_and_gray.cases
  const spans = bt.company_year_spans || {}

  const dualContingency = {
    headline: [
      { model: 'Altman Z-Score (1968)', ...hCt.Altman, criteria: 'Z < 1.81 (Elevated / Distress Only)' },
      { model: 'Beneish M-Score (1999 CF-TATA)', ...hCt.Beneish, criteria: 'M > -1.78 (Elevated Probability Only)' },
    ],
    inclusive: [
      { model: 'Altman Z-Score (1968)', ...gCt.Altman, criteria: 'Z ≤ 2.99 (Elevated + Gray Zone)' },
      { model: 'Beneish M-Score (1999 CF-TATA)', ...gCt.Beneish, criteria: 'M ≥ -2.22 (Elevated + Gray Zone)' },
    ],
  }

  const caseNames = Object.keys(hCases)

  const getCompanyId = (name) => {
    const c = (companies || []).find(item => item.name.toLowerCase().includes(name.toLowerCase()))
    return c ? c.id : null
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="border-b border-[var(--ledger-rule-dark)] pb-4">
        <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
          Empirical Validation // Working Paper Section E: Retrospective Backtest
        </div>
        <h1 className="text-3xl font-serif font-bold text-[var(--ink)] mt-1">
          Ground-Truth Case Studies & Backtest Audit
        </h1>
        <p className="text-xs font-mono text-[var(--ink-muted)] mt-1 max-w-3xl">
          Veritas screens known historical corporate insolvencies, a solvent control benchmark (JSW Steel), and a documented model failure (Satyam Computer Services).
        </p>
      </div>

      {/* Dual Contingency Tables */}
      <section className="space-y-4">
        <div>
          <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
            Retrospective Backtest Results // Dual Contingency Tables (N = {caseNames.length})
          </h2>
          <div className="text-[11px] font-mono text-[var(--ink-muted)]">
            Reporting policy: Raw contingency counts ONLY (TP / FP / FN / TN). Precision, recall, and F1 calculations are intentionally omitted to avoid misleading percentage claims on small samples.
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Table A: Headline (Elevated Only) */}
          <div className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-hidden">
            <div className="px-4 py-2.5 bg-[var(--paper-subtle)] border-b border-[var(--ledger-rule-dark)]">
              <div className="font-mono text-xs font-bold text-[var(--ink)] uppercase">
                Definition 1: Headline (Elevated Only)
              </div>
              <div className="text-[10px] font-mono text-[var(--ink-muted)]">
                Altman Z &lt; 1.81 • Beneish M &gt; -1.78
              </div>
            </div>
            <table className="ledger-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th style={{ textAlign: 'center' }}>TP</th>
                  <th style={{ textAlign: 'center' }}>FP</th>
                  <th style={{ textAlign: 'center' }}>FN</th>
                  <th style={{ textAlign: 'center' }}>TN</th>
                </tr>
              </thead>
              <tbody>
                {dualContingency.headline.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <div className="font-serif font-bold text-xs">{r.model}</div>
                      <div className="text-[10px] text-[var(--ink-muted)]">{r.criteria}</div>
                    </td>
                    <td style={{ textAlign: 'center' }} className="font-bold text-[var(--verdigris)]">{r.TP}</td>
                    <td style={{ textAlign: 'center' }} className="font-bold text-[var(--ochre)]">{r.FP}</td>
                    <td style={{ textAlign: 'center' }} className="font-bold text-[var(--oxblood)]">{r.FN}</td>
                    <td style={{ textAlign: 'center' }} className="text-[var(--ink-muted)]">{r.TN}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Table B: Inclusive (Elevated + Gray) */}
          <div className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-hidden">
            <div className="px-4 py-2.5 bg-[var(--paper-subtle)] border-b border-[var(--ledger-rule-dark)]">
              <div className="font-mono text-xs font-bold text-[var(--ink)] uppercase">
                Definition 2: Inclusive (Elevated + Gray)
              </div>
              <div className="text-[10px] font-mono text-[var(--ink-muted)]">
                Altman Z ≤ 2.99 • Beneish M ≥ -2.22
              </div>
            </div>
            <table className="ledger-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th style={{ textAlign: 'center' }}>TP</th>
                  <th style={{ textAlign: 'center' }}>FP</th>
                  <th style={{ textAlign: 'center' }}>FN</th>
                  <th style={{ textAlign: 'center' }}>TN</th>
                </tr>
              </thead>
              <tbody>
                {dualContingency.inclusive.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <div className="font-serif font-bold text-xs">{r.model}</div>
                      <div className="text-[10px] text-[var(--ink-muted)]">{r.criteria}</div>
                    </td>
                    <td style={{ textAlign: 'center' }} className="font-bold text-[var(--verdigris)]">{r.TP}</td>
                    <td style={{ textAlign: 'center' }} className="font-bold text-[var(--ochre)]">{r.FP}</td>
                    <td style={{ textAlign: 'center' }} className="font-bold text-[var(--oxblood)]">{r.FN}</td>
                    <td style={{ textAlign: 'center' }} className="text-[var(--ink-muted)]">{r.TN}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Case-by-Case Lead Time Table */}
      <section className="space-y-3">
        <div>
          <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
            Case-by-Case Flag Analysis & Detection Lead Time
          </h2>
          <div className="text-[11px] font-mono text-[var(--ink-muted)]">
            Lead years measured from first pre-event statement period-end date to documented ground-truth event date (bounded by earliest data year available).
          </div>
        </div>

        <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto">
          <table className="ledger-table">
            <thead>
              <tr>
                <th style={{ width: '22%' }}>Case / Entity</th>
                <th style={{ width: '29%' }}>Event Description</th>
                <th style={{ width: '12%' }}>Event Date</th>
                <th style={{ width: '18%' }}>Altman Lead Time (El / Gray)</th>
                <th style={{ width: '19%' }}>Beneish Lead Time (El / Gray)</th>
              </tr>
            </thead>
            <tbody>
              {caseNames.map((name, i) => {
                const hc = hCases[name]
                const gc = gCases[name]
                const compId = getCompanyId(name)
                const isFailure = name.includes('Satyam')
                const isControl = hc.role === 'control'
                const span = spans[name]

                return (
                  <tr key={i} className={isFailure ? 'bg-[#FAF3E8]' : ''}>
                    <td>
                      {compId ? (
                        <Link to={`/company/${compId}`} className="font-serif font-bold text-xs text-[var(--ink)] hover:underline block">
                          {name}
                        </Link>
                      ) : (
                        <span className="font-serif font-bold text-xs text-[var(--ink)]">{name}</span>
                      )}
                      <div className="flex flex-wrap items-center gap-1 mt-0.5">
                        <span className={`stamp-chip ${isControl ? 'stamp-neutral' : 'stamp-oxblood'} text-[9px] py-0`}>
                          {isControl ? 'Control' : isFailure ? 'Failure Case' : 'Distress Case'}
                        </span>
                        {span && (
                          <span className="text-[10px] font-mono text-[var(--ink-muted)]">
                            FY{span.first_fiscal_year}–{span.last_fiscal_year}
                          </span>
                        )}
                      </div>
                    </td>
                    <td>
                      <div className="text-xs text-[var(--ink)] font-serif">{hc.event || 'Continuous solvent operations'}</div>
                    </td>
                    <td className="font-mono text-xs font-semibold">
                      {hc.event_date || 'N/A (Control)'}
                    </td>
                    <td className="font-mono text-xs">
                      <div><span className="text-[var(--ink-muted)]">El:</span> <strong>{formatOutcome(hc, 'altman', isControl)}</strong></div>
                      <div><span className="text-[var(--ink-muted)]">Gr:</span> <strong>{formatOutcome(gc, 'altman', isControl)}</strong></div>
                    </td>
                    <td className="font-mono text-xs">
                      <div><span className="text-[var(--ink-muted)]">El:</span> <strong>{formatOutcome(hc, 'beneish', isControl)}</strong></div>
                      <div><span className="text-[var(--ink-muted)]">Gr:</span> <strong>{formatOutcome(gc, 'beneish', isControl)}</strong></div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Explanatory Working Paper Notes & Honesty Limitations */}
      <section className="p-5 bg-[var(--paper-card)] border border-[var(--ledger-rule)] space-y-3 text-xs font-mono text-[var(--ink-muted)] leading-relaxed">
        <div className="text-[11px] font-bold uppercase tracking-wider text-[var(--ink)]">
          Audit Notes & Methodological Backtest Limitations:
        </div>
        <div>
          • <strong>JSW Steel Control Benchmark (Altman FP = 1; Beneish Elevated TN = 1 / Gray FP = 1):</strong> In FY2017 (Altman Z = 1.76) and FY2020 (Altman Z = 1.41), cyclical steel leverage triggered Altman distress flags despite continuous solvency. Under the published Beneish indices + cash-flow TATA variant, JSW Steel never crossed the elevated cutoff (M &gt; -1.78, yielding TN = 1 under Definition 1), crossing only into the Gray Zone once (FY2022 M = -2.12, yielding FP = 1 under Definition 2).
        </div>
        <div>
          • <strong>Satyam Computer Services vs. Operational Solvency Cases:</strong> Satyam illustrates Altman FN = 1 because fabricated cash inflated working capital (Z &gt; 9.0), whereas Beneish flagged Satyam in FY2007 (M = -1.61 Elevated) because reported earnings outpaced operating cash flow. Conversely, Amtek Auto and Cox &amp; Kings experienced acute debt-solvency distress flagged by Altman Z without crossing the elevated Beneish earnings-manipulation cutoff (Beneish FN = 2 under Definition 1; Cox &amp; Kings reaches Gray M = -2.20 in FY2018 under Definition 2).
        </div>
        <div>
          • <strong>Bounded Lead Times (First Available Data Year):</strong> Lead times measure only from each entity&apos;s earliest ingested fiscal year rather than the true onset of distress. All four pre-event Altman hits (Bhushan Steel FY2012, Kingfisher Airlines FY2006, Amtek Auto FY2014, Cox &amp; Kings FY2016) were already flagged in their first available year, and all three Headline Beneish hits (Bhushan Steel FY2013, Kingfisher Airlines FY2007, Satyam FY2007) were flagged in their very first computable comparative year.
        </div>
        <div>
          • <strong>Any-Flagged-Year Asymmetry:</strong> Counting any pre-event flagged year as a hit (TP) for distress cases while counting any flagged year across the entire horizon as a false positive (FP) for the healthy control favours detection sensitivity over specificity on multi-year series.
        </div>
      </section>
    </div>
  )
}
