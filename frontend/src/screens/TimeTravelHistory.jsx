import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useCompany, useScores } from '../hooks/useApi'
import { useBeginnerMode } from '../hooks/useBeginnerMode'
import HistoryChart from '../components/HistoryChart'
import RiskTerrain3D from '../components/RiskTerrain3D'
import BeginnerTechnicalToggle from '../components/BeginnerTechnicalToggle'
import { ZONE_CLASS, ZONE_LABEL, ZONE_GLYPH } from '../constants'

export default function TimeTravelHistory() {
  const { id } = useParams()
  const { data: company, loading: cLoad } = useCompany(id)
  const { data: scores, loading: sLoad } = useScores(id)
  const { beginner, toggle } = useBeginnerMode()
  const [activeTab, setActiveTab] = useState('3d') // '3d' or '2d'

  const yearsData = company?.company_years || company?.years || []
  const years = [...new Set((scores || []).map(s => s.fiscal_year).filter(Boolean))].sort((a, b) => a - b)

  const altmanHistory = years.map(fy => {
    const s = (scores || []).find(sc => (sc.model === 'altman' || sc.model_name === 'altman_z') && sc.fiscal_year === fy)
    return { fiscal_year: fy, score: s?.score ?? null, zone: s?.zone, data_quality: s?.data_quality }
  })

  const beneishHistory = years.map(fy => {
    const s = (scores || []).find(sc => (sc.model === 'beneish' || sc.model_name === 'beneish_m') && sc.fiscal_year === fy)
    return { fiscal_year: fy, score: s?.score ?? null, zone: s?.zone, data_quality: s?.data_quality }
  })

  // Full history for 3D terrain and table
  const combinedHistory = years.map(fy => {
    const az = (scores || []).find(sc => (sc.model === 'altman' || sc.model_name === 'altman_z') && sc.fiscal_year === fy)
    const bm = (scores || []).find(sc => (sc.model === 'beneish' || sc.model_name === 'beneish_m') && sc.fiscal_year === fy)
    const yrRec = yearsData.find(y => y.fiscal_year === fy)
    return {
      fiscal_year: fy,
      altman_score: az?.score ?? null,
      altman_zone: az?.zone ?? null,
      beneish_score: bm?.score ?? null,
      beneish_zone: bm?.zone ?? null,
      sector_percentile: az?.sector_percentile ?? bm?.sector_percentile ?? null,
      data_quality: az?.data_quality || bm?.data_quality || 'high_quality',
      flags: yrRec?.flags || '',
    }
  })

  const events = company?.case_studies || []

  if (cLoad || sLoad) return <div className="p-12 text-[var(--ink-muted)] font-mono text-xs">Loading historical timeline…</div>

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="border-b border-[var(--ledger-rule-dark)] pb-4 flex flex-col md:flex-row md:items-baseline md:justify-between gap-4">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
            <Link to={`/company/${id}`} className="hover:underline text-[var(--ink)] font-bold">
              {company?.name || `Entity #${id}`}
            </Link>
            {' '}// Working Paper Section C: Multi-Year Trajectory
          </div>
          <h1 className="text-3xl font-serif font-bold text-[var(--ink)] mt-1">
            Time-Travel History & Trajectory
          </h1>
          <p className="text-xs font-mono text-[var(--ink-muted)] mt-1">
            Chronological multi-period evaluation across reporting cycles and corporate events.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="inline-flex border border-[var(--ledger-rule-dark)] bg-[var(--paper-subtle)] text-xs font-mono">
            <button
              onClick={() => setActiveTab('3d')}
              className={`px-3 py-1.5 transition-colors ${activeTab === '3d'
                ? 'bg-[var(--ink)] text-[var(--paper)] font-bold'
                : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
                }`}
            >
              3D Risk Surface
            </button>
            <button
              onClick={() => setActiveTab('2d')}
              className={`px-3 py-1.5 transition-colors border-l border-[var(--ledger-rule-dark)] ${activeTab === '2d'
                ? 'bg-[var(--ink)] text-[var(--paper)] font-bold'
                : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
                }`}
            >
              2D Trend Charts
            </button>
          </div>
          <BeginnerTechnicalToggle beginner={beginner} onToggle={toggle} />
        </div>
      </div>

      {/* 3D Risk Terrain View with Mandatory Equivalent Table */}
      {activeTab === '3d' && (
        <div className="space-y-4">
          <RiskTerrain3D companyName={company?.name || 'Company'} history={combinedHistory} />
        </div>
      )}

      {/* 2D History Charts */}
      {activeTab === '2d' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="border border-[var(--ledger-rule)] bg-[var(--paper-card)] p-4">
            <h3 className="font-mono text-xs uppercase tracking-wider text-[var(--ink)] font-bold mb-3">
              Altman Z-Score Timeline
            </h3>
            <HistoryChart data={altmanHistory} model="altman" label="Altman Z-Score over time" />
          </div>
          <div className="border border-[var(--ledger-rule)] bg-[var(--paper-card)] p-4">
            <h3 className="font-mono text-xs uppercase tracking-wider text-[var(--ink)] font-bold mb-3">
              Beneish M-Score Timeline
            </h3>
            <HistoryChart data={beneishHistory} model="beneish" label="Beneish M-Score over time" />
          </div>
        </div>
      )}

      {/* Chronological Year Event Table */}
      <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto">
        <div className="px-5 py-2.5 bg-[var(--paper-subtle)] border-b border-[var(--ledger-rule-dark)] flex justify-between items-center">
            <span className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
              Chronological Scoring Ledger
            </span>
            <span className="text-[11px] font-mono text-[var(--ink-muted)]">
              Complete Fiscal Statement Records ({years.length} years)
            </span>
          </div>
          <table className="ledger-table">
            <thead>
              <tr>
                <th style={{ width: '24%' }}>Fiscal Period</th>
                <th style={{ width: '18%', textAlign: 'right' }}>Altman Z-Score</th>
                <th style={{ width: '20%', textAlign: 'center' }}>Altman Zone</th>
                <th style={{ width: '18%', textAlign: 'right' }}>Beneish M-Score</th>
                <th style={{ width: '20%', textAlign: 'center' }}>Beneish Zone</th>
              </tr>
            </thead>
            <tbody>
              {years.map(fy => {
                const az = altmanHistory.find(h => h.fiscal_year === fy)
                const bm = beneishHistory.find(h => h.fiscal_year === fy)
                const event = events.find(e => String(e.event_date || '').startsWith(String(fy)))
                const yrRec = yearsData.find(y => y.fiscal_year === fy)
                const isFlagged = yrRec?.flags && (yrRec.flags.includes('post-acquisition') || yrRec.flags.includes('insolvency'))

                return (
                  <tr
                    key={fy}
                    className={event ? 'bg-[#F7F2E6]' : ''}
                  >
                    <td>
                      <Link
                        to={`/company/${id}/ratios/${fy}`}
                        className="font-mono font-bold text-xs text-[var(--ink)] hover:underline block"
                      >
                        FY {fy} →
                      </Link>
                      {isFlagged && (
                        <div className="text-[10px] font-mono text-[var(--ochre)] font-semibold mt-0.5">
                          Notice: {yrRec.flags}
                        </div>
                      )}
                      {event && (
                        <div className="text-[10px] font-mono text-[var(--oxblood)] font-bold mt-0.5">
                          Historical Event: {event.event_description || 'Ground-truth default event'}
                        </div>
                      )}
                    </td>
                    <td style={{ textAlign: 'right' }} className="font-mono text-xs font-bold tabular-nums text-[var(--ink)]">
                      {az?.score != null ? az.score.toFixed(2) : '—'}
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      {az?.zone ? (
                        <span className={ZONE_CLASS[az.zone] || 'stamp-chip stamp-neutral'}>
                          <span>{ZONE_GLYPH[az.zone]}</span>
                          <span>{ZONE_LABEL[az.zone]}</span>
                        </span>
                      ) : (
                        <span className="stamp-chip stamp-neutral">—</span>
                      )}
                    </td>
                    <td style={{ textAlign: 'right' }} className="font-mono text-xs font-bold tabular-nums text-[var(--ink)]">
                      {bm?.score != null ? bm.score.toFixed(2) : '—'}
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      {bm?.zone ? (
                        <span className={ZONE_CLASS[bm.zone] || 'stamp-chip stamp-neutral'}>
                          <span>{ZONE_GLYPH[bm.zone]}</span>
                          <span>{ZONE_LABEL[bm.zone]}</span>
                        </span>
                      ) : (
                        <span className="stamp-chip stamp-neutral">—</span>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        {/* Back button */}
        <div className="pt-2">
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
