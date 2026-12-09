import { useEffect, useState } from 'react'
import L from 'leaflet'
import { MapContainer, TileLayer, GeoJSON, CircleMarker, Tooltip, useMap } from 'react-leaflet'
import { Card } from './ui'
import { GAUGE, PLACES, SITE } from '../config'

const BASEMAPS = {
  Street: {
    url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
    attr: '© OpenStreetMap contributors',
  },
  Satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attr: 'Tiles © Esri',
  },
}

function FitGeoJSON({ data }) {
  const map = useMap()

  useEffect(() => {
    if (!data) return
    const bounds = L.geoJSON(data).getBounds()
    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [20, 20] })
    }
  }, [data, map])

  return null
}

export default function FloodMap({ v, height = 'h-[460px]' }) {
  const [base, setBase] = useState('Satellite')
  const [layers, setLayers] = useState({
    flood: true,
    places: true,
    gauge: true,
  })
  const [geojson, setGeojson] = useState(null)
  const [loadError, setLoadError] = useState(false)

  useEffect(() => {
    fetch('/data/flood_extent.geojson')
      .then((r) => {
        if (!r.ok) throw new Error('GeoJSON unavailable')
        return r.json()
      })
      .then((j) => {
        if (j.type !== 'FeatureCollection') {
          throw new Error('Invalid GeoJSON')
        }
        setGeojson(j)
      })
      .catch(() => setLoadError(true))
  }, [])

  const level = v.levelNow

  const chk = (k, label) => (
    <label className="flex cursor-pointer items-center gap-1.5 text-xs text-slate-300">
      <input
        type="checkbox"
        checked={layers[k]}
        onChange={() => setLayers((l) => ({ ...l, [k]: !l[k] }))}
      />
      {label}
    </label>
  )

  return (
    <Card
      title="Flood extent — Group E model"
      right={
        <div className="flex items-center gap-1">
          {Object.keys(BASEMAPS).map((b) => (
            <button
              key={b}
              onClick={() => setBase(b)}
              className={`rounded-md px-2 py-1 text-xs ${
                base === b
                  ? 'bg-sky-500/20 text-sky-300'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {b}
            </button>
          ))}
        </div>
      }
    >
      <div className="mb-3 flex flex-wrap items-center gap-4">
        {chk('flood', 'Predicted flood extent')}
        {chk('places', 'Localities')}
        {chk('gauge', 'Gauge')}
      </div>

      <div className={`${height} relative z-0 isolate overflow-hidden rounded-lg border border-slate-800`}>
      <MapContainer
        center={[SITE.lat, SITE.lng]}
        zoom={9}
        scrollWheelZoom
        className="h-full w-full"
      >
          <TileLayer
            key={base}
            url={BASEMAPS[base].url}
            attribution={BASEMAPS[base].attr}
          />

          {layers.flood && geojson && (
            <>
              <GeoJSON
                data={geojson}
                style={{
                  color: '#38bdf8',
                  weight: 1,
                  fillColor: '#0ea5e9',
                  fillOpacity: 0.45,
                }}
              />
              <FitGeoJSON data={geojson} />
            </>
          )}

          {layers.places && PLACES.map((p) => (
            <CircleMarker
              key={p.name}
              center={[p.lat, p.lng]}
              radius={5}
              pathOptions={{
                color: '#0f172a',
                weight: 1.5,
                fillColor: '#e2e8f0',
                fillOpacity: 1,
              }}
            >
              <Tooltip permanent direction="right" offset={[6, 0]}>
                {p.name}
              </Tooltip>
            </CircleMarker>
          ))}

          {layers.gauge && (
            <CircleMarker
              center={[GAUGE.lat, GAUGE.lng]}
              radius={8}
              pathOptions={{
                color: '#38bdf8',
                weight: 3,
                fillColor: '#0f172a',
                fillOpacity: 1,
              }}
            >
              <Tooltip>
                {GAUGE.name}: {level.toFixed(2)} m
              </Tooltip>
            </CircleMarker>
          )}
        </MapContainer>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-400">
        <span className="h-2.5 w-2.5 rounded-sm bg-sky-400" />
        Group E predicted flood area
        <span>·</span>
        Threshold: 0.39
        <span>·</span>
        10 m pixels
      </div>

      <p className="mt-2 text-xs text-slate-500">
        Post-event Sentinel-2-assisted model. Predictions shown only for
        the 210 held-out test tiles, not continuous full-basin coverage.
        This is a model prediction layer, not a live flood observation.
      </p>

      {loadError && (
        <p className="mt-2 text-xs text-amber-400">
          Flood prediction layer could not be loaded. Check that
          /data/flood_extent.geojson exists in the dashboard public folder.
        </p>
      )}

      {!geojson && !loadError && (
        <p className="mt-2 text-xs text-slate-400">
          Loading Group E prediction layer…
        </p>
      )}
    </Card>
  )
}
