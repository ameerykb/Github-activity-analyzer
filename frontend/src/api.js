async function get(path) {
  const response = await fetch(`/api${path}`).catch(() => {
    throw new Error('The server did not answer. Check that it is running, then try again.')
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : 'The server had a problem.')
  }
  return response.json()
}

async function loadView(includeBots) {
  const [trends, growing, shrinking, reposByUsers, reposByEvents] = await Promise.all([
    get(`/languages/trends?limit=6&include_bots=${includeBots}`),
    get(`/languages/growth?direction=up&limit=10&include_bots=${includeBots}`),
    get(`/languages/growth?direction=down&limit=5&include_bots=${includeBots}`),
    get(`/repos/top?limit=10&ranked_by=users&include_bots=${includeBots}`),
    get(`/repos/top?limit=10&ranked_by=events&include_bots=${includeBots}`),
  ])
  return { trends, growing, shrinking, repos: { users: reposByUsers, events: reposByEvents } }
}

// The tables are tiny, so load both filter settings at once.
// Switching bots on or off is then instant.
export async function loadAll() {
  const [overview, actors, everyone, people] = await Promise.all([
    get('/overview'),
    get('/bots-vs-humans'),
    loadView(true),
    loadView(false),
  ])
  return { overview, actors, everyone, people }
}
