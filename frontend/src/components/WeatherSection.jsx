import { Card } from './ui'
import { WMO } from '../weather'

const hh = (t) =>
  new Date(t).toLocaleTimeString('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
    timeZone: 'Asia/Kolkata',
  })

export default function WeatherSection({ weather, status }) {
  if (status === 'loading') {
    return (
      <Card title="Weather · next 24 hours">
        <p className="text-sm text-slate-400">
          Loading live weather…
        </p>
      </Card>
    )
  }

  if (status === 'error' || !weather) {
    return (
      <Card title="Weather · next 24 hours">
        <p className="text-sm text-slate-400">
          Could not reach the weather API. Check your internet
          connection and reload. Showing sample rainfall in the charts.
        </p>
      </Card>
    )
  }

  const { rows, nowIdx } = weather
  const cur = rows[nowIdx]

  const next = rows.slice(nowIdx, nowIdx + 24)

  const forecast = next.filter((_, i) => i % 4 === 0)

  const [desc, icon] = WMO(cur.code)

  const tot = next.reduce((a, r) => a + r.rain, 0)
  const maxPop = Math.max(...next.map((r) => r.pop ?? 0))

  const tmax = Math.max(...next.map((r) => r.temp))
  const tmin = Math.min(...next.map((r) => r.temp))

  const tile = (label, val, sub) => (
    <div className="rounded-lg border border-slate-800 bg-slate-950/50 px-3 py-2">
      <div className="text-[11px] uppercase tracking-wider text-slate-400">
        {label}
      </div>

      <div className="text-lg font-semibold tabular-nums">
        {val}
      </div>

      {sub && (
        <div className="text-[11px] text-slate-500">
          {sub}
        </div>
      )}
    </div>
  )

  return (
    <Card
      title="Weather · next 24 hours"
      right="Live · Open-Meteo"
    >
      {/* Current weather */}
      <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
        <div className="col-span-2 flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-950/50 px-3 py-2 lg:col-span-1">
          <span className="text-3xl">{icon}</span>

          <div>
            <div className="text-2xl font-semibold tabular-nums">
              {Math.round(cur.temp)}°C
            </div>

            <div className="text-xs text-slate-400">
              {desc}
            </div>
          </div>
        </div>

        {tile(
          'Feels like',
          `${Math.round(cur.feels)}°C`,
          `24 h range ${Math.round(tmin)}–${Math.round(tmax)}°`
        )}

        {tile(
          'Humidity',
          `${Math.round(cur.hum)}%`,
          `Cloud ${Math.round(cur.cloud)}%`
        )}

        {tile(
          'Wind',
          `${Math.round(cur.wind)} km/h`,
          `Gusts ${Math.round(cur.gust)} km/h`
        )}

        {tile(
          'Pressure',
          `${Math.round(cur.pres)} hPa`
        )}

        {tile(
          'Rain next 24 h',
          `${tot.toFixed(1)} mm`,
          `Max chance ${maxPop}%`
        )}
      </div>

      {/* Weather forecast */}
      <div className="mt-4">
        <p className="mb-2 text-xs text-slate-400">
          Next 24 hours
        </p>

        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
          {forecast.map((r, i) => {
            const [d, ic] = WMO(r.code)

            return (
              <div
                key={r.t}
                title={d}
                className={`rounded-lg border p-2 text-center text-xs ${
                  i === 0
                    ? 'border-sky-500/50 bg-sky-500/10'
                    : 'border-slate-800 bg-slate-950/50'
                }`}
              >
                <div className="text-slate-400">
                  {i === 0 ? 'Now' : hh(r.t)}
                </div>

                <div className="my-1 text-xl">
                  {ic}
                </div>

                <div className="text-sm font-medium tabular-nums">
                  {Math.round(r.temp)}°C
                </div>

                <div className="mt-1 text-sky-300 tabular-nums">
                  {r.rain.toFixed(1)} mm
                </div>

                <div className="text-slate-500 tabular-nums">
                  {r.pop ?? 0}% rain chance
                </div>

                <div className="text-slate-500 tabular-nums">
                  Wind {Math.round(r.wind)} km/h
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </Card>
  )
}