import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, usePlotArea } from 'recharts'
import { colorOf, useMedia } from './data.js'
import { formatGrowth, formatMonth, formatPercent } from './format.js'

const LABEL_GAP = 19
const tick = { fill: 'var(--text-soft)', fontSize: 13 }

// Names at the end of each line. Labels that would overlap are moved apart.
function EndLabels({ row, languages, max, spotlight, compact }) {
  const plot = usePlotArea()
  if (!plot) return null
  const labels = languages
    .map((name) => ({ name, value: row.shares[name] ?? 0 }))
    .sort((a, b) => b.value - a.value)
    .map((l) => ({ ...l, y: plot.y + plot.height * (1 - l.value / max) }))
  labels.forEach((l, i) => { l.at = i ? Math.max(l.y, labels[i - 1].at + LABEL_GAP) : l.y })
  const over = labels.at(-1).at - (plot.y + plot.height - 2)
  if (over > 0) {
    labels.at(-1).at -= over
    for (let i = labels.length - 2; i >= 0; i--) labels[i].at = Math.min(labels[i].at, labels[i + 1].at - LABEL_GAP)
  }
  const x = plot.x + plot.width
  return (
    <g className="end-labels">
      {labels.map((l) => (
        <g key={l.name} opacity={spotlight && spotlight !== l.name ? 0.3 : 1}>
          <path d={`M${x + 1},${l.y}L${x + 9},${l.at}`} stroke={colorOf(l.name)} strokeWidth="1.5" fill="none" />
          <text dy="0.35em" style={{ transform: `translate(${x + 13}px, ${l.at}px)` }}>
            {l.name}{!compact && <tspan className="num" dx="6">{formatPercent(l.value)}</tspan>}
          </text>
        </g>
      ))}
    </g>
  )
}

export function TrendChart({ view, height = 380, spotlight = null }) {
  const phone = useMedia('(max-width: 640px)')
  const { months, languages } = view
  const highest = Math.max(...months.flatMap((m) => Object.values(m.shares)))
  const step = highest > 25 ? 15 : 5
  const max = Math.ceil(highest / step) * step
  const ticks = Array.from({ length: max / step + 1 }, (_, i) => i * step)
  return (
    <div className="trend">
      <ResponsiveContainer width="100%" height={phone ? 320 : height}>
        <LineChart data={months} margin={{ top: 10, right: phone ? 84 : 142, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="month" tickFormatter={formatMonth} interval={phone ? 1 : 0} tick={tick} axisLine={{ stroke: 'var(--axis)' }} tickLine={false} height={28} tickMargin={8} />
          <YAxis domain={[0, max]} ticks={ticks} tickFormatter={(v) => `${v}%`} tick={tick} axisLine={false} tickLine={false} width={40} />
          <Tooltip
            cursor={{ stroke: 'var(--axis)' }}
            isAnimationActive={false}
            content={({ active, payload, label }) =>
              active && payload?.length ? (
                <div className="tooltip">
                  <div>{formatMonth(label)} 2025</div>
                  {[...payload].sort((a, b) => b.value - a.value).map((p) => (
                    <div className="tooltip-row" key={p.name}>
                      <i style={{ background: p.color }} />{p.name}<span className="num">{formatPercent(p.value)}</span>
                    </div>
                  ))}
                </div>
              ) : null
            }
          />
          {languages.map((name) => (
            <Line
              key={name}
              name={name}
              dataKey={(row) => row.shares[name] ?? 0}
              stroke={colorOf(name)}
              strokeOpacity={spotlight && spotlight !== name ? 0.2 : 1}
              strokeWidth={spotlight === name ? 4 : 2.5}
              strokeLinecap="round"
              strokeLinejoin="round"
              dot={false}
              activeDot={{ r: 4.5, stroke: 'var(--surface)', strokeWidth: 2 }}
              isAnimationActive={false}
            />
          ))}
          <EndLabels row={months.at(-1)} languages={languages} max={max} spotlight={spotlight} compact={phone} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

const digits = (r) => (r.early_share_pct < 1 ? 2 : 1)
// One row per language: name, bar, change, and the two shares it comes from.
export function Changes({ rows, max, spotlight }) {
  return (
    <ul className="changes">
      {rows.map((r) => (
        <li key={r.language} className={r.is_small ? 'small' : ''} style={{ '--c': colorOf(r.language), opacity: spotlight && spotlight !== r.language ? 0.45 : 1 }}>
          <span className="name">{r.language}{r.is_small && ' *'}</span>
          <span className="bar-box"><span className="bar" style={{ width: `${(100 * Math.abs(r.growth_pct)) / max}%` }} /></span>
          <span className="num change">{formatGrowth(r.growth_pct)}</span>
          <span className="num shares">{formatPercent(r.early_share_pct, digits(r))} to {formatPercent(r.late_share_pct, digits(r))}</span>
        </li>
      ))}
    </ul>
  )
}
export const biggest = (view) => Math.max(...[...view.growing, ...view.shrinking].map((r) => Math.abs(r.growth_pct)))
export const SmallNote = ({ rows }) =>
  rows.some((r) => r.is_small) ? <p className="small-note"><i aria-hidden="true" />* small language, may be chance</p> : null

export function BotMonths({ rows }) {
  const most = Math.max(...rows.map((r) => r.events_share_pct))
  return (
    <ol className="bot-months">
      {rows.map((r) => (
        <li key={r.month}>
          <span className="num">{Math.round(r.events_share_pct)}%</span>
          <span className="column" style={{ '--part': r.events_share_pct / most }} />
          <span>{formatMonth(r.month)}</span>
        </li>
      ))}
    </ol>
  )
}
