
import { useEffect, useMemo, useState } from 'react'
import {
  SCENARIOS,
  buildScenario,
  buildLiveScenario,
  computeView,
  fmtTime,
} from '../data'
import { fetchWeather } from '../weather'
import { SITE } from '../config'
import { RiskBadge } from '../components/ui'
import StatusStrip from '../components/StatusStrip'
import DischargeChart from '../components/DischargeChart'
import RainfallChart from '../components/RainfallChart'
import FloodMap from '../components/FloodMap'
import AlertsPanel from '../components/AlertsPanel'
import WeatherSection from '../components/WeatherSection'
import ModelStatus from '../components/ModelStatus'

export default function Dashboard() {
  const [weather, setWeather] = useState(null)
  const [status, setStatus] = useState('loading')
  const [source, setSource] = useState('live')
  const [simIndex, setSimIndex] = useState(null)
  const [simulating, setSimulating] = useState(false)
  const [speed, setSpeed] = useState(1)

  useEffect(() => {
    let alive = true

    const load = () =>
      fetchWeather()
        .then((w) => {
          if (alive) {
            setWeather(w)
            setStatus('ok')
          }
        })
        .catch(() => alive && setStatus('error'))

    load()
    const id = setInterval(load, 15 * 60 * 1000)

    return () => {
      alive = false
      clearInterval(id)
    }
  }, [])

  const { sc, baseNow } = useMemo(() => {
    if (source === 'storm') {
      const s = buildScenario(SCENARIOS.flood2018)
      return { sc: s, baseNow: s.defaultNow }
    }

    if (weather) {
      const t = weather.rows.map((r) => r.t)
      const rain = weather.rows.map((r) => r.rain)
      const s = buildLiveScenario(t, rain, weather.nowIdx)
      return { sc: s, baseNow: weather.nowIdx }
    }

    const s = buildScenario(SCENARIOS.live)
    return { sc: s, baseNow: s.defaultNow }
  }, [source, weather])

  useEffect(() => {
    if (!simulating) return

    const id = setInterval(() => {
      setSimIndex((current) => {
        const next = Math.min((current ?? 0) + speed, sc.hours - 1)

        if (next >= sc.hours - 1) {
          setSimulating(false)
        }

        return next
      })
    }, 900)

    return () => clearInterval(id)
  }, [simulating, speed, sc.hours])

  const now = simIndex !== null && source === 'storm'
    ? Math.min(simIndex, sc.hours - 1)
    : baseNow

  const v = useMemo(() => computeView(sc, now), [sc, now])

  const startSimulation = () => {
    setSource('storm')
    setSimIndex(0)
    setSimulating(true)
  }

  const resetSimulation = () => {
    setSimulating(false)
    setSource('storm')
    setSimIndex(0)
  }

  const changeSource = (value) => {
    setSimulating(false)
    setSimIndex(null)
    setSource(value)
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-1000 border-b border-slate-800 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-375 flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div>
            <h1 className="text-lg font-semibold">Pamba Flood Monitor</h1>
            <p className="text-xs text-slate-400">
              {SITE.name} · {SITE.area}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400">
            <label className="flex items-center gap-1.5">
              Data
              <select
                value={source}
                onChange={(e) => changeSource(e.target.value)}
                className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-xs text-slate-200"
              >
                <option value="live">Live rainfall</option>
                <option value="storm">Sample heavy monsoon event</option>
              </select>
            </label>

            <span className="hidden sm:inline">{fmtTime(v.tNow)} IST</span>
            <RiskBadge level={v.risk} big />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-375 space-y-4 p-4">

        {/* Flood simulation controls */}
        <section className="rounded-xl border border-slate-700 bg-slate-900 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-semibold text-slate-100">
                Flood Event Simulator
              </h2>
              <p className="mt-1 text-xs text-amber-400">
                DEMONSTRATION MODE · Simulated 2018 monsoon scenario · Not live data
              </p>
            </div>

            <div className="flex flex-wrap gap-2">
              <button
                onClick={startSimulation}
                disabled={simulating}
                className="rounded-md bg-sky-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-40"
              >
                ▶ Start
              </button>

              <button
                onClick={() => setSimulating(false)}
                disabled={!simulating}
                className="rounded-md border border-slate-600 px-4 py-2 text-sm text-slate-200 disabled:opacity-40"
              >
                ⏸ Pause
              </button>

              <button
                onClick={resetSimulation}
                className="rounded-md border border-slate-600 px-4 py-2 text-sm text-slate-200"
              >
                ↺ Reset
              </button>
            </div>
          </div>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div>
              <label className="text-xs text-slate-400">
                Simulation speed
              </label>
              <select
                value={speed}
                onChange={(e) => setSpeed(Number(e.target.value))}
                className="mt-1 block w-full rounded-md border border-slate-700 bg-slate-950 p-2 text-sm text-slate-200"
              >
                <option value={1}>1 hour / step</option>
                <option value={2}>2 hours / step</option>
                <option value={4}>4 hours / step</option>
                <option value={8}>8 hours / step</option>
              </select>
            </div>

            <div>
              <label className="text-xs text-slate-400">
                Event timeline
              </label>
              <input
                type="range"
                min="0"
                max={sc.hours - 1}
                value={now}
                onChange={(e) => {
                  setSource('storm')
                  setSimulating(false)
                  setSimIndex(Number(e.target.value))
                }}
                className="mt-3 w-full accent-sky-500"
              />
              <p className="text-xs text-slate-400">
                Hour {now + 1} of {sc.hours} · {fmtTime(v.tNow)} IST
              </p>
            </div>
          </div>

          <p className="mt-3 text-xs text-slate-500">
            {simulating
              ? 'Simulation running. Illustrative rainfall, river level and risk indicators are updating; this is not a live LSTM or discharge forecast.'
              : now === sc.hours - 1 && source === 'storm'
                ? 'Simulation completed. Press Reset to replay.'
                : 'Press Start to play the flood event or move the timeline slider to inspect individual stages.'}
          </p>
        </section>

        <StatusStrip v={v} />
        <section className="rounded-xl border border-slate-700 bg-slate-900 p-4">
          <h2 className="mb-3 font-semibold text-slate-100">Model status</h2>
          <ModelStatus />
        </section>

        <div className="grid gap-4 xl:grid-cols-5">
          <div className="xl:col-span-3">
            <FloodMap v={v} />
          </div>

          <div className="space-y-4 xl:col-span-2">
            <DischargeChart v={v} />
            <RainfallChart v={v} />
          </div>
        </div>

        <WeatherSection weather={weather} status={status} />
        <AlertsPanel v={v} />
      </main>
    </div>
  )
}
