import { RISK } from '../config'

export function Card({ title, right, children, className = '' }) {
  return (
    <section className={`rounded-xl border border-slate-800 bg-slate-900/70 ${className}`}>
      {(title || right) && (
        <header className="flex items-center justify-between gap-2 border-b border-slate-800 px-4 py-2.5">
          <h2 className="text-sm font-semibold tracking-wide text-slate-100">{title}</h2>
          <div className="text-xs text-slate-400">{right}</div>
        </header>
      )}
      <div className="p-4">{children}</div>
    </section>
  )
}

export function RiskBadge({ level, big = false }) {
  const r = RISK[level]
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full ring-1 ${r.bg} ${r.text} ${r.ring} ${big ? 'px-3 py-1 text-sm font-semibold' : 'px-2 py-0.5 text-xs font-medium'}`}>
      <span className="h-2 w-2 rounded-full" style={{ background: r.color }} />
      {level}
    </span>
  )
}

export function Stat({ label, value, unit, sub, accent }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-3">
      <div className="text-xs uppercase tracking-wider text-slate-400">{label}</div>
      <div className="mt-1 flex items-baseline gap-1">
        <span className="text-2xl font-semibold tabular-nums" style={accent ? { color: accent } : undefined}>{value}</span>
        {unit && <span className="text-sm text-slate-400">{unit}</span>}
      </div>
      {sub && <div className="mt-0.5 text-xs text-slate-400">{sub}</div>}
    </div>
  )
}
