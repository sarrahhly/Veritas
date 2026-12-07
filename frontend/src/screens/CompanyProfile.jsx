import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useCompany, useScores } from '../hooks/useApi'
import ScoreChip from '../components/ScoreChip'
import SectorPercentileBar from '../components/SectorPercentileBar'

export default function CompanyProfile() {
  const { id } = useParams()
  const { data: company, loading: cLoad, error: cErr } = useCompany(id)
  const { data: scores, loading: sLoad } = useScores(id)

  const yearsData = company?.company_years || company?.years || []
  // Collect available fiscal years sorted descending
  const years = [...new Set(yearsData.map(y => y.fiscal_year))].sort((a, b) => b - a)
  // Default to latest comparable (non-post-acquisition, non-structural-break) fiscal year, matching Landing
  const comparableYears = years.filter(y => {
    const yrObj = yearsData.find(item => item.fiscal_year === y)
    const fl = (yrObj?.flags || '').toLowerCase()
    return !fl.includes('post-acquisition') && !fl.includes('structural break') && !fl.includes('structural-break')
  })
  const defaultYear = comparableYears[0] || years[0]
  const [selectedYear, setSelectedYear] = useState(null)
  const fy = selectedYear || defaultYear

  if (cLoad) return <div className="p-12 text-[var(--ink-muted)] font-mono text-xs">Loading company working paper...</div>
  if (cErr) return <div className="p-12 text-[var(--oxblood)] font-mono text-xs">Error: {cErr}</div>
  if (!company) return null

  // Find scores for selected year
  const altmanScore = (scores || []).find(s => (s.model === 'altman' || s.model_name === 'altman_z') && s.fiscal_year === fy)
  const beneishScore = (scores || []).find(s => (s.model === 'beneish' || s.model_name === 'beneish_m') && s.fiscal_year === fy)

  // Find current year record for flags
  const currentYearRecord = yearsData.find(y => y.fiscal_year === fy)
  const yearFlags = currentYearRecord?.flags || ''

  // Case study events
  const events = (company.case_studies || []).filter(cs => cs.company_id === company.id)
  const isPeerOnly = company.role === 'peer_only'

  return (
    <div className="space-y-6">
      {/* Header Dossier Bar */}
      <div className="border-b border-[var(--ledger-rule-dark)] pb-6 flex flex-col md:flex-row md:items-baseline md:justify-between gap-4">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)] flex items-center gap-2">
            <span>Dossier Reference #{company.id.toString().padStart(4, '0')}</span>
            {isPeerOnly && (
              <span className="stamp-chip stamp-neutral text-[9px] py-0">Peer Only</span>
            )}
            {company.sector === 'nbfc' && (
              <span className="stamp-chip stamp-incompat text-[9px] py-0">NBFC / Bank</span>
            )}
          </div>
          <h1 className="text-3xl md:text-4xl font-serif font-bold text-[var(--ink)] tracking-tight mt-1">
            {company.name}
          </h1>
          <div className="flex flex-wrap items-center gap-2 text-xs font-mono text-[var(--ink-muted)] mt-2">
            {company.ticker && (
              <span className="font-semibold text-[var(--ink)] bg-[var(--paper-subtle)] px-2 py-0.5 border border-[var(--ledger-rule)]">
                {company.ticker}
              </span>
            )}
            <span className="capitalize">Sector: {company.sector}</span>
            <span>•</span>
            <span className="capitalize">Reporting: {company.consolidated_or_standalone || 'Standalone'}</span>
          </div>
        </div>

        {/* Fiscal Year Switcher */}
        <div className="flex flex-col sm:items-end gap-1">
          <label htmlFor="profile-fy-select" className="text-[11px] font-mono uppercase tracking-wider text-[var(--ink-muted)] font-semibold">
            Select Statement Year
          </label>
          <select
            id="profile-fy-select"
            aria-label="Select Statement Year"
            value={fy || ''}
            onChange={e => setSelectedYear(Number(e.target.value))}
            className="px-3 py-1.5 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] text-sm font-mono text-[var(--ink)] outline-none focus:border-[var(--ink)]"
          >
            {years.map(y => {
              const yrObj = yearsData.find(item => item.fiscal_year === y)
              const hasFlag = yrObj?.flags && (yrObj.flags.includes('post-acquisition') || yrObj.flags.includes('insolvency'))
              return (
                <option key={y} value={y}>
                  FY {y} {hasFlag ? '(! flagged)' : ''}
                </option>
              )
            })}
          </select>
        </div>
      </div>

      {/* Flagged Year Notice (e.g., Post-Acquisition / Structural Break) */}
      {yearFlags && (
        <div className="p-3 bg-[var(--paper-subtle)] border-l-4 border-[var(--ochre)] text-xs font-mono text-[var(--ink)]">
          <span className="font-bold text-[var(--ochre)] uppercase tracking-wider mr-2">Notice on FY {fy}:</span>
          <span>{yearFlags}. (This period reflects non-comparable structural operations).</span>
        </div>
      )}

      {/* NBFC / Bank Inapplicability Notice */}
      {(company.sector === 'nbfc' || company.sector === 'bank' || company.name?.includes('Dewan Housing')) && (
        <div className="p-3 bg-[var(--paper-subtle)] border-l-4 border-[var(--oxblood)] text-xs font-mono text-[var(--ink)]">
          <span className="font-bold text-[var(--oxblood)] uppercase tracking-wider mr-2">Inapplicable Model Notice:</span>
          <span>Altman Z-Score is inapplicable to banks/NBFCs (FR-7, FR-8). Data pending.</span>
        </div>
      )}

      {/* Case Study Event Banner */}
      {events.length > 0 && (
        <div className="p-4 bg-[var(--paper-card)] border border-[var(--ledger-rule)]">
          <div className="text-xs font-mono uppercase tracking-wider text-[var(--oxblood)] font-bold mb-1 flex items-center justify-between">
            <span>Historical Ground-Truth Event</span>
            {events[0].verified && events[0].source_name && events[0].source_url && (
              <a
                href={events[0].source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="stamp-chip stamp-neutral text-[9px] underline"
              >
                {events[0].source_name}
              </a>
            )}
          </div>
          <div className="text-sm font-serif text-[var(--ink)]">
            {events[0].event_description || events[0].description}
          </div>
          {events[0].event_date && (
            <div className="text-xs font-mono text-[var(--ink-muted)] mt-1">
              Event Date of Record: <span className="font-semibold text-[var(--ink)]">{events[0].event_date}</span>
            </div>
          )}
        </div>
      )}

      {/* Score Cards (Unmerged Dual Model Evaluation) */}
      <div>
        <div className="text-xs font-mono uppercase tracking-wider text-[var(--ink-muted)] font-semibold mb-2 flex items-center justify-between">
          <span>Dual Model Screening (FY {fy})</span>
          <span className="text-[11px] font-normal text-[var(--ink-faint)]">Scores evaluated independently — never combined</span>
        </div>
        {sLoad ? (
          <p className="text-[var(--ink-muted)] font-mono text-xs">Computing statement metrics…</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <ScoreChip model="altman" result={altmanScore} label="Altman Z-Score (1968)" />
            <ScoreChip model="beneish" result={beneishScore} label="Beneish M-Score (1999)" />
          </div>
        )}
      </div>

      {/* Sector Percentile Ranking */}
      <div className="ledger-card p-5 border border-[var(--ledger-rule)] bg-[var(--paper-card)] space-y-4">
        <div className="text-xs font-mono uppercase tracking-wider text-[var(--ink-muted)] font-semibold border-b border-[var(--ledger-rule)] pb-2 flex justify-between">
          <span>Cross-Sectional Sector Distribution</span>
          <span className="text-[11px] font-normal">FY {fy} Cohort</span>
        </div>
        <SectorPercentileBar
          percentile={altmanScore?.sector_percentile}
          cohortSize={altmanScore?.cohort_size || altmanScore?.sector_cohort_size}
          model="altman"
        />
        <SectorPercentileBar
          percentile={beneishScore?.sector_percentile}
          cohortSize={beneishScore?.cohort_size || beneishScore?.sector_cohort_size}
          model="beneish"
        />
      </div>

      {/* Navigation to Detailed Working Papers */}
      <div className="pt-4 border-t border-[var(--ledger-rule-dark)] flex flex-wrap items-center gap-3">
        {fy && (
          <Link
            to={`/company/${id}/ratios/${fy}`}
            className="px-4 py-2 border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] text-xs font-mono text-[var(--ink)] hover:bg-[var(--paper-subtle)] transition-colors"
          >
            Ratio Breakdown (FY {fy}) →
          </Link>
        )}
        <Link
          to={`/company/${id}/history`}
          className="px-4 py-2 border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] text-xs font-mono text-[var(--ink)] hover:bg-[var(--paper-subtle)] transition-colors"
        >
          Time-Travel History (3D & Table) →
        </Link>
        {company.sector && fy && (
          <Link
            to={`/sector/${encodeURIComponent(company.sector)}/${fy}`}
            className="px-4 py-2 border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] text-xs font-mono text-[var(--ink)] hover:bg-[var(--paper-subtle)] transition-colors"
          >
            Sector Comparison (3D & Table) →
          </Link>
        )}
        <a
          href={`/api/companies/${id}/pdf`}
          target="_blank"
          rel="noopener noreferrer"
          className="px-4 py-2 bg-[var(--ink)] text-[var(--paper)] text-xs font-mono font-medium hover:opacity-90 ml-auto flex items-center gap-2"
        >
          <span>Download Audit Dossier (PDF)</span>
          <span>↓</span>
        </a>
      </div>
    </div>
  )
}
