import { useEffect, useMemo, useState } from 'react'
import { loadAll } from './api.js'
import { BotShareChart, ChangeChart, TrendChart } from './charts.jsx'
import { formatCompact, formatGrowth, formatMonth, formatNumber, formatPercent } from './format.js'

const SERIES = [1, 2, 3, 4, 5, 6, 7, 8].map((n) => `var(--series-${n})`)
const OTHER = 'var(--text-secondary)'

const unique = (list) => [...new Set(list)]

// One row per month: { month, shares: { Python: 14.2, ... } }
function toMonths(trends) {
  const months = new Map()
  for (const { month, language, share_pct } of trends) {
    if (!months.has(month)) months.set(month, { month, shares: {} })
    months.get(month).shares[language] = share_pct
  }
  return [...months.values()]
}

// A language keeps its color when the bots filter changes.
function pickColors(data) {
  const languages = unique([...data.everyone.trends, ...data.people.trends].map((r) => r.language))
  return Object.fromEntries(languages.map((name, i) => [name, SERIES[i] ?? OTHER]))
}

function DataTable({ columns, rows }) {
  return (
    <details>
      <summary>Show as a table</summary>
      <div className="scroll">
        <table>
          <thead>
            <tr>{columns.map((c) => <th key={c.label} className={c.text ? '' : 'number'}>{c.label}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map((row, i) => (
              <tr key={i}>
                {columns.map((c) => <td key={c.label} className={c.text ? '' : 'number'}>{c.value(row)}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

function Card({ title, note, children }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      <p className="note">{note}</p>
      {children}
    </section>
  )
}

function Tile({ label, value }) {
  return (
    <div className="tile">
      <div className="tile-label">{label}</div>
      <div className="tile-value">{value}</div>
    </div>
  )
}

function SmallNote({ rows, color }) {
  if (!rows.some((r) => r.is_small)) return null
  return (
    <p className="small-note">
      <span className="swatch" style={{ background: `var(--${color}-small)` }} />* small language, may be chance
    </p>
  )
}

function LanguageChanges({ growing, shrinking, who }) {
  const all = [...growing, ...shrinking]
  const max = Math.max(...all.map((r) => Math.abs(r.growth_pct)))
  return (
    <Card
      title="Fastest growing languages"
      note={`How much each language's share changed from Jan–Mar to Jul–Sep. Very small languages are left out. ${who}`}
    >
      {growing.length ? <ChangeChart rows={growing} max={max} color="up" /> : <p>No language grew in this view.</p>}
      <SmallNote rows={growing} color="up" />
      {shrinking.length > 0 && (
        <>
          <h3>Losing the most share</h3>
          <ChangeChart rows={shrinking} max={max} color="down" />
          <SmallNote rows={shrinking} color="down" />
        </>
      )}
      <DataTable
        rows={all}
        columns={[
          { label: 'Language', text: true, value: (r) => (r.is_small ? `${r.language} *` : r.language) },
          { label: 'Jan–Mar', value: (r) => formatPercent(r.early_share_pct, 2) },
          { label: 'Jul–Sep', value: (r) => formatPercent(r.late_share_pct, 2) },
          { label: 'Change', value: (r) => formatGrowth(r.growth_pct) },
          { label: 'Pull requests', value: (r) => formatNumber(r.early_prs + r.late_prs) },
        ]}
      />
    </Card>
  )
}

function Repos({ repos }) {
  const [rankedBy, setRankedBy] = useState('users')
  const rows = repos[rankedBy]
  const most = Math.max(...rows.map((r) => r[rankedBy]))
  return (
    <div className="scroll">
      <label className="select">
        Rank by{' '}
        <select value={rankedBy} onChange={(e) => setRankedBy(e.target.value)}>
          <option value="users">different users</option>
          <option value="events">number of events</option>
        </select>
      </label>
      {rankedBy === 'events' && (
        <p className="note">Most of these repositories are run by one account with an automatic script.</p>
      )}
      <table className="repos">
        <thead>
          <tr>
            <th>Repository</th>
            <th className="number">Events</th>
            <th className="number">Users</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.repo_id}>
              <td>
                <a href={`https://github.com/${r.repo_name}`} target="_blank" rel="noreferrer">{r.repo_name}</a>
                <div className="meter" style={{ width: `${(100 * r[rankedBy]) / most}%` }} />
              </td>
              <td className="number">{formatNumber(r.events)}</td>
              <td className="number">{formatNumber(r.users)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Dashboard({ data }) {
  const [includeBots, setIncludeBots] = useState(false)
  const colors = useMemo(() => pickColors(data), [data])
  const view = includeBots ? data.everyone : data.people
  const months = useMemo(() => toMonths(view.trends), [view])
  const languages = Object.keys(colors).filter((name) => view.trends.some((r) => r.language === name))
  const bots = data.actors.filter((r) => r.actor_type === 'bot')
  const who = includeBots ? 'People and bots.' : 'People only.'

  return (
    <>
      <div className="tiles">
        <Tile label="Events in the sample" value={formatCompact(data.overview.events)} />
        <Tile label="Pull requests opened" value={formatCompact(data.overview.opened_prs)} />
        <Tile label="Events made by bots" value={formatPercent(data.overview.bot_events_share_pct)} />
      </div>

      <div className="filters">
        <label className="switch">
          <input type="checkbox" role="switch" checked={includeBots} onChange={(e) => setIncludeBots(e.target.checked)} />
          <span className="track" aria-hidden="true" />
          Include bots
        </label>
        <span className="note">Changes language trends, fastest growing languages and top repositories.</span>
      </div>

      <Card title="Language trends" note={`Share of opened pull requests, by the main language of the repository. ${who}`}>
        {includeBots && (
          <p className="note">
            In September one bot, Dependabot, opened a very large number of pull requests in JavaScript repositories.
            That explains the jump.
          </p>
        )}
        <TrendChart months={months} languages={languages} colors={colors} />
        <DataTable
          rows={months}
          columns={[
            { label: 'Month', text: true, value: (r) => formatMonth(r.month) },
            ...languages.map((name) => ({ label: name, value: (r) => formatPercent(r.shares[name] ?? 0) })),
          ]}
        />
      </Card>

      <div className="columns">
        <LanguageChanges growing={view.growing} shrinking={view.shrinking} who={who} />

        <Card title="Top repositories" note={`Users are accounts that did more than give the repository a star. ${who}`}>
          <Repos repos={view.repos} />
        </Card>
      </div>

      <Card title="How much activity comes from bots?" note="Bot share of all events in each month. The bots filter does not change this chart.">
        <BotShareChart rows={bots} />
        <DataTable
          rows={bots}
          columns={[
            { label: 'Month', text: true, value: (r) => formatMonth(r.month) },
            { label: 'Bot events', value: (r) => formatNumber(r.events) },
            { label: 'Share of events', value: (r) => formatPercent(r.events_share_pct) },
            { label: 'Share of opened pull requests', value: (r) => formatPercent(r.opened_prs_share_pct) },
          ]}
        />
      </Card>
    </>
  )
}

export default function App() {
  const [state, setState] = useState({ status: 'loading' })

  const load = () => {
    setState({ status: 'loading' })
    loadAll()
      .then((data) => setState({ status: data.overview ? 'ready' : 'empty', data }))
      .catch((error) => setState({ status: 'error', message: error.message }))
  }
  useEffect(load, [])

  return (
    <main>
      <header>
        <h1>GitHub Activity Analyzer</h1>
        <p>What people and bots did in public GitHub repositories, January to September 2025.</p>
        <p className="sample">
          <strong>This is a sample, not all of GitHub.</strong> It covers four hours (00:00, 06:00, 12:00 and 18:00 UTC)
          on the second Wednesday of each month. Data from{' '}
          <a href="https://www.gharchive.org/" target="_blank" rel="noreferrer">GH Archive</a>.
        </p>
        <p className="sample">
          <strong>Good to know.</strong> GH Archive missed many events from 23 May 2025, so compare shares (%), not
          totals. Python’s rise is partly linked to AI coding tools.
        </p>
      </header>

      {state.status === 'loading' && <p role="status">Loading…</p>}
      {state.status === 'empty' && <p role="status">The database is empty. Load the summary tables first.</p>}
      {state.status === 'error' && (
        <div role="alert" className="card">
          <p>Could not load the data. {state.message}</p>
          <button type="button" onClick={load}>Try again</button>
        </div>
      )}
      {state.status === 'ready' && <Dashboard data={state.data} />}
    </main>
  )
}
