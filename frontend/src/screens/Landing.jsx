import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useCompanies } from '../hooks/useApi'
import { ZONE_CLASS, ZONE_LABEL, ZONE_GLYPH, DQ_CLASS, DQ_LABEL } from '../constants'

function getComparableScore(scores, modelName) {
  if (!scores || scores.length === 0) return null
  const filtered = scores.filter(s => {
    const isModel = s.model === modelName || s.model_name === `${modelName}_${modelName === 'altman' ? 'z' : 'm'}` || s.model_name === modelName
    if (!isModel) return false
    const flags = (s.flags || '').toLowerCase()
    // Exclude post-acquisition and structural breaks from headline index comparison
    if (flags.includes('post-acquisition') || flags.includes('structural break') || flags.includes('structural-break')) {
      return false
    }
    return true
  })
  if (filtered.length === 0) {
    // Fallback to any score if none remain
    const modelOnly = scores.filter(s => s.model === modelName || s.model_name === `${modelName}_${modelName === 'altman' ? 'z' : 'm'}` || s.model_name === modelName)
    return modelOnly.sort((a, b) => (b.fiscal_year || 0) - (a.fiscal_year || 0))[0] || null
  }
  return filtered.sort((a, b) => (b.fiscal_year || 0) - (a.fiscal_year || 0))[0]
}

