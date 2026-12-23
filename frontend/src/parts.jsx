import { useState } from 'react'
import { formatGrowth, formatMonth, formatNumber, formatPercent } from './format.js'

export const SampleNote = () => (
  <>
    <strong>This is a sample, not all of GitHub.</strong> It covers four hours (00:00, 06:00, 12:00 and 18:00 UTC) on the
    second Wednesday of each month. Data from{' '}
    <a href="https://www.gharchive.org/" target="_blank" rel="noreferrer">GH Archive</a>.
  </>
)
export const GoodToKnow = () => (
  <>
    <strong>Good to know.</strong> GH Archive missed many events from 23 May 2025, so compare shares (%), not totals.
    Python’s rise is partly linked to AI coding tools.
  </>
)
export const DependabotNote = () => (
  <>
    In September one bot, Dependabot, opened a very large number of pull requests in JavaScript repositories. That
    explains the jump.
  </>
)

export function BotSwitch({ checked, onChange }) {
  return (
    <label className="switch">
      <input type="checkbox" role="switch" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span className="track" aria-hidden="true" />
      Include bots
    </label>
  )
}

export function Repos({ repos }) {
  const [rankedBy, setRankedBy] = useState('users')
  const rows = repos[rankedBy]
  const most = Math.max(...rows.map((r) => r[rankedBy]))
  return (
    <>
      <label className="select">
        Rank by{' '}
        <select value={rankedBy} onChange={(e) => setRankedBy(e.target.value)}>
          <option value="users">different users</option>
          <option value="events">number of events</option>
        </select>
      </label>
      {rankedBy === 'events' && <p className="note">Most of these repositories are run by one account with an automatic script.</p>}
      <table className="repos">
        <thead><tr><th>Repository</th><th className="right">Users</th><th className="right">Events</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.repo_id}>
              <td>
                <a href={`https://github.com/${r.repo_name}`} target="_blank" rel="noreferrer">{r.repo_name}</a>
                <span className="meter" style={{ width: `${(100 * r[rankedBy]) / most}%` }} />
              </td>
              <td className="right num">{formatNumber(r.users)}</td>
              <td className="right num">{formatNumber(r.events)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}

function DataTable({ columns, rows }) {
  return (
    <details>
      <summary>Show as a table</summary>
      <div className="scroll">
        <table>
          <thead><tr>{columns.map(([label], i) => <th key={label} className={i ? 'right' : ''}>{label}</th>)}</tr></thead>
          <tbody>
            {rows.map((row, r) => <tr key={r}>{columns.map(([label, value], i) => <td key={label} className={i ? 'right num' : ''}>{value(row)}</td>)}</tr>)}
          </tbody>
        </table>
      </div>
    </details>
  )
}
export const TrendTable = ({ view }) => (
  <DataTable rows={view.months} columns={[['Month', (r) => formatMonth(r.month)], ...view.languages.map((n) => [n, (r) => formatPercent(r.shares[n] ?? 0)])]} />
)
export const ChangeTable = ({ rows }) => (
  <DataTable rows={rows} columns={[
    ['Language', (r) => (r.is_small ? `${r.language} *` : r.language)],
    ['Jan–Mar', (r) => formatPercent(r.early_share_pct, 2)],
    ['Jul–Sep', (r) => formatPercent(r.late_share_pct, 2)],
    ['Change', (r) => formatGrowth(r.growth_pct)],
    ['Pull requests', (r) => formatNumber(r.early_prs + r.late_prs)],
  ]} />
)
export const BotTable = ({ rows }) => (
  <DataTable rows={rows} columns={[
    ['Month', (r) => formatMonth(r.month)],
    ['Bot events', (r) => formatNumber(r.events)],
    ['Share of events', (r) => formatPercent(r.events_share_pct)],
    ['Share of opened pull requests', (r) => formatPercent(r.opened_prs_share_pct)],
  ]} />
)
