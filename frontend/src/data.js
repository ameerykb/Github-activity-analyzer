import { useEffect, useMemo, useState } from 'react'
import { loadAll } from './api.js'
import { formatPercent } from './format.js'

// Every chart takes its language colors from here. Languages that are not in
// the trend chart all share one neutral color, so no color ever means two things.
const KEYS = { TypeScript: 'ts', Python: 'py', JavaScript: 'js', Java: 'java', HTML: 'html', Go: 'go' }
export const colorOf = (language) => `var(--${KEYS[language] ?? 'other'})`

const longMonth = new Intl.DateTimeFormat('en', { month: 'long', timeZone: 'UTC' })
const nameMonth = (date) => longMonth.format(new Date(date))

function toMonths(trends) {
  const months = new Map()
  for (const { month, language, share_pct } of trends) {
    if (!months.has(month)) months.set(month, { month, shares: {} })
    months.get(month).shares[language] = share_pct
  }
  return [...months.values()]
}

// The main finding, in one sentence. It changes with the bots switch.
function findMain(months, includeBots) {
  const [first, before, last] = [months[0], months.at(-2), months.at(-1)]
  const top = Object.entries(last.shares).sort((a, b) => b[1] - a[1])[0][0]
  const share = (row) => formatPercent(row.shares[top] ?? 0)
  if (includeBots) {
    return `With bots counted, ${top} jumps from ${share(before)} of new pull requests in ${nameMonth(before.month)} to ${share(last)} in ${nameMonth(last.month)}, because of one bot.`
  }
  return `${top} leads new pull requests, and its share grew from ${share(first)} in ${nameMonth(first.month)} to ${share(last)} in ${nameMonth(last.month)}.`
}

export function useDashboard() {
  const [state, setState] = useState({ status: 'loading' })
  const [includeBots, setIncludeBots] = useState(false)
  const load = () => {
    setState({ status: 'loading' })
    loadAll()
      .then((data) => setState({ status: data.overview ? 'ready' : 'empty', data }))
      .catch((error) => setState({ status: 'error', message: error.message }))
  }
  useEffect(load, [])

  const ready = useMemo(() => {
    if (state.status !== 'ready') return null
    const { data } = state
    const view = includeBots ? data.everyone : data.people
    const months = toMonths(view.trends)
    const last = months.at(-1).shares
    return {
      ...view,
      months,
      languages: Object.keys(last).sort((a, b) => last[b] - last[a]),
      finding: findMain(months, includeBots),
      overview: data.overview,
      botMonths: data.actors.filter((r) => r.actor_type === 'bot'),
      who: includeBots ? 'People and bots.' : 'People only.',
    }
  }, [state, includeBots])

  return { ...state, load, includeBots, setIncludeBots, view: ready }
}

export function useMedia(query) {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches)
  useEffect(() => {
    const media = window.matchMedia(query)
    const update = () => setMatches(media.matches)
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [query])
  return matches
}
