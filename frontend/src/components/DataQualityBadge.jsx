import { DQ_LABEL, DQ_CLASS } from '../constants'

export default function DataQualityBadge({ dq }) {
  if (!dq) return null
  return (
    <span className={`inline-block text-xs px-2 py-0.5 rounded-full font-mono ${DQ_CLASS[dq] || 'dq-high'}`}>
      {DQ_LABEL[dq] || dq}
    </span>
  )
}
