import { ComposedChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceLine, ResponsiveContainer, Cell } from 'recharts'
import { Card } from './ui'
import { fmtHour, fmtTime } from '../data'

export default function RainfallChart({ v }) {
  return (
    <Card title="Rainfall (mm/h)" right="observed · forecast">
      <div className="h-48">
        <ResponsiveContainer>
          <ComposedChart data={v.chart} margin={{ top: 4, right: 12, bottom: 0, left: -8 }}>
            <CartesianGrid stroke="#1e293b" vertical={false} />
            <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']} tickFormatter={fmtHour} tick={{ fill: '#94a3b8', fontSize: 11 }} minTickGap={50} />
            <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8, fontSize: 12 }} labelFormatter={fmtTime} formatter={(x) => [`${Number(x).toFixed(1)} mm/h`, 'Rainfall']} />
            <ReferenceLine x={v.tNow} stroke="#64748b" />
            <Bar dataKey="rain" isAnimationActive={false}>
              {v.chart.map((p, i) => <Cell key={i} fill={p.isFc ? '#38bdf8' : '#2563eb'} fillOpacity={p.isFc ? 0.55 : 0.95} />)}
            </Bar>
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </Card>
  )
}
