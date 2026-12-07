import { useParams, Link } from 'react-router-dom'
import { useCompany, useScores } from '../hooks/useApi'
import { useBeginnerMode } from '../hooks/useBeginnerMode'
import BeginnerTechnicalToggle from '../components/BeginnerTechnicalToggle'
import ExplanationPanel from '../components/ExplanationPanel'
import RatioTable from '../components/RatioTable'

export default function RatioBreakdown() {
  const { id, fy } = useParams()
  const { data: company } = useCompany(id)
  const { data: scores, loading } = useScores(id)
  const { beginner, toggle } = useBeginnerMode()

  const fyNum = Number(fy)
  const altman = (scores || []).find(s => (s.model === 'altman' || s.model_name === 'altman_z') && s.fiscal_year === fyNum)
  const beneish = (scores || []).find(s => (s.model === 'beneish' || s.model_name === 'beneish_m') && s.fiscal_year === fyNum)

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="border-b border-[var(--ledger-rule-dark)] pb-4 flex flex-col sm:flex-row sm:items-baseline sm:justify-between gap-4">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
            <Link to={`/company/${id}`} className="hover:underline text-[var(--ink)] font-bold">
              {company?.name || `Entity #${id}`}
            </Link>
            {' '}// Working Paper Section B: Ratio Decomposition
          </div>
          <h1 className="text-3xl font-serif font-bold text-[var(--ink)] mt-1">
            Ratio Breakdown — FY {fy}
          </h1>
        </div>
        <BeginnerTechnicalToggle beginner={beginner} onToggle={toggle} />
      </div>

      {loading && <p className="text-[var(--ink-muted)] font-mono text-xs">Loading line-item components…</p>}

      {/* Altman Section */}
      {altman && altman.score != null && (
        <section className="space-y-3">
          <div className="flex items-baseline justify-between border-b border-[var(--ledger-rule)] pb-1">
            <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
              Altman Z-Score (1968) // Z = {altman.score?.toFixed(2)}
            </h2>
            <span className="text-xs font-mono text-[var(--ink-muted)]">5 Working Capital & Profitability Ratios</span>
          </div>
          <ExplanationPanel explanation={altman.explanation} beginner={beginner} />
          <RatioTable rows={altman.ratio_table} label="Altman Z-Score Line-Item Components" />
        </section>
      )}

      {altman && altman.score == null && (
        <div className="p-4 bg-[var(--paper-subtle)] border border-[var(--ledger-rule)] text-xs font-mono text-[var(--ink)]">
          <span className="font-bold text-[var(--oxblood)] mr-2">[!] Altman Z-Score not computable for FY {fy}:</span>
          <span>{altman.warnings?.join(' ') || 'Missing statement line items.'}</span>
        </div>
      )}

      {/* Beneish Section */}
      {beneish && beneish.score != null && (
        <section className="space-y-3">
          <div className="flex items-baseline justify-between border-b border-[var(--ledger-rule)] pb-1">
            <h2 className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
              Beneish M-Score (1999) // M = {beneish.score?.toFixed(2)}
            </h2>
            <span className="text-xs font-mono text-[var(--ink-muted)]">8 Indices (Published DSRI–LVGI; Cash-Flow Variant TATA)</span>
          </div>
          <ExplanationPanel explanation={beneish.explanation} beginner={beginner} />
          <RatioTable rows={beneish.ratio_table} label="Beneish M-Score Line-Item Indices" />
        </section>
      )}

      {beneish && beneish.score == null && (
        <div className="p-4 bg-[var(--paper-subtle)] border border-[var(--ledger-rule)] text-xs font-mono text-[var(--ink)]">
          <span className="font-bold text-[var(--ochre)] mr-2">[!] Beneish M-Score not computable for FY {fy}:</span>
          <span>{beneish.warnings?.join(' ') || 'Requires complete prior year statement for ratio delta computation.'}</span>
        </div>
      )}

      {/* Back link */}
      <div className="pt-4 border-t border-[var(--ledger-rule-dark)]">
        <Link
          to={`/company/${id}`}
          className="px-4 py-2 border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] text-xs font-mono text-[var(--ink)] hover:bg-[var(--paper-subtle)] inline-block"
        >
          ← Return to Company Dossier
        </Link>
      </div>
    </div>
  )
}
