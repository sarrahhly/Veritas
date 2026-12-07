import { useParams, Link } from 'react-router-dom'
import { useCompanies } from '../hooks/useApi'
import { getScores } from '../api'
import { useState, useEffect } from 'react'
import PeerSpace3D from '../components/PeerSpace3D'
import { ZONE_CLASS, ZONE_LABEL, ZONE_GLYPH, DQ_CLASS, DQ_LABEL } from '../constants'

export default function SectorComparison() {
  const params = useParams()
  const { data: companies } = useCompanies()

  const availableSectors = [...new Set((companies || []).map(c => c.sector).filter(Boolean))]
  const [selectedSector, setSelectedSector] = useState(params.sector || 'manufacturing')
  const [selectedFy, setSelectedFy] = useState(params.fy ? Number(params.fy) : 2017)
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [sortBy, setSortBy] = useState('altman_pct')
  const [viewMode, setViewMode] = useState('3d') // '3d' or 'table'

  useEffect(() => {
    if (params.sector) setSelectedSector(params.sector)
    if (params.fy) setSelectedFy(Number(params.fy))
  }, [params.sector, params.fy])

  useEffect(() => {
    if (!companies || companies.length === 0) return
    const inSector = companies.filter(c =>
      (c.sector || '').toLowerCase() === (selectedSector || '').toLowerCase()
    )
    if (inSector.length === 0) {
      setRows([])
      setLoading(false)
      return
    }

    setLoading(true)
    Promise.all(inSector.map(async c => {
      const scores = await getScores(c.id).catch(() => [])
      const altman = scores.find(s => (s.model === 'altman' || s.model_name === 'altman_z') && s.fiscal_year === selectedFy)
      const beneish = scores.find(s => (s.model === 'beneish' || s.model_name === 'beneish_m') && s.fiscal_year === selectedFy)
      return { company: c, altman, beneish }
    })).then(r => {
      setRows(r)
      setLoading(false)
    })
  }, [companies, selectedSector, selectedFy])

  const sorted = [...rows].sort((a, b) => {
    if (sortBy === 'altman_pct') return (b.altman?.sector_percentile ?? -1) - (a.altman?.sector_percentile ?? -1)
    if (sortBy === 'beneish_pct') return (b.beneish?.sector_percentile ?? -1) - (a.beneish?.sector_percentile ?? -1)
    if (sortBy === 'altman_z') return (b.altman?.score ?? -99) - (a.altman?.score ?? -99)
    if (sortBy === 'beneish_m') return (b.beneish?.score ?? -99) - (a.beneish?.score ?? -99)
    return 0
  })

  const cohortSize = sorted.filter(r => r.altman?.score != null || r.beneish?.score != null).length

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="border-b border-[var(--ledger-rule-dark)] pb-4 flex flex-col md:flex-row md:items-baseline md:justify-between gap-4">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
            Sector Benchmark // Working Paper Section D
          </div>
          <h1 className="text-3xl font-serif font-bold text-[var(--ink)] mt-1 capitalize">
            {selectedSector} — FY {selectedFy}
          </h1>
          <p className="text-xs font-mono text-[var(--ink-muted)] mt-1">
            Same-year cross-sectional ranking across sector peer cohort ({cohortSize} evaluated entities).
          </p>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap items-center gap-2">
          <div>
            <label htmlFor="sector-select" className="block text-[10px] font-mono uppercase text-[var(--ink-muted)]">Sector</label>
            <select
              id="sector-select"
              aria-label="Sector"
              value={selectedSector}
              onChange={e => setSelectedSector(e.target.value)}
              className="px-3 py-1.5 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] text-xs font-mono capitalize outline-none"
            >
              {availableSectors.map(s => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="sector-fy-select" className="block text-[10px] font-mono uppercase text-[var(--ink-muted)]">Fiscal Year</label>
            <select
              id="sector-fy-select"
              aria-label="Fiscal Year"
              value={selectedFy}
              onChange={e => setSelectedFy(Number(e.target.value))}
              className="px-3 py-1.5 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] text-xs font-mono outline-none"
            >
              {[2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014, 2013, 2012, 2011, 2010, 2009, 2008, 2007].map(y => (
                <option key={y} value={y}>FY {y}</option>
              ))}
            </select>
          </div>
          <div className="self-end">
            <div className="inline-flex border border-[var(--ledger-rule-dark)] bg-[var(--paper-subtle)] text-xs font-mono">
              <button
                onClick={() => setViewMode('3d')}
                className={`px-3 py-1.5 transition-colors ${viewMode === '3d' ? 'bg-[var(--ink)] text-[var(--paper)] font-bold' : 'text-[var(--ink-muted)]'}`}
              >
                3D Scatter
              </button>
              <button
                onClick={() => setViewMode('table')}
                className={`px-3 py-1.5 transition-colors border-l border-[var(--ledger-rule-dark)] ${viewMode === 'table' ? 'bg-[var(--ink)] text-[var(--paper)] font-bold' : 'text-[var(--ink-muted)]'}`}
              >
                Ledger Table
              </button>
            </div>
          </div>
        </div>
      </div>

      {loading && <p className="text-[var(--ink-muted)] font-mono text-xs">Computing sector cohort percentiles…</p>}

      {/* 3D Scene */}
      {viewMode === '3d' && (
        <PeerSpace3D sectorName={selectedSector} fiscalYear={selectedFy} peerRows={sorted} />
      )}

      {/* Table view */}
      <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto">
        <div className="px-5 py-2.5 bg-[var(--paper-subtle)] border-b border-[var(--ledger-rule-dark)] flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
            Sector Peer Roster ({sorted.length} entities)
          </span>
          <div className="flex items-center gap-2 text-xs font-mono text-[var(--ink-muted)]">
            <label htmlFor="sector-sort-select">Sort By:</label>
            <select
              id="sector-sort-select"
              aria-label="Sort peers by"
              value={sortBy}
              onChange={e => setSortBy(e.target.value)}
              className="bg-transparent border border-[var(--ledger-rule)] text-[11px] px-1.5 py-0.5 outline-none"
            >
              <option value="altman_pct">Altman Risk %</option>
              <option value="beneish_pct">Beneish Risk %</option>
              <option value="altman_z">Altman Z Score</option>
              <option value="beneish_m">Beneish M Score</option>
            </select>
          </div>
        </div>

        <table className="ledger-table">
          <thead>
            <tr>
              <th style={{ width: '25%' }}>Entity Name</th>
              <th style={{ width: '15%', textAlign: 'right' }}>Altman Z</th>
              <th style={{ width: '18%', textAlign: 'center' }}>Z Percentile (Rank)</th>
              <th style={{ width: '15%', textAlign: 'right' }}>Beneish M</th>
              <th style={{ width: '18%', textAlign: 'center' }}>M Percentile (Rank)</th>
              <th style={{ width: '9%', textAlign: 'center' }}>Quality</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map(r => {
              const altCohort = r.altman?.cohort_size || r.altman?.sector_cohort_size || cohortSize
              const benCohort = r.beneish?.cohort_size || r.beneish?.sector_cohort_size || cohortSize
              return (
                <tr key={r.company.id}>
                  <td>
                    <Link to={`/company/${r.company.id}`} className="font-serif font-bold text-xs text-[var(--ink)] hover:underline block">
                      {r.company.name}
                    </Link>
                    {r.company.ticker && (
                      <span className="text-[10px] font-mono text-[var(--ink-muted)]">{r.company.ticker}</span>
                    )}
                  </td>
                  <td style={{ textAlign: 'right' }} className="font-mono text-xs font-bold tabular-nums text-[var(--ink)]">
                    {r.altman?.score != null ? r.altman.score.toFixed(2) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }} className="font-mono text-xs">
                    {r.altman?.sector_percentile != null ? (
                      <div>
                        <span className="font-bold tabular-nums">{r.altman.sector_percentile.toFixed(0)}th</span>
                        <div className="text-[10px] text-[var(--ink-muted)]">ranked among {altCohort}</div>
                      </div>
                    ) : '—'}
                  </td>
                  <td style={{ textAlign: 'right' }} className="font-mono text-xs font-bold tabular-nums text-[var(--ink)]">
                    {r.beneish?.score != null ? r.beneish.score.toFixed(2) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }} className="font-mono text-xs">
                    {r.beneish?.sector_percentile != null ? (
                      <div>
                        <span className="font-bold tabular-nums">{r.beneish.sector_percentile.toFixed(0)}th</span>
                        <div className="text-[10px] text-[var(--ink-muted)]">ranked among {benCohort}</div>
                      </div>
                    ) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }}>
                    <span className={DQ_CLASS[r.altman?.data_quality || r.beneish?.data_quality || 'not_computable'] || 'stamp-chip stamp-neutral'}>
                      {DQ_LABEL[r.altman?.data_quality || r.beneish?.data_quality || 'not_computable']}
                    </span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
