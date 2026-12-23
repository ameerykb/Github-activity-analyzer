import { useState } from 'react'
import { BotMonths, Changes, SmallNote, TrendChart, biggest } from './charts.jsx'
import { colorOf, useDashboard } from './data.js'
import { formatNumber, formatPercent } from './format.js'
import { BotSwitch, BotTable, ChangeTable, DependabotNote, GoodToKnow, Repos, SampleNote, TrendTable } from './parts.jsx'

const round = (share) => Number(share.toFixed(1))

// Pick a language to follow it through every chart.
function LanguagePicker({ view, picked, onPick }) {
  const [first, last] = [view.months[0].shares, view.months.at(-1).shares]
  return (
    <ul className="picker wide" aria-label="Follow one language">
      {view.languages.map((name) => {
        // Use the rounded shares, so the change matches the numbers people see.
        const points = round(last[name]) - round(first[name] ?? 0)
        return (
          <li key={name}>
            <button type="button" aria-pressed={picked === name} onClick={() => onPick(picked === name ? null : name)} style={{ '--c': colorOf(name) }}>
              <span className="picker-name"><i aria-hidden="true" />{name}</span>
              <span className="num share">{formatPercent(last[name])}</span>
              <span className="since">{Math.abs(points) < 0.05 ? 'no change' : `${points < 0 ? 'down' : 'up'} ${Math.abs(points).toFixed(1)} points`} since January</span>
            </button>
          </li>
        )
      })}
    </ul>
  )
}

// Shown while loading, or when there is no data to show.
function Waiting({ status, message, load }) {
  return (
    <>
      <header><div className="wrap"><p className="brand">GitHub Activity Analyzer</p></div></header>
      <main className="wrap">
        {status === 'error' ? (
          <section className="wide" role="alert">
            <h1>Could not load the data</h1>
            <p>{message}</p>
            <button type="button" onClick={load}>Try again</button>
          </section>
        ) : (
          <section className="wide" role="status">
            <p>{status === 'empty' ? 'The database is empty. Load the summary tables first.' : 'Loading…'}</p>
          </section>
        )}
      </main>
    </>
  )
}

export default function App() {
  const { view, includeBots, setIncludeBots, ...state } = useDashboard()
  const [picked, setPicked] = useState(null)
  if (!view) return <Waiting {...state} />
  const max = biggest(view)
  const inChanges = (rows) => (rows.some((r) => r.language === picked) ? picked : null)
  return (
    <>
      <header>
        <div className="wrap">
          <div className="top"><p className="brand">GitHub Activity Analyzer</p><BotSwitch checked={includeBots} onChange={setIncludeBots} /></div>
          <h1 aria-live="polite">{view.finding}</h1>
          <p className="totals">
            Based on a sample of {formatNumber(view.overview.events)} events and {formatNumber(view.overview.opened_prs)} opened pull
            requests, January to September 2025.
          </p>
        </div>
      </header>
      <main className="wrap">
        <LanguagePicker view={view} picked={picked} onPick={setPicked} />

        <section className="wide">
          <h2>Language trends</h2>
          <p className="note">Share of opened pull requests, by the main language of the repository. {view.who}</p>
          {includeBots && <p className="note"><DependabotNote /></p>}
          <TrendChart view={view} spotlight={view.languages.includes(picked) ? picked : null} />
          <TrendTable view={view} />
        </section>

        <div className="notes wide">
          <p><SampleNote /></p>
          <p><GoodToKnow /></p>
        </div>

        <div className="stack">
          <section className="gains">
            <h2>Growing fastest</h2>
            <p className="note">Change in share, Jan–Mar to Jul–Sep, worked out before rounding. Very small languages are left out. {view.who}</p>
            <Changes rows={view.growing} max={max} spotlight={inChanges(view.growing)} />
            <SmallNote rows={view.growing} />
            <ChangeTable rows={view.growing} />
          </section>
          <section className="bots">
            <h2>Bots made {formatPercent(view.overview.bot_events_share_pct)} of all events</h2>
            <p className="note">Bot share of all events in each month. The bots switch does not change this chart.</p>
            <BotMonths rows={view.botMonths} />
            <BotTable rows={view.botMonths} />
          </section>
        </div>
        <div className="stack">
          <section className="losses">
            <h2>Losing the most share</h2>
            <p className="note">The same months and the same scale. {view.who}</p>
            <Changes rows={view.shrinking} max={max} spotlight={inChanges(view.shrinking)} />
            <SmallNote rows={view.shrinking} />
            <ChangeTable rows={view.shrinking} />
          </section>
          <section>
            <h2>Top repositories</h2>
            <p className="note">Users are accounts that did more than give the repository a star. {view.who}</p>
            <Repos repos={view.repos} />
          </section>
        </div>
      </main>
    </>
  )
}
