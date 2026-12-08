import { useEffect, useMemo, useState } from 'react'
import { SCENARIOS, buildScenario, buildLiveScenario, computeView, fmtTime } from '../data'
import { fetchWeather } from '../weather'
import { SITE } from '../config'
import { RiskBadge } from '../components/ui'
import StatusStrip from '../components/StatusStrip'
import DischargeChart from '../components/DischargeChart'
import RainfallChart from '../components/RainfallChart'
import FloodMap from '../components/FloodMap'
import AlertsPanel from '../components/AlertsPanel'
import WeatherSection from '../components/WeatherSection'

export default function App() {
  const [weather, setWeather] = useState(null)
  const [status, setStatus] = useState('loading')
  const [source, setSource] = useState('live') // 'live' | 'storm'

  useEffect(() => {
    let alive = true
    const load = () => fetchWeather().then((w) => { if (alive) { setWeather(w); setStatus('ok') } }).catch(() => alive && setStatus('error'))
    load()
    const id = setInterval(load, 15 * 60 * 1000) // refresh every 15 min
    return () => { alive = false; clearInterval(id) }
  }, [])

  const { sc, now, label } = useMemo(() => {
    if (source === 'storm') { const s = buildScenario(SCENARIOS.flood2018); return { sc: s, now: s.defaultNow, label: s.name } }
    if (weather) {
      const t = weather.rows.map((r) => r.t), rain = weather.rows.map((r) => r.rain)
      const s = buildLiveScenario(t, rain, weather.nowIdx)
      return { sc: s, now: weather.nowIdx, label: s.name }
    }
    const s = buildScenario(SCENARIOS.live)
    return { sc: s, now: s.defaultNow, label: s.name }
  }, [source, weather])

  const v = useMemo(() => computeView(sc, now), [sc, now])
  const usingSample = source === 'storm' || !weather

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-[1000] border-b border-slate-800 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1500px] flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <h1 className="text-lg font-semibold">Pamba Flood Monitor</h1>
            <p className="text-xs text-slate-400">{SITE.name} · {SITE.area}</p>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
            <label className="flex items-center gap-1.5">Data
              <select value={source} onChange={(e) => setSource(e.target.value)} className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-200">
                <option value="live">Live rainfall</option>
                <option value="storm">Sample heavy monsoon event</option>
              </select>
            </label>
            <span className="hidden sm:inline">{fmtTime(v.tNow)} IST</span>
            <RiskBadge level={v.risk} big />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1500px] space-y-4 p-4">
        <StatusStrip v={v} />
        <div className="grid gap-4 xl:grid-cols-5">
          <div className="xl:col-span-3"><FloodMap v={v} /></div>
          <div className="space-y-4 xl:col-span-2"><DischargeChart v={v} /><RainfallChart v={v} /></div>
        </div>
        <WeatherSection weather={weather} status={status} />
        <AlertsPanel v={v} />
      </main>
    </div>
  )
}
