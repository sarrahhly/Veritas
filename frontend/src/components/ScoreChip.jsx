import { ZONE_CLASS, ZONE_LABEL, ZONE_GLYPH, DQ_LABEL, DQ_CLASS, DISCLAIMER } from '../constants'

export default function ScoreChip({ model, result, label }) {
  if (!result) {
    return (
      <div className="ledger-card p-5 flex flex-col gap-3 border border-[var(--ledger-rule)] bg-[var(--paper-card)]">
        <div className="flex items-center justify-between">
          <span className="text-xs font-mono uppercase tracking-widest text-[var(--ink-muted)]">
            {label || model}
          </span>
          <span className="stamp-chip stamp-neutral">
            — Not Computable
          </span>
        </div>
        <div className="text-sm font-sans text-[var(--ink-muted)] italic">
          {model === 'beneish'
            ? 'Requires a complete prior year — not available.'
            : 'Insufficient data to compute.'}
        </div>
        <div className="mt-auto pt-2 border-t border-[var(--ledger-rule)] flex flex-col gap-1">
          <span className="text-[11px] font-mono text-[var(--ink-faint)]">{DISCLAIMER}</span>
        </div>
      </div>
    )
  }

  const { score, zone, data_quality, model_version, warnings = [], status } = result

  const isIncompatible = data_quality === 'incompatible_type' || status === 'incompatible_type' || status === 'incompatible'
  const isNotComputable = data_quality === 'not_computable' || status === 'not_computable' || score == null

  // Rule: A null score must never display high_quality
  let displayDq = data_quality
  if (isIncompatible) {
    displayDq = 'incompatible_type'
  } else if (isNotComputable) {
    displayDq = (data_quality === 'partial') ? 'partial' : 'not_computable'
  }

  const glyph = ZONE_GLYPH[zone] || (isIncompatible ? '⊘' : '—')

  return (
    <div className="ledger-card p-5 flex flex-col gap-3 border border-[var(--ledger-rule)] bg-[var(--paper-card)]">
      {/* Model header & stamp label */}
      <div className="flex items-center justify-between">
        <span className="text-xs font-mono uppercase tracking-widest text-[var(--ink-muted)] font-semibold">
          {label || model}
        </span>
        <span className={DQ_CLASS[displayDq] || 'stamp-chip stamp-neutral'}>
          {DQ_LABEL[displayDq] || displayDq}
        </span>
      </div>

      {/* Score and zone stamp */}
      {isIncompatible ? (
        <div className="my-2 p-3 bg-[var(--paper-subtle)] border border-[var(--ledger-rule)]">
          <div className="text-xs font-mono uppercase tracking-wider text-[var(--oxblood)] font-bold mb-1">
            ⊘ Incompatible Entity Type
          </div>
          <div className="text-xs text-[var(--ink-muted)]">
            Model structurally inapplicable to banks and NBFCs (different capital structure and regulatory asset metrics).
          </div>
        </div>
      ) : isNotComputable ? (
        <div className="my-2 p-3 bg-[var(--paper-subtle)] border border-[var(--ledger-rule)]">
          <div className="text-xs font-mono uppercase tracking-wider text-[var(--ink-muted)] font-bold mb-1">
            — Score Not Computable
          </div>
          <div className="text-xs text-[var(--ink-muted)]">
            {model === 'beneish'
              ? 'Requires a complete prior year comparative statement — not available.'
              : 'Insufficient financial statement inputs to compute index components.'}
          </div>
        </div>
      ) : (
        <div className="flex items-baseline gap-4 my-1">
          <span className="text-4xl md:text-5xl font-serif font-bold text-[var(--ink)] tabular-nums">
            {typeof score === 'number' ? score.toFixed(2) : '—'}
          </span>
          <span className={ZONE_CLASS[zone] || 'stamp-chip stamp-neutral'}>
            <span>{glyph}</span>
            <span>{ZONE_LABEL[zone] || zone || '—'}</span>
          </span>
        </div>
      )}

      {/* Warnings */}
      {warnings && warnings.length > 0 && (
        <div className="border-t border-[var(--ledger-rule)] pt-2 space-y-1">
          {warnings.map((w, i) => (
            <div key={i} className="text-[11px] font-mono text-[var(--ink-muted)] flex gap-1.5 items-start">
              <span className="text-[var(--ochre)]">!</span>
              <span>{w}</span>
            </div>
          ))}
        </div>
      )}

      {/* Provenance & Disclaimer */}
      <div className="mt-auto pt-2 border-t border-[var(--ledger-rule)] flex flex-col gap-0.5">
        <span className="text-[10px] font-mono text-[var(--ink-faint)]">
          Engine Version: {model_version || 'veritas-0.1.0'}
        </span>
        <span className="text-[10px] font-mono text-[var(--ink-muted)]">
          {DISCLAIMER}
        </span>
      </div>
    </div>
  )
}