export default function Landing() {
  const { data: companies, loading, error } = useCompanies()
  const [searchTerm, setSearchTerm] = useState('')
  const navigate = useNavigate()

  const q = searchTerm.trim().toLowerCase()
  const filteredCompanies = (companies || []).filter(c =>
    c.name.toLowerCase().includes(q) ||
    (c.ticker || '').toLowerCase().includes(q) ||
    (c.sector || '').toLowerCase().includes(q)
  )

  return (
    <div className="space-y-8">
      {/* Worksheet Header Box */}
      <section className="border-b border-[var(--ledger-rule-dark)] pb-6">
        <div className="flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-2">
          <div>
            <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
              Form AGY-VERITAS-2026 // Working Paper Index
            </div>
            <h1 className="text-3xl sm:text-4xl font-serif font-bold tracking-tight text-[var(--ink)] mt-1">
              Indian Listed Company Financial Screening
            </h1>
          </div>
          <div className="text-xs font-mono text-[var(--ink-muted)] sm:text-right">
            <div>Models: Altman (1968) • Beneish (1999)</div>
            <div className="font-semibold text-[var(--ink)]">Signals, Never Verdicts</div>
          </div>
        </div>

        {/* Lead Search Bar */}
        <div className="mt-6 flex gap-2">
          <div className="relative flex-1">
            <input
              type="text"
              value={searchTerm}
              onChange={e => setSearchTerm(e.target.value)}
              placeholder="Search companies by name, ticker, or sector (e.g. Bhushan, TATASTEEL, manufacturing)..."
              className="w-full px-4 py-2.5 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] font-mono text-sm text-[var(--ink)] placeholder:text-[var(--ink-faint)] outline-none focus:border-[var(--ink)]"
            />
            {searchTerm && (
              <button
                onClick={() => setSearchTerm('')}
                className="absolute right-3 top-2.5 text-xs font-mono text-[var(--ink-muted)] hover:text-[var(--ink)]"
              >
                Clear
              </button>
            )}
          </div>
          <button
            onClick={() => navigate('/companies')}
            className="px-4 py-2.5 bg-[var(--ink)] text-[var(--paper)] text-xs font-mono font-medium hover:opacity-90"
          >
            All Companies →
          </button>
        </div>
      </section>

      {/* The Three Questions The Tool Answers */}
      <section className="p-5 bg-[var(--paper-card)] border border-[var(--ledger-rule)]">
        <div className="text-xs font-mono uppercase tracking-widest text-[var(--ink-muted)] font-semibold mb-3">
          Methodology Scope // Three Analytical Questions
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
          <div className="border-l-2 border-[var(--oxblood)] pl-3">
            <div className="font-mono text-xs font-bold text-[var(--oxblood)] uppercase mb-1">
              1. Solvency Strain
            </div>
            <div className="font-serif font-bold text-base text-[var(--ink)] mb-1">
              Altman Z-Score (1968)
            </div>
            <p className="text-xs text-[var(--ink-muted)] leading-relaxed">
              Screens working capital, retained earnings, operating earnings, leverage, and asset turnover. Highlights acute balance sheet fragility below 1.81.
            </p>
          </div>

          <div className="border-l-2 border-[var(--ochre)] pl-3">
            <div className="font-mono text-xs font-bold text-[var(--ochre)] uppercase mb-1">
              2. Reporting Distortion
            </div>
            <div className="font-serif font-bold text-base text-[var(--ink)] mb-1">
              Beneish M-Score (1999)
            </div>
            <p className="text-xs text-[var(--ink-muted)] leading-relaxed">
              Screens 8 index ratios tracking uncollected receivables, gross margin decay, asset quality, depreciation rates, and total accruals above -1.78.
            </p>
          </div>

          <div className="border-l-2 border-[var(--verdigris)] pl-3">
            <div className="font-mono text-xs font-bold text-[var(--verdigris)] uppercase mb-1">
              3. Cross-Sectional Ranking
            </div>
            <div className="font-serif font-bold text-base text-[var(--ink)] mb-1">
              Peer-Cohort Percentiles
            </div>
            <p className="text-xs text-[var(--ink-muted)] leading-relaxed">
              Evaluates target scores relative to all active firms in the same sector cohort for the given fiscal period.
            </p>
          </div>
        </div>
      </section>

      {/* Ruled Index Table */}
      <section>
        <div className="flex items-baseline justify-between mb-3">
          <div>
            <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
              Screened Equities Index ({filteredCompanies.length} records)
            </h2>
            <div className="text-[11px] font-mono text-[var(--ink-muted)]">
              Showing latest comparable fiscal year (excluding post-acquisition and structural breaks).
            </div>
          </div>
          <Link to="/companies" className="text-xs font-mono text-[var(--ink-muted)] hover:text-[var(--ink)] underline">
            View full search table
          </Link>
        </div>

        {loading && <div className="p-8 text-center font-mono text-xs text-[var(--ink-muted)]">Loading company ledger...</div>}
        {error && <div className="p-8 text-center font-mono text-xs text-[var(--oxblood)]">Error loading records: {error}</div>}

        <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto">
          <table className="ledger-table">
            <thead>
              <tr>
                <th style={{ width: '28%' }}>Entity Name</th>
                <th style={{ width: '12%' }}>Sector</th>
                <th style={{ width: '12%' }}>Comparable FY</th>
                <th style={{ width: '18%' }}>Altman Z-Score</th>
                <th style={{ width: '18%' }}>Beneish M-Score</th>
                <th style={{ width: '12%', textAlign: 'right' }}>Dossier</th>
              </tr>
            </thead>
            <tbody>
              {filteredCompanies.map(c => {
                const alt = getComparableScore(c.score_results || c.scores, 'altman')
                const ben = getComparableScore(c.score_results || c.scores, 'beneish')
                const fy = alt?.fiscal_year || ben?.fiscal_year || '—'
                const isPeerOnly = c.role === 'peer_only'
                const isIncompat = alt?.status === 'incompatible_type' || alt?.data_quality === 'incompatible_type'

                return (
                  <tr key={c.id}>
                    <td>
                      <Link to={`/company/${c.id}`} className="font-serif font-bold text-[var(--ink)] hover:underline block">
                        {c.name}
                      </Link>
                      <div className="text-[11px] font-mono text-[var(--ink-muted)] flex items-center gap-1.5 mt-0.5">
                        {c.ticker && <span className="font-semibold text-[var(--ink)]">{c.ticker}</span>}
                        {isPeerOnly && (
                          <span className="stamp-chip stamp-neutral text-[9px] py-0">Peer Only</span>
                        )}
                        {isIncompat && (
                          <span className="stamp-chip stamp-incompat text-[9px] py-0">NBFC / Bank</span>
                        )}
                      </div>
                    </td>
                    <td className="capitalize font-mono text-xs text-[var(--ink-muted)]">
                      {c.sector}
                    </td>
                    <td className="font-mono text-xs font-semibold text-[var(--ink)]">
                      {fy !== '—' ? `FY ${fy}` : '—'}
                      {c.name === 'Bhushan Steel' && (
                        <div className="text-[10px] text-[var(--ink-faint)] font-normal">Pre-Takeover</div>
                      )}
                    </td>
                    <td>
                      {isIncompat ? (
                        <span className="stamp-chip stamp-incompat">
                          <span>⊘</span>
                          <span>Incompatible</span>
                        </span>
                      ) : alt && typeof alt.score === 'number' ? (
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-sm tabular-nums text-[var(--ink)]">
                            {alt.score.toFixed(2)}
                          </span>
                          <span className={ZONE_CLASS[alt.zone] || 'stamp-chip stamp-neutral'}>
                            <span>{ZONE_GLYPH[alt.zone]}</span>
                            <span>{ZONE_LABEL[alt.zone] || alt.zone}</span>
                          </span>
                        </div>
                      ) : (
                        <span className="stamp-chip stamp-neutral">
                          <span>—</span>
                          <span>Not Computable</span>
                        </span>
                      )}
                    </td>
                    <td>
                      {ben && typeof ben.score === 'number' ? (
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-sm tabular-nums text-[var(--ink)]">
                            {ben.score.toFixed(2)}
                          </span>
                          <span className={ZONE_CLASS[ben.zone] || 'stamp-chip stamp-neutral'}>
                            <span>{ZONE_GLYPH[ben.zone]}</span>
                            <span>{ZONE_LABEL[ben.zone] || ben.zone}</span>
                          </span>
                        </div>
                      ) : (
                        <span className="stamp-chip stamp-neutral">
                          <span>—</span>
                          <span>Not Computable</span>
                        </span>
                      )}
                    </td>
                    <td style={{ textAlign: 'right' }}>
                      <Link
                        to={`/company/${c.id}`}
                        className="px-2.5 py-1 text-xs font-mono border border-[var(--ledger-rule-dark)] bg-[var(--paper)] text-[var(--ink)] hover:bg-[var(--paper-subtle)] transition-colors inline-block"
                      >
                        Open Dossier →
                      </Link>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
