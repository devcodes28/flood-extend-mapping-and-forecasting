import { Stat, RiskBadge } from './ui'
import { RISK, riskOf } from '../config'
import { fmtTime } from '../data'

export default function StatusStrip({ v }) {
  const arrow = v.trend > 0.03 ? '▲ rising' : v.trend < -0.03 ? '▼ falling' : '● steady'
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
      <div className="col-span-2 flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-3 md:col-span-1">
        <div className="text-xs uppercase tracking-wider text-slate-400">Flood risk</div>
        <div className="my-1"><RiskBadge level={v.risk} big /></div>
        <div className="text-xs text-slate-400">Updated {fmtTime(v.tNow)} IST</div>
      </div>
      <Stat label="River level" value={v.levelNow.toFixed(2)} unit="m" sub={`${arrow} · ${(v.trend * 100).toFixed(0)} cm/h`} accent={RISK[riskOf(v.levelNow)].color} />
      <Stat label="Discharge (illustrative)" value={Math.round(v.qNow).toLocaleString('en-IN')} unit="m³/s" sub="placeholder rating curve" />
      <Stat label="Forecast peak (24 h)" value={v.peak.level.toFixed(2)} unit="m" sub={`expected in ~${v.peak.k} h`} />
      <Stat label="Rainfall now" value={v.rain1h.toFixed(1)} unit="mm/h" sub={`24 h: ${v.rain24.toFixed(0)} mm`} />
      <Stat label="Rain 72 h / next 24 h" value={`${v.rain72.toFixed(0)} / ${v.rainNext24.toFixed(0)}`} unit="mm" sub="observed / forecast" />
    </div>
  )
}
