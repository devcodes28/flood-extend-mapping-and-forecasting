// ─── Edit this file to point the dashboard at your real basin data ───

export const SITE = { name: 'Pamba River Basin', area: 'Pathanamthitta, Kerala', lat: 9.2648, lng: 76.787 }

// Gauge station used for the level / discharge panels.
export const GAUGE = { name: 'CWC gauge (sample location)', lat: 9.333, lng: 76.735 }

// PLACEHOLDER thresholds (metres). Replace with the official CWC / KSDMA values for your gauge.
export const LEVEL = { watch: 5.5, warning: 7.0, danger: 9.0 }

// IMD rainfall classes (24h) and a 1h intensity trigger for alerts.
export const RAIN = { heavy24: 64.5, veryHeavy24: 115.6, intense1h: 10 }

// Rating curve Q = a (h - h0)^b  (placeholder). Replace with the gauge's actual rating curve.
export const rating = (h) => 38 * Math.pow(Math.max(h - 0.5, 0), 1.9)

export const RISK = {
  Normal:  { color: '#34d399', bg: 'bg-emerald-500/15', text: 'text-emerald-300', ring: 'ring-emerald-500/40' },
  Watch:   { color: '#facc15', bg: 'bg-yellow-500/15',  text: 'text-yellow-300',  ring: 'ring-yellow-500/40' },
  Warning: { color: '#fb923c', bg: 'bg-orange-500/15',  text: 'text-orange-300',  ring: 'ring-orange-500/40' },
  Danger:  { color: '#f87171', bg: 'bg-red-500/15',     text: 'text-red-300',     ring: 'ring-red-500/40' },
}

export const riskOf = (h) =>
  h >= LEVEL.danger ? 'Danger' : h >= LEVEL.warning ? 'Warning' : h >= LEVEL.watch ? 'Watch' : 'Normal'

// Key localities along the river (approximate coordinates).
export const PLACES = [
  { name: 'Ranni', lat: 9.385, lng: 76.787 },
  { name: 'Kozhencherry', lat: 9.333, lng: 76.7 },
  { name: 'Aranmula', lat: 9.318, lng: 76.683 },
  { name: 'Pathanamthitta', lat: 9.2648, lng: 76.787 },
  { name: 'Chengannur', lat: 9.316, lng: 76.61 },
]

// Illustrative river centreline used to draw a sample flood extent.
// Replace by dropping your U-Net output at public/data/flood_extent.geojson.
export const RIVER_LINE = [
  [9.385, 76.79], [9.36, 76.76], [9.335, 76.735], [9.318, 76.69],
  [9.32, 76.65], [9.31, 76.61], [9.3, 76.57], [9.32, 76.53],
]
