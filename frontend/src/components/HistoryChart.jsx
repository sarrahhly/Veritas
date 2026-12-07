import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ReferenceLine, ReferenceArea, ResponsiveContainer,
} from 'recharts'
import { ZONE_COLOR } from '../constants'

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const d = payload[0]?.payload
  return (
    <div className="bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] px-3 py-2 text-xs shadow-md">
      <div className="font-mono text-[var(--ink-muted)] font-semibold mb-0.5">{label}</div>
      <div className="font-serif text-[var(--ink)] text-base font-bold">
        Score: {typeof d?.score === 'number' ? d.score.toFixed(2) : '—'}
      </div>
      {d?.zone && (
        <div style={{ color: ZONE_COLOR[d.zone] }} className="mt-0.5 font-mono text-[11px] font-bold capitalize">
          Zone: {d.zone}
        </div>
      )}
      {d?.data_quality && (
        <div className="text-[var(--ink-muted)] text-[10px] font-mono mt-0.5">{d.data_quality}</div>
      )}
    </div>
  )
}

export default function HistoryChart({ data = [], model, label }) {
  const isAltman = model === 'altman'

  // Band config with auditor muted palette
  const bands = isAltman ? [
    { y1: -10, y2: 1.81, fill: 'rgba(163,50,31,0.06)', label: 'Distress' },
    { y1: 1.81, y2: 2.99, fill: 'rgba(184,134,43,0.06)', label: 'Gray' },
    { y1: 2.99, y2: 20, fill: 'rgba(47,111,98,0.06)', label: 'Safe' },
  ] : [
    { y1: -20, y2: -2.22, fill: 'rgba(47,111,98,0.06)', label: 'Lower Risk' },
    { y1: -2.22, y2: -1.78, fill: 'rgba(184,134,43,0.06)', label: 'Gray Zone' },
    { y1: -1.78, y2: 15, fill: 'rgba(163,50,31,0.06)', label: 'Elevated' },
  ]

  const refLines = isAltman ? [
    { y: 1.81, label: '1.81 Distress', stroke: '#A3321F' },
    { y: 2.99, label: '2.99 Safe', stroke: '#2F6F62' },
  ] : [
    { y: -1.78, label: '-1.78 Elevated', stroke: '#A3321F' },
    { y: -2.22, label: '-2.22 Gray', stroke: '#B8862B' },
  ]

  const lineColor = '#1C1B19'
  const domainPad = isAltman ? [-2, 20] : [-12, 12]

  return (
    <div className="bg-[var(--paper-card)] p-3">
      <div className="text-xs font-mono uppercase tracking-widest text-[var(--ink-muted)] mb-3 font-semibold">
        {label || (isAltman ? 'Altman Z-Score History' : 'Beneish M-Score History')}
      </div>
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="2 2" stroke="#D6CFBD" />
          <XAxis
            dataKey="fiscal_year"
            tick={{ fill: '#5C5750', fontSize: 11, fontFamily: 'monospace' }}
            axisLine={{ stroke: '#B8B09F' }}
            tickLine={false}
          />
          <YAxis
            domain={domainPad}
            tick={{ fill: '#5C5750', fontSize: 11, fontFamily: 'monospace' }}
            axisLine={{ stroke: '#B8B09F' }}
            tickLine={false}
            width={44}
          />
          <Tooltip content={<CustomTooltip />} />
          {bands.map((b, i) => (
            <ReferenceArea key={i} y1={b.y1} y2={b.y2} fill={b.fill} />
          ))}
          {refLines.map((r, i) => (
            <ReferenceLine
              key={i}
              y={r.y}
              stroke={r.stroke}
              strokeDasharray="4 4"
              strokeWidth={1.5}
              label={{
                value: r.label,
                fill: r.stroke,
                fontSize: 10,
                fontFamily: 'monospace',
                position: 'right',
              }}
            />
          ))}
          <Line
            type="monotone"
            dataKey="score"
            stroke={lineColor}
            strokeWidth={2}
            dot={{ r: 4, fill: lineColor, stroke: '#FAF7F0', strokeWidth: 1 }}
            activeDot={{ r: 6, fill: '#A3321F' }}
            connectNulls={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
