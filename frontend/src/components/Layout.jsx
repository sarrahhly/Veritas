import { useState, useEffect } from 'react'
import { NavLink, Link, useNavigate } from 'react-router-dom'
import SearchModal from './SearchModal'
import DisclaimerBar from './DisclaimerBar'

const NAV = [
  { to: '/', label: 'Index' },
  { to: '/companies', label: 'Companies' },
  { to: '/sector', label: 'Sector Peers' },
  { to: '/case-studies', label: 'Backtest Cases' },
  { to: '/data-limitations', label: 'Limitations' },
]

export default function Layout({ children, showDisclaimer = true }) {
  const [searchOpen, setSearchOpen] = useState(false)

  useEffect(() => {
    const handler = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
        e.preventDefault()
        setSearchOpen(o => !o)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [])

  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)] text-[var(--ink)]">
      {/* Top persistent disclaimer strip */}
      {showDisclaimer && <DisclaimerBar />}

      {/* Auditor Header Masthead */}
      <header className="border-b border-[var(--ledger-rule-dark)] bg-[var(--paper)] sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-baseline gap-3">
            <Link to="/" className="font-serif text-2xl font-bold tracking-tight text-[var(--ink)] hover:opacity-80">
              Veritas
            </Link>
            <span className="hidden md:inline-block font-mono text-[11px] uppercase tracking-widest text-[var(--ink-muted)] border-l border-[var(--ledger-rule)] pl-3">
              Auditor's Working Paper // CSE Major Project
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
            <nav className="flex flex-wrap items-center gap-1">
              {NAV.map(n => (
                <NavLink
                  key={n.to}
                  to={n.to}
                  end={n.to === '/'}
                  className={({ isActive }) =>
                    `px-2.5 sm:px-3 py-1.5 text-xs font-mono font-medium transition-colors border ${isActive
                      ? 'bg-[var(--ink)] text-[var(--paper)] border-[var(--ink)] font-semibold'
                      : 'text-[var(--ink-muted)] border-transparent hover:border-[var(--ledger-rule)] hover:text-[var(--ink)]'
                    }`
                  }
                >
                  {n.label}
                </NavLink>
              ))}
            </nav>

            <button
              onClick={() => setSearchOpen(true)}
              className="flex items-center gap-2 px-2.5 py-1.5 text-xs font-mono border border-[var(--ledger-rule-dark)] bg-[var(--paper-subtle)] text-[var(--ink-muted)] hover:text-[var(--ink)] hover:border-[var(--ink)] transition-colors"
              title="Search companies (Ctrl+K)"
            >
              <span>Search</span>
              <kbd className="text-[10px] bg-[var(--paper)] px-1 py-0.5 border border-[var(--ledger-rule)]">
                Ctrl K
              </kbd>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8">
        {children}
      </main>

      {/* Footer */}
      <footer className="border-t border-[var(--ledger-rule)] bg-[var(--paper-subtle)] py-6 mt-12 text-center text-xs font-mono text-[var(--ink-muted)]">
        <div className="max-w-6xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-2">
          <span>Veritas: Public Financial Screening System for Indian Listed Equities</span>
          <span>Edward I. Altman (1968) • Messod D. Beneish (1999) • Academic Reference Implementation</span>
        </div>
      </footer>

      <SearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
    </div>
  )
}
