import { SITE } from './config'

// Open-Meteo: free, no API key, hourly data from national weather-model blends.
// past_days=3 gives observed/analysed rainfall; forecast_days=3 ensures a full 48 h ahead.
const URL =
  'https://api.open-meteo.com/v1/forecast' +
  `?latitude=${SITE.lat}&longitude=${SITE.lng}` +
  '&hourly=temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,precipitation_probability,weather_code,wind_speed_10m,wind_gusts_10m,cloud_cover,pressure_msl' +
  '&past_days=3&forecast_days=3&timezone=Asia%2FKolkata'

export async function fetchWeather() {
  const r = await fetch(URL)
  if (!r.ok) throw new Error(`Open-Meteo HTTP ${r.status}`)
  const j = await r.json()
  const h = j.hourly
  const t = h.time.map((s) => new Date(s + '+05:30').getTime())
  const nowMs = Date.now()
  let nowIdx = 0
  for (let i = 0; i < t.length; i++) if (t[i] <= nowMs) nowIdx = i
  const rows = t.map((ms, i) => ({
    t: ms,
    temp: h.temperature_2m[i], feels: h.apparent_temperature[i], hum: h.relative_humidity_2m[i],
    rain: h.precipitation[i] ?? 0, pop: h.precipitation_probability[i], code: h.weather_code[i],
    wind: h.wind_speed_10m[i], gust: h.wind_gusts_10m[i], cloud: h.cloud_cover[i], pres: h.pressure_msl[i],
  }))
  return { rows, nowIdx, fetchedAt: nowMs }
}

export const WMO = (c) =>
  c === 0 ? ['Clear', '☀️'] : c <= 2 ? ['Partly cloudy', '⛅'] : c === 3 ? ['Overcast', '☁️'] : c <= 48 ? ['Fog', '🌫️']
  : c <= 57 ? ['Drizzle', '🌦️'] : c <= 65 ? ['Rain', '🌧️'] : c <= 67 ? ['Freezing rain', '🌧️'] : c <= 77 ? ['Snow', '❄️']
  : c <= 82 ? ['Rain showers', '🌦️'] : c <= 86 ? ['Snow showers', '❄️'] : ['Thunderstorm', '⛈️']
