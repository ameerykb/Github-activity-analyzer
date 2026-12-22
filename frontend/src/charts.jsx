import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatGrowth, formatMonth, formatNumber, formatPercent } from './format.js'

const tick = { fill: 'var(--text-secondary)', fontSize: 12 }
const axisLine = { stroke: 'var(--axis)' }

function TooltipBox({ title, rows }) {
  return (
    <div className="tooltip">
      <div className="tooltip-title">{title}</div>
      {rows.map((row) => (
        <div className="tooltip-row" key={row.label}>
          {row.color && <span className="line-key" style={{ background: row.color }} />}
          <strong>{row.value}</strong>
          <span>{row.label}</span>
        </div>
      ))}
    </div>
  )
}

export function TrendChart({ months, languages, colors }) {
  return (
    <ResponsiveContainer width="100%" height={340}>
      <LineChart data={months} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--grid)" />
        <XAxis dataKey="month" tickFormatter={formatMonth} tick={tick} axisLine={axisLine} tickLine={false} />
        <YAxis tickFormatter={(v) => `${v}%`} tick={tick} axisLine={false} tickLine={false} width={44} />
        <Tooltip
          cursor={{ stroke: 'var(--axis)' }}
          content={({ active, payload, label }) =>
            active && payload?.length ? (
              <TooltipBox
                title={`${formatMonth(label)} 2025`}
                rows={[...payload]
                  .sort((a, b) => b.value - a.value)
                  .map((p) => ({ label: p.name, value: formatPercent(p.value), color: p.color }))}
              />
            ) : null
          }
        />
        <Legend
          itemSorter={null}
          iconType="plainline"
          formatter={(name) => <span className="legend-text">{name}</span>}
        />
        {languages.map((language) => (
          <Line
            key={language}
            name={language}
            dataKey={(row) => row.shares[language] ?? 0}
            stroke={colors[language]}
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, stroke: 'var(--surface)', strokeWidth: 2 }}
            isAnimationActive={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  )
}

// Bars show the size of the change, so both charts can use the same scale (max).
export function ChangeChart({ rows, max, color }) {
  const data = rows.map((row) => ({
    ...row,
    size: Math.abs(row.growth_pct),
    label: row.is_small ? `${row.language} *` : row.language,
  }))
  return (
    <ResponsiveContainer width="100%" height={rows.length * 34 + 16}>
      <BarChart data={data} layout="vertical" margin={{ top: 0, right: 56, bottom: 0, left: 0 }}>
        <XAxis type="number" hide domain={[0, max]} />
        <YAxis type="category" dataKey="label" tick={tick} axisLine={axisLine} tickLine={false} width={124} interval={0} />
        <Tooltip
          cursor={{ fill: 'var(--hover)' }}
          content={({ active, payload }) => {
            const row = payload?.[0]?.payload
            return active && row ? (
              <TooltipBox
                title={row.is_small ? `${row.language} (small language, may be chance)` : row.language}
                rows={[
                  { label: 'change in share', value: formatGrowth(row.growth_pct) },
                  { label: 'share in Jan–Mar', value: formatPercent(row.early_share_pct, 2) },
                  { label: 'share in Jul–Sep', value: formatPercent(row.late_share_pct, 2) },
                  { label: 'pull requests', value: formatNumber(row.early_prs + row.late_prs) },
                ]}
              />
            ) : null
          }}
        />
        <Bar dataKey="size" barSize={18} radius={[0, 4, 4, 0]} isAnimationActive={false}>
          {data.map((row) => (
            <Cell key={row.language} fill={`var(--${color}${row.is_small ? '-small' : ''})`} />
          ))}
          <LabelList dataKey="growth_pct" position="right" formatter={formatGrowth} fill="var(--text-primary)" fontSize={12} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export function BotShareChart({ rows }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={rows} margin={{ top: 20, right: 8, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--grid)" />
        <XAxis dataKey="month" tickFormatter={formatMonth} tick={tick} axisLine={axisLine} tickLine={false} />
        <YAxis tickFormatter={(v) => `${v}%`} tick={tick} axisLine={false} tickLine={false} width={44} />
        <Tooltip
          cursor={{ fill: 'var(--hover)' }}
          content={({ active, payload }) => {
            const row = payload?.[0]?.payload
            return active && row ? (
              <TooltipBox
                title={`${formatMonth(row.month)} 2025`}
                rows={[
                  { label: 'of all events', value: formatPercent(row.events_share_pct) },
                  { label: 'of opened pull requests', value: formatPercent(row.opened_prs_share_pct) },
                  { label: 'bot events', value: formatNumber(row.events) },
                ]}
              />
            ) : null
          }}
        />
        <Bar dataKey="events_share_pct" fill="var(--series-1)" barSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  )
}
