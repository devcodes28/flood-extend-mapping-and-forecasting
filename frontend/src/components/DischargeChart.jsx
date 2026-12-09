import { useState } from 'react'
import { ComposedChart, Line, Area, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer, Legend } from 'recharts'
import { Card } from './ui'
import { LEVEL } from '../config'
import { fmtHour, fmtTime } from '../data'

export default function DischargeChart({ v }) {
  const [mode, setMode] = useState('level')
  const isL = mode === 'level'
  const key = isL ? { obs: 'obs', fc: 'fc', band: 'band' } : { obs: 'obsQ', fc: 'fcQ', band: 'bandQ' }
  const unit = isL ? 'm' : 'm³/s'

  const toggle = (m, label) => (
    <button onClick={() => setMode(m)} className={`rounded-md px-2.5 py-1 text-xs ${mode === m ? 'bg-sky-500/20 text-sky-300' : 'text-slate-400 hover:text-slate-200'}`}>{label}</button>
  )

  return (
    <Card
      title="River level scenario"
      right={<div className="flex items-center gap-1">{toggle('level', 'Level (m)')}{toggle('q', 'Discharge (m³/s)')}</div>}
    >
      <div className="h-72">
        <ResponsiveContainer>
          <ComposedChart data={v.chart} margin={{ top: 22, right: 12, bottom: 0, left: -8 }}>
            <CartesianGrid stroke="#1e293b" vertical={false} />
            <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']} tickFormatter={fmtHour} tick={{ fill: '#94a3b8', fontSize: 11 }} minTickGap={50} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} domain={isL ? [0, (m) => Math.ceil(Math.max(m, LEVEL.danger + 1))] : [0, 'auto']} unit={isL ? '' : ''} />
            <Tooltip
              contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }}
              labelFormatter={fmtTime}
              formatter={(val, name) => (Array.isArray(val) ? [`${val[0].toFixed(isL ? 2 : 0)} – ${val[1].toFixed(isL ? 2 : 0)} ${unit}`, '90% band'] : [`${Number(val).toFixed(isL ? 2 : 0)} ${unit}`, name])}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            {isL && <ReferenceLine y={LEVEL.watch} stroke="#facc15" strokeDasharray="4 4" label={{ value: 'Watch', fill: '#facc15', fontSize: 10, position: 'insideTopLeft' }} />}
            {isL && <ReferenceLine y={LEVEL.warning} stroke="#fb923c" strokeDasharray="4 4" label={{ value: 'Warning', fill: '#fb923c', fontSize: 10, position: 'insideTopLeft' }} />}
            {isL && <ReferenceLine y={LEVEL.danger} stroke="#f87171" strokeDasharray="4 4" label={{ value: 'Danger', fill: '#f87171', fontSize: 10, position: 'insideTopLeft' }} />}
            <ReferenceLine x={v.tNow} stroke="#64748b" label={{ value: 'Now', fill: '#94a3b8', fontSize: 11, position: 'top' }} />
            <Area dataKey={key.band} name="Forecast band" stroke="none" fill="#38bdf8" fillOpacity={0.18} isAnimationActive={false} legendType="none" />
            <Line dataKey={key.obs} name="Observed" stroke="#e2e8f0" strokeWidth={2} dot={false} isAnimationActive={false} />
            <Line dataKey={key.fc} name="Forecast" stroke="#38bdf8" strokeWidth={2} strokeDasharray="6 3" dot={false} isAnimationActive={false} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <p className="mt-2 text-xs text-amber-400">Simulation view: illustrative hourly rainfall-runoff response. The validated LSTM supports daily water-level horizons only; discharge is not a trained model output.</p>
    </Card>
  )
}
