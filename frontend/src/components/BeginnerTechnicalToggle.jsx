export default function BeginnerTechnicalToggle({ beginner, onToggle }) {
  return (
    <div className="inline-flex items-center border border-[var(--ledger-rule-dark)] bg-[var(--paper-subtle)] text-xs font-mono">
      <button
        onClick={() => !beginner && onToggle()}
        className={`px-3 py-1.5 transition-colors ${beginner
          ? 'bg-[var(--ink)] text-[var(--paper)] font-bold'
          : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
          }`}
      >
        Auditor (Plain)
      </button>
      <button
        onClick={() => beginner && onToggle()}
        className={`px-3 py-1.5 transition-colors border-l border-[var(--ledger-rule-dark)] ${!beginner
          ? 'bg-[var(--ink)] text-[var(--paper)] font-bold'
          : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
          }`}
      >
        Forensic (Technical)
      </button>
    </div>
  )
}
