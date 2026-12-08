import { LEVEL, RAIN, rating, riskOf } from './config'

// ─────────────────────────────────────────────────────────────
// Sample data engine. Every panel reads from buildScenario() +
// forecastAt(), so replacing these two functions with real
// CWC / IMD / LSTM output is all that is needed to go live.
// ─────────────────────────────────────────────────────────────

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
const gauss = (i, k) => {
  const r = mulberry32(i * 977 + k * 131 + 7)
  return (r() + r() + r() - 1.5) / 0.5
}

const HOUR = 3600 * 1000
const liveStart = (() => {
  const d = new Date(); d.setMinutes(0, 0, 0)
  return d.getTime() - 150 * HOUR
})()

export const SCENARIOS = {
  live: {
    id: 'live', name: 'Sample (offline fallback)', start: liveStart, hours: 192, defaultNow: 150, seed: 11,
    bumps: [{ c: 40, w: 9, a: 6 }, { c: 112, w: 10, a: 8 }, { c: 143, w: 8, a: 8 }, { c: 160, w: 7, a: 5 }],
  },
  flood2018: {
    id: 'flood2018', name: 'Sample: heavy monsoon event', start: new Date('2018-08-12T00:00:00+05:30').getTime(),
    hours: 192, defaultNow: 96, seed: 5,
    bumps: [{ c: 28, w: 14, a: 7 }, { c: 70, w: 12, a: 11 }, { c: 94, w: 14, a: 20 }, { c: 118, w: 10, a: 9 }],
  },
}

export function buildScenario(def) {
  const rnd = mulberry32(def.seed)
  const rain = []
  for (let i = 0; i < def.hours; i++) {
    let r = 0.2 * rnd()
    for (const b of def.bumps) r += b.a * Math.exp(-(((i - b.c) / b.w) ** 2)) * (0.7 + 0.6 * rnd())
    rain.push(Math.max(0, +r.toFixed(2)))
  }
  const level = []
  let s = 3
  for (let i = 0; i < def.hours; i++) {
    const lagged = rain[Math.max(0, i - 6)]
    s = s * (1 - 1 / 22) + lagged * 0.42
    level.push(+(1.1 + 0.139 * Math.pow(s, 0.88)).toFixed(3))
  }
  const t = Array.from({ length: def.hours }, (_, i) => def.start + i * HOUR)
  return { ...def, t, rain, level, discharge: level.map(rating) }
}


// Build a scenario from LIVE hourly rainfall (Open-Meteo). Level/discharge are
// produced by the same placeholder rainfall-runoff response as the samples until
// your LSTM output is connected.
export function buildLiveScenario(t, rain, nowIdx) {
  const level = []
  let s = 3
  for (let i = 0; i < rain.length; i++) {
    s = s * (1 - 1 / 22) + rain[Math.max(0, i - 6)] * 0.42
    level.push(+(1.1 + 0.139 * Math.pow(s, 0.88)).toFixed(3))
  }
  return { id: 'live', name: 'Live rainfall (Open-Meteo)', t, rain, level, discharge: level.map(rating), hours: rain.length, defaultNow: nowIdx }
}

// Forecast issued at hour `now` for lead times 0..24h (deterministic sample noise).
export function forecastAt(sc, now, horizon = 24) {
  const out = []
  for (let k = 0; k <= horizon; k = k+4) {
    const i = Math.min(now + k, sc.hours - 1)
    const err = k === 0 ? 0 : k * 0.03 * gauss(now, 1) + 0.015 * k + 0.04 * Math.sqrt(k) * Math.sin(k / 4 + now)
    const level = Math.max(0.5, sc.level[i] + err)
    const sd = 0.03 + 0.15 * Math.sqrt(k)
    const rain = Math.max(0, sc.rain[i] * (1 + 0.15 * gauss(now, k + 50)))
    out.push({ k, t: sc.t[i], level, lo: level - 1.64 * sd, hi: level + 1.64 * sd, rain })
  }
  return out
}

export const fmtTime = (t) =>
  new Date(t).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Asia/Kolkata' })
export const fmtHour = (t) =>
  new Date(t).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', hour12: false, timeZone: 'Asia/Kolkata' })

const sum = (a) => a.reduce((x, y) => x + y, 0)

