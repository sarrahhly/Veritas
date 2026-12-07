export default function SectorPercentileBar({ percentile, cohortSize, model }) {
  if (percentile == null) return null
  const pct = Math.max(0, Math.min(100, percentile))

  // Verdigris (lower), Ochre (gray), Oxblood (elevated)
  const color = pct > 66 ? '#A3321F' : pct > 33 ? '#B8862B' : '#2F6F62'
  const cohortText = cohortSize ? `ranked among ${cohortSize} sector peers` : 'peer-cohort comparison'

  return (
    <div className="flex flex-col gap-1.5 py-1">
      <div className="flex justify-between items-baseline text-xs font-mono">
        <span className="text-[var(--ink)] font-semibold">
          Sector Risk Percentile ({model === 'altman' ? 'Altman Z' : 'Beneish M'})
        </span>
        <div className="flex items-center gap-2">
          <span className="text-[var(--ink-muted)] text-[11px]">
            ({cohortText})
          </span>
          <span className="font-bold tabular-nums" style={{ color }}>
            {pct.toFixed(0)}th
          </span>
        </div>
      </div>
      <div className="h-2 border border-[var(--ledger-rule-dark)] bg-[var(--paper-subtle)] overflow-hidden">
        <div
          className="h-full transition-all duration-500"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
      <div className="text-[11px] font-mono text-[var(--ink-muted)] flex justify-between">
        <span>0% (Lowest relative risk)</span>
        <span>Riskier than {pct.toFixed(0)}% of peers this year</span>
        <span>100% (Highest risk)</span>
      </div>
    </div>
  )
}
