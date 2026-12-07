export default function ExplanationPanel({ explanation, beginner }) {
  if (!explanation) return null
  const { top_drivers = [], beginner: bText, technical: tText } = explanation
  const text = beginner ? bText : tText

  return (
    <div className="ledger-card p-5 border border-[var(--ledger-rule)] bg-[var(--paper-card)] space-y-4">
      {top_drivers.length > 0 && (
        <div>
          <div className="text-[11px] font-mono uppercase tracking-wider text-[var(--ink-muted)] font-semibold mb-2">
            Margin Notes // Key Ratio Drivers
          </div>
          <div className="flex flex-wrap gap-2">
            {top_drivers.map((d, i) => (
              <span
                key={i}
                className="stamp-chip stamp-oxblood text-xs"
              >
                <span>▲</span>
                <span>{d}</span>
              </span>
            ))}
          </div>
        </div>
      )}
      <div className="border-t border-[var(--ledger-rule)] pt-3">
        <div className="text-[11px] font-mono uppercase tracking-wider text-[var(--ink-muted)] font-semibold mb-1">
          {beginner ? 'Auditor Narrative (Plain Language)' : 'Forensic Rationale (Technical Decomposition)'}
        </div>
        <p className="text-sm font-sans leading-relaxed text-[var(--ink)]">{text}</p>
      </div>
    </div>
  )
}