// Everything the dashboard needs for a given scenario + "now" hour.
export function computeView(sc, now) {
  const fc = forecastAt(sc, now)
  const from = Math.max(0, now - 72)
  const series = []
  for (let i = from; i <= now; i++) {
    series.push({ t: sc.t[i], obs: sc.level[i], obsQ: sc.discharge[i], rain: sc.rain[i], isFc: false })
  }
  const chart = series.map((p) => ({ ...p }))
  fc.forEach((f) => {
    if (f.k === 0) {
      Object.assign(chart[chart.length - 1], { fc: f.level, fcQ: rating(f.level), band: [f.level, f.level], bandQ: [rating(f.level), rating(f.level)] })
    } else {
      chart.push({ t: f.t, fc: f.level, fcQ: rating(f.level), band: [f.lo, f.hi], bandQ: [rating(f.lo), rating(f.hi)], rain: f.rain, isFc: true })
    }
  })

  const levelNow = sc.level[now]
  const trend = (sc.level[now] - sc.level[Math.max(0, now - 3)]) / 3 // m/h
  const peak = fc.reduce((m, f) => (f.level > m.level ? f : m), fc[0])
  const rain1h = sc.rain[now]
  const rain24 = sum(sc.rain.slice(Math.max(0, now - 23), now + 1))
  const rain72 = sum(sc.rain.slice(Math.max(0, now - 71), now + 1))
  const rainNext24 = sum(fc.slice(1).map((f) => f.rain))
  const risk = riskOf(Math.max(levelNow, peak.level))

  // Rule-based alerts
  const alerts = []
  const mk = (sev, title, detail) => alerts.push({ sev, title, detail, t: sc.t[now] })
  const firstCross = (thr) => fc.find((f) => f.level >= thr)
  if (levelNow >= LEVEL.danger) mk('Danger', 'Level above danger mark', `Observed ${levelNow.toFixed(2)} m exceeds ${LEVEL.danger} m.`)
  else if (firstCross(LEVEL.danger)) mk('Danger', 'Danger level forecast', `Forecast crosses ${LEVEL.danger} m in ~${firstCross(LEVEL.danger).k} h (peak ${peak.level.toFixed(2)} m).`)
  if (levelNow >= LEVEL.warning && levelNow < LEVEL.danger) mk('Warning', 'Level above warning mark', `Observed ${levelNow.toFixed(2)} m exceeds ${LEVEL.warning} m.`)
  else if (levelNow < LEVEL.warning && firstCross(LEVEL.warning)) mk('Warning', 'Warning level forecast', `Forecast crosses ${LEVEL.warning} m in ~${firstCross(LEVEL.warning).k} h.`)
  if (levelNow < LEVEL.watch && firstCross(LEVEL.watch)) mk('Watch', 'Rising towards watch level', `Forecast reaches ${LEVEL.watch} m in ~${firstCross(LEVEL.watch).k} h.`)
  if (trend > 0.15) mk('Warning', 'Rapid rise', `Level rising at ${(trend * 100).toFixed(0)} cm/h over the last 3 h.`)
  if (rain24 >= RAIN.veryHeavy24) mk('Danger', 'Very heavy rainfall (24 h)', `${rain24.toFixed(0)} mm in 24 h (IMD very heavy ≥ ${RAIN.veryHeavy24} mm).`)
  else if (rain24 >= RAIN.heavy24) mk('Warning', 'Heavy rainfall (24 h)', `${rain24.toFixed(0)} mm in 24 h (IMD heavy ≥ ${RAIN.heavy24} mm).`)
  if (rain1h >= RAIN.intense1h) mk('Watch', 'Intense rainfall now', `${rain1h.toFixed(1)} mm/h in the latest hour.`)
  if (!alerts.length) mk('Normal', 'No active alerts', 'Level, rainfall and forecast are within normal limits.')
  const order = { Danger: 0, Warning: 1, Watch: 2, Normal: 3 }
  alerts.sort((a, b) => order[a.sev] - order[b.sev])

  // History: threshold up-crossings in the observed series
  const history = []
  for (let i = 1; i <= now; i++) {
    for (const [name, thr] of [['Danger', LEVEL.danger], ['Warning', LEVEL.warning], ['Watch', LEVEL.watch]]) {
      if (sc.level[i - 1] < thr && sc.level[i] >= thr) history.push({ sev: name, t: sc.t[i], text: `Level crossed ${name.toLowerCase()} mark (${thr} m)` })
    }
  }
  history.reverse()

  return { fc, chart, levelNow, qNow: sc.discharge[now], trend, peak, rain1h, rain24, rain72, rainNext24, risk, alerts, history, tNow: sc.t[now] }
}
