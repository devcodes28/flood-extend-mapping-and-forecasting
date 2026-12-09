import { useEffect, useState } from 'react'

const API = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export default function ModelStatus() {
  const [state, setState] = useState(null)
  useEffect(() => {
    Promise.all([fetch(`${API}/models/spatial`).then((r) => r.json()), fetch(`${API}/models/temporal`).then((r) => r.json())])
      .then(([spatial, temporal]) => setState({ spatial, temporal }))
      .catch(() => setState({ error: true }))
  }, [])
  if (!state) return <p className="text-xs text-slate-500">Loading model metadata…</p>
  if (state.error) return <p className="text-xs text-amber-400">Model API unavailable; showing local dashboard data.</p>
  const t = state.temporal
  const s = state.spatial
  return <div className="grid gap-3 sm:grid-cols-2">
    <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3">
      <p className="text-xs font-medium text-slate-200">Temporal model</p>
      <p className="mt-1 text-xs text-slate-400">Daily water-level LSTM · horizons: {t.horizons_days?.join(', ')} days</p>
      <p className="mt-1 text-xs text-emerald-400">Evaluation available · test period {t.test_period?.[0]?.slice(0, 10)} to {t.test_period?.[1]?.slice(0, 10)}</p>
    </div>
    <div className="rounded-lg border border-slate-800 bg-slate-950/50 p-3">
      <p className="text-xs font-medium text-slate-200">Spatial model</p>
      <p className="mt-1 text-xs text-slate-400">{s.model} · threshold {s.threshold}</p>
      <p className={`mt-1 text-xs ${s.checkpoint_available ? 'text-emerald-400' : 'text-amber-400'}`}>{s.checkpoint_available ? 'External checkpoint loaded' : 'External checkpoint unavailable; fixed GeoJSON reference retained'}</p>
    </div>
  </div>
}
