import { useEffect, useMemo, useState } from 'react'
import { MapContainer, TileLayer, Polygon, GeoJSON, CircleMarker, Tooltip } from 'react-leaflet'
import { Card } from './ui'
import { GAUGE, LEVEL, PLACES, RIVER_LINE, SITE } from '../config'

// Build a wobbly buffer polygon around a [lat,lng] polyline (illustrative flood extent).
function buffer(line, w) {
  const L = [], R = []
  line.forEach((p, i) => {
    const a = line[Math.max(i - 1, 0)], b = line[Math.min(i + 1, line.length - 1)]
    const dLat = b[0] - a[0], dLng = b[1] - a[1]
    const n = Math.hypot(dLat, dLng) || 1
    const nLat = -dLng / n, nLng = dLat / n
    const ww = w * (1 + 0.45 * Math.sin(i * 1.7 + 0.5))
    L.push([p[0] + nLat * ww, p[1] + nLng * ww]); R.push([p[0] - nLat * ww, p[1] - nLng * ww])
  })
  return L.concat(R.reverse())
}

const BASEMAPS = {
  Street: { url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', attr: '© OpenStreetMap contributors' },
  Satellite: { url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', attr: 'Tiles © Esri' },
}

export default function FloodMap({ v, height = 'h-[460px]' }) {
  const [base, setBase] = useState('Satellite')
  const [layers, setLayers] = useState({ flood: true, places: true, gauge: true })
  const [geojson, setGeojson] = useState(null)
  const [mode, setMode] = useState('Auto')

  useEffect(() => {
    fetch('/data/flood_extent.geojson').then((r) => (r.ok ? r.json() : null)).then((j) => j && j.type && setGeojson(j)).catch(() => {})
  }, [])

  const level = v.levelNow
  const polys = useMemo(() => [
    { key: 'minor', thr: LEVEL.watch, pts: buffer(RIVER_LINE, 0.006), color: '#facc15', label: 'Minor extent' },
    { key: 'mod', thr: LEVEL.warning, pts: buffer(RIVER_LINE, 0.013), color: '#fb923c', label: 'Moderate extent' },
    { key: 'sev', thr: LEVEL.danger, pts: buffer(RIVER_LINE, 0.024), color: '#f87171', label: 'Severe extent' },
  ], [])
  const forced = { Minor: 1, Moderate: 2, Severe: 3 }[mode]
  const active = forced ? polys.slice(0, forced) : polys.filter((p, i) => i === 0 || level >= p.thr)
  const draw = [...active].reverse() // largest first so smaller sit on top

  const chk = (k, label) => (
    <label className="flex cursor-pointer items-center gap-1.5 text-xs text-slate-300">
      <input type="checkbox" checked={layers[k]} onChange={() => setLayers((l) => ({ ...l, [k]: !l[k] }))} />{label}
    </label>
  )

  return (
    <Card
      title="Flood extent map (U-Net)"
      right={
        <div className="flex items-center gap-1">
          {Object.keys(BASEMAPS).map((b) => (
            <button key={b} onClick={() => setBase(b)} className={`rounded-md px-2 py-1 text-xs ${base === b ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400 hover:text-slate-200'}`}>{b}</button>
          ))}
        </div>
      }
    >
      <div className="mb-3 flex flex-wrap items-center gap-4">
        {chk('flood', 'Flood extent')}{chk('places', 'Localities')}{chk('gauge', 'Gauge')}
        <label className="flex items-center gap-1.5 text-xs text-slate-300">Sample extent
          <select value={mode} onChange={(e) => setMode(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-1.5 py-0.5 text-xs">
            {['Auto', 'Minor', 'Moderate', 'Severe'].map((m) => <option key={m}>{m}</option>)}
          </select>
        </label>
      </div>
      <div className={`${height} relative z-0 isolate overflow-hidden rounded-lg border border-slate-800`}>
        <MapContainer center={[SITE.lat + 0.03, 76.7]} zoom={11} scrollWheelZoom className="h-full w-full">
          <TileLayer key={base} url={BASEMAPS[base].url} attribution={BASEMAPS[base].attr} />
          {layers.flood && geojson && <GeoJSON data={geojson} style={{ color: '#38bdf8', weight: 1, fillOpacity: 0.45 }} />}
          {layers.flood && !geojson && draw.map((p) => (
            <Polygon key={p.key} positions={p.pts} pathOptions={{ color: p.color, weight: 1, fillColor: p.color, fillOpacity: 0.4 }}>
              <Tooltip sticky>{p.label} (level ≥ {p.thr} m)</Tooltip>
            </Polygon>
          ))}
          {layers.places && PLACES.map((p) => (
            <CircleMarker key={p.name} center={[p.lat, p.lng]} radius={5} pathOptions={{ color: '#0f172a', weight: 1.5, fillColor: '#e2e8f0', fillOpacity: 1 }}>
              <Tooltip permanent direction="right" offset={[6, 0]} className="!border-0 !bg-slate-900/80 !text-[11px] !text-slate-100 !shadow-none">{p.name}</Tooltip>
            </CircleMarker>
          ))}
          {layers.gauge && (
            <CircleMarker center={[GAUGE.lat, GAUGE.lng]} radius={8} pathOptions={{ color: '#38bdf8', weight: 3, fillColor: '#0f172a', fillOpacity: 1 }}>
              <Tooltip>{GAUGE.name}: {level.toFixed(2)} m</Tooltip>
            </CircleMarker>
          )}
        </MapContainer>
      </div>
      <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-400">
        {polys.map((p) => <span key={p.key} className="flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-sm" style={{ background: p.color }} />{p.label}</span>)}
      </div>
      <p className="mt-2 text-xs text-slate-500">Note: Sentinel-1/2 revisit time is ~5–6 days, so a real extent layer should be labelled with its acquisition date, not “live”.</p>
    </Card>
  )
}
