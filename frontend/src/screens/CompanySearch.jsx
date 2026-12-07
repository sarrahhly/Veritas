import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useCompanies } from '../hooks/useApi'
import { DQ_CLASS, DQ_LABEL } from '../constants'

export default function CompanySearch() {
  const [query, setQuery] = useState('')
  const { data: companies, loading, error } = useCompanies()

  const q = query.trim().toLowerCase()
  const filtered = (companies || []).filter(c =>
    c.name.toLowerCase().includes(q) ||
    (c.ticker || '').toLowerCase().includes(q) ||
    (c.sector || '').toLowerCase().includes(q)
  )

  return (
    <div className="space-y-6">
      <div className="border-b border-[var(--ledger-rule-dark)] pb-4">
        <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
          Search Ledger // Registry of Indian Equities
        </div>
        <h1 className="text-3xl font-serif font-bold text-[var(--ink)] mt-1">
          Company Search & Directory
        </h1>
        <p className="text-xs font-mono text-[var(--ink-muted)] mt-1">
          Query registered public entities across BSE/NSE symbols, full names, and industrial sectors.
        </p>
      </div>

      {/* Input */}
      <div className="flex gap-2">
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="Type company name, ticker symbol (e.g. TATASTEEL, JSWSTEEL, DHFL), or sector..."
          className="flex-1 px-4 py-2.5 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] font-mono text-sm text-[var(--ink)] placeholder:text-[var(--ink-faint)] outline-none focus:border-[var(--ink)]"
        />
        {query && (
          <button
            onClick={() => setQuery('')}
            className="px-3 py-2 text-xs font-mono border border-[var(--ledger-rule)] bg-[var(--paper-subtle)] text-[var(--ink-muted)] hover:text-[var(--ink)]"
          >
            Clear
          </button>
        )}
      </div>

      {loading && <p className="text-[var(--ink-muted)] font-mono text-xs py-4">Loading registry records...</p>}
      {error && <p className="text-[var(--oxblood)] font-mono text-xs py-4">Error loading records: {error}</p>}

      {/* Table view */}
      <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto">
        <table className="ledger-table">
          <thead>
            <tr>
              <th style={{ width: '35%' }}>Company Name</th>
              <th style={{ width: '15%' }}>Ticker</th>
              <th style={{ width: '18%' }}>Sector</th>
              <th style={{ width: '17%' }}>Data Quality Status</th>
              <th style={{ width: '15%', textAlign: 'right' }}>Action</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map(c => {
              const isPeerOnly = c.role === 'peer_only'
              const isIncompat = c.sector === 'nbfc' || c.sector === 'banking'

              return (
                <tr key={c.id}>
                  <td>
                    <Link to={`/company/${c.id}`} className="font-serif font-bold text-[var(--ink)] hover:underline block">
                      {c.name}
                    </Link>
                    {isPeerOnly && (
                      <span className="stamp-chip stamp-neutral text-[9px] py-0 mt-0.5">Peer Only</span>
                    )}
                    {isIncompat && (
                      <span className="stamp-chip stamp-incompat text-[9px] py-0 mt-0.5 ml-1">NBFC / Bank</span>
                    )}
                  </td>
                  <td className="font-mono text-xs font-semibold text-[var(--ink)]">
                    {c.ticker || '—'}
                  </td>
                  <td className="font-mono text-xs text-[var(--ink-muted)] capitalize">
                    {c.sector}
                  </td>
                  <td>
                    <span className={DQ_CLASS[c.data_quality] || 'stamp-chip stamp-neutral'}>
                      {DQ_LABEL[c.data_quality] || c.data_quality || 'High Quality'}
                    </span>
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <Link
                      to={`/company/${c.id}`}
                      className="px-2.5 py-1 text-xs font-mono border border-[var(--ledger-rule-dark)] bg-[var(--paper)] text-[var(--ink)] hover:bg-[var(--paper-subtle)] transition-colors inline-block"
                    >
                      View Profile →
                    </Link>
                  </td>
                </tr>
              )
            })}
            {!loading && filtered.length === 0 && (
              <tr>
                <td colSpan={5} className="py-12 text-center">
                  <div className="font-serif text-lg font-bold text-[var(--ink)] mb-1">
                    No Matching Companies Found
                  </div>
                  <div className="font-mono text-xs text-[var(--ink-muted)]">
                    No registered record matches query "{query}". Please verify spelling or search by sector.
                  </div>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
