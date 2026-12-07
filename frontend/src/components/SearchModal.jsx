import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { useCompanies } from '../hooks/useApi'

export default function SearchModal({ open, onClose }) {
  const [query, setQuery] = useState('')
  const [cursor, setCursor] = useState(0)
  const { data: companies } = useCompanies()
  const navigate = useNavigate()

  const q = query.trim().toLowerCase()
  const filtered = (companies || []).filter(c =>
    c.name.toLowerCase().includes(q) ||
    (c.ticker || '').toLowerCase().includes(q) ||
    (c.sector || '').toLowerCase().includes(q)
  )

  useEffect(() => { setCursor(0) }, [query])
  useEffect(() => {
    if (open) setQuery('')
  }, [open])

  const select = useCallback((company) => {
    navigate(`/company/${company.id}`)
    onClose()
  }, [navigate, onClose])

  useEffect(() => {
    if (!open) return
    const handler = (e) => {
      if (e.key === 'Escape') onClose()
      if (e.key === 'ArrowDown') {
        e.preventDefault()
        setCursor(c => Math.min(c + 1, Math.max(0, filtered.length - 1)))
      }
      if (e.key === 'ArrowUp') {
        e.preventDefault()
        setCursor(c => Math.max(c - 1, 0))
      }
      if (e.key === 'Enter' && filtered[cursor]) {
        e.preventDefault()
        select(filtered[cursor])
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [open, filtered, cursor, onClose, select])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-20 px-4"
      style={{ background: 'rgba(28,27,25,0.45)' }}
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl bg-[var(--paper-card)] border-2 border-[var(--ink)] shadow-2xl overflow-hidden"
        onClick={e => e.stopPropagation()}
      >
        {/* Input */}
        <div className="flex items-center gap-3 px-5 py-4 border-b border-[var(--ledger-rule-dark)] bg-[var(--paper)]">
          <span className="font-mono text-[var(--ink-muted)] text-base font-bold">INDEX //</span>
          <input
            autoFocus
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Search by company name, ticker, or sector..."
            className="flex-1 bg-transparent text-[var(--ink)] outline-none font-mono text-sm placeholder:text-[var(--ink-faint)]"
          />
          <kbd className="text-[10px] font-mono px-1.5 py-0.5 border border-[var(--ledger-rule)] text-[var(--ink-muted)]">
            ESC
          </kbd>
        </div>

        {/* Results */}
        <div className="max-h-80 overflow-y-auto divide-y divide-[var(--ledger-rule)]">
          {filtered.length === 0 ? (
            <div className="p-8 text-center font-mono text-xs text-[var(--ink-muted)]">
              No matching records found for "{query}".
            </div>
          ) : (
            filtered.map((c, i) => (
              <div
                key={c.id}
                onClick={() => select(c)}
                className={`px-5 py-3 cursor-pointer flex items-center justify-between text-sm transition-colors ${i === cursor
                  ? 'bg-[var(--paper-subtle)] border-l-4 border-[var(--ink)]'
                  : 'hover:bg-[var(--paper-subtle)]'
                  }`}
              >
                <div>
                  <div className="font-serif font-bold text-[var(--ink)]">{c.name}</div>
                  <div className="text-xs font-mono text-[var(--ink-muted)] flex items-center gap-2 mt-0.5">
                    {c.ticker && <span className="font-semibold text-[var(--ink)]">{c.ticker}</span>}
                    <span>•</span>
                    <span className="capitalize">{c.sector}</span>
                    {c.role === 'peer_only' && (
                      <span className="stamp-chip stamp-neutral text-[9px] py-0">Peer Only</span>
                    )}
                  </div>
                </div>
                <div className="text-xs font-mono text-[var(--ink-muted)]">
                  {c.data_quality === 'high_quality' ? '✓ Data Complete' : '— ' + (c.data_quality || 'Screened')}
                </div>
              </div>
            ))
          )}
        </div>

        <div className="px-5 py-2 border-t border-[var(--ledger-rule)] bg-[var(--paper-subtle)] text-[11px] font-mono text-[var(--ink-muted)] flex justify-between">
          <span>Navigate: ↑ ↓</span>
          <span>Select: Enter</span>
          <span>Close: Esc</span>
        </div>
      </div>
    </div>
  )
}
