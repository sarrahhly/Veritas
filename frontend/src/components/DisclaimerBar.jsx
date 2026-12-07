import { DISCLAIMER } from '../constants'

export default function DisclaimerBar() {
  return (
    <div
      className="w-full px-4 py-2 text-xs font-mono border-b border-[var(--ledger-rule)] bg-[var(--paper-subtle)] text-[var(--ink-muted)] flex items-center justify-between"
      style={{ letterSpacing: '0.04em' }}
    >
      <div className="flex items-center gap-2 max-w-5xl mx-auto w-full justify-between">
        <div className="flex items-center gap-2">
          <span className="stamp-chip stamp-neutral text-[10px]">LEGAL NOTICE</span>
          <span>{DISCLAIMER}</span>
        </div>
        <div className="hidden sm:flex items-center gap-2 text-[11px] text-[var(--ink-faint)]">
          <span>Altman (1968)</span>
          <span>•</span>
          <span>Beneish (1999)</span>
          <span>•</span>
          <span>Unmerged Scores</span>
        </div>
      </div>
    </div>
  )
}
