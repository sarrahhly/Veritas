import { DIRECTION_ICON } from '../constants'

export default function RatioTable({ rows, label }) {
  if (!rows || rows.length === 0) return null
  return (
    <div tabIndex={0} className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] overflow-x-auto my-3">
      <div className="px-4 py-2.5 bg-[var(--paper-subtle)] border-b border-[var(--ledger-rule-dark)] flex justify-between items-center">
        <span className="text-xs font-mono uppercase tracking-widest text-[var(--ink)] font-bold">
          {label}
        </span>
        <span className="text-[11px] font-mono text-[var(--ink-muted)]">
          Tabular Line Item Indices (Audited)
        </span>
      </div>
      <table className="ledger-table">
        <thead>
          <tr>
            <th style={{ width: '40%' }}>Component Ratio</th>
            <th style={{ width: '15%', textAlign: 'right' }}>Prior FY</th>
            <th style={{ width: '15%', textAlign: 'right' }}>Current FY</th>
            <th style={{ width: '10%', textAlign: 'center' }}>Delta</th>
            <th style={{ width: '20%', textAlign: 'center' }}>Risk Contribution</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => {
            const effectStr = (row.effect || '').toLowerCase()
            const isRiskUp = effectStr.includes('increase') || effectStr.includes('negative')
            const isRiskDown = effectStr.includes('decrease') || effectStr.includes('positive')

            return (
              <tr key={i}>
                <td>
                  <div className="font-serif font-bold text-sm text-[var(--ink)]">
                    {row.display_name || row.ratio_name}
                  </div>
                  <div className="text-[11px] font-mono text-[var(--ink-muted)]">
                    Component Key: <span className="font-semibold text-[var(--ink)]">{row.ratio_name}</span>
                  </div>
                </td>
                <td style={{ textAlign: 'right' }} className="font-mono text-xs tabular-nums text-[var(--ink-muted)]">
                  {row.prior != null ? Number(row.prior).toFixed(3) : '—'}
                </td>
                <td style={{ textAlign: 'right' }} className="font-mono text-xs font-bold tabular-nums text-[var(--ink)]">
                  {row.current != null ? Number(row.current).toFixed(3) : '—'}
                </td>
                <td style={{ textAlign: 'center' }} className="font-mono text-sm">
                  {DIRECTION_ICON[row.direction] || '→'}
                </td>
                <td style={{ textAlign: 'center' }}>
                  {isRiskUp ? (
                    <span className="stamp-chip stamp-oxblood">
                      <span>▲</span>
                      <span>Increases Risk</span>
                    </span>
                  ) : isRiskDown ? (
                    <span className="stamp-chip stamp-verdigris">
                      <span>✓</span>
                      <span>Decreases Risk</span>
                    </span>
                  ) : (
                    <span className="stamp-chip stamp-neutral">
                      <span>~</span>
                      <span>Neutral</span>
                    </span>
                  )}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
