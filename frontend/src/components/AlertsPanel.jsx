import { Card, RiskBadge } from './ui'
import { fmtTime } from '../data'

export default function AlertsPanel({ v }) {
  return (
    <Card title="Alerts" right={`${v.alerts.filter((a) => a.sev !== 'Normal').length} active (computed)`}>
      <ul className="space-y-2">
        {v.alerts.map((a, i) => (
          <li key={i} className="rounded-lg border border-slate-800 bg-slate-950/50 p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-sm font-medium">{a.title}</span>
              <RiskBadge level={a.sev} />
            </div>
            <p className="mt-1 text-xs text-slate-400">{a.detail}</p>
          </li>
        ))}
      </ul>
      <h3 className="mb-2 mt-5 text-xs font-semibold uppercase tracking-wider text-slate-400">Recent threshold crossings</h3>
      {v.history.length === 0 ? (
        <p className="text-xs text-slate-500">None in the displayed period.</p>
      ) : (
        <ul className="max-h-40 space-y-1.5 overflow-auto pr-1 text-xs">
          {v.history.slice(0, 12).map((h, i) => (
            <li key={i} className="flex items-center justify-between gap-2 text-slate-300">
              <span>{h.text}</span><span className="shrink-0 text-slate-500">{fmtTime(h.t)}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
