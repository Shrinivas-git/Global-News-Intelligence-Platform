import { useEffect, useState } from 'react'
import { format } from '../format'
import { countries } from '../mapData'
import Share from './Share'

interface Summary {
  id: string
  category: string
  title: string
  ours: boolean
  sport?: string
  group?: string
}

interface Ranking extends Summary {
  unit: string
  source: string
  method: string
  url?: string
  as_of?: string
  rows: { name: string; value: number | string; year?: string; detail?: string; place?: number }[]
}

// Long categories are split into smaller groups of lists.
const GROUPS: Record<string, Record<string, string[]>> = {
  Economy: {
    'Size and growth': ['gdp', 'gdp-ppp', 'growth', 'manufacturing', 'stocks'],
    'People’s money': ['hdi', 'income', 'income-ppp', 'jobs', 'inflation', 'poverty', 'inequality'],
    'Trade and money flows': ['exports', 'imports', 'reserves', 'fdi', 'remittances', 'debt'],
  },
  Population: {
    Countries: [
      'population', 'population-growth', 'density', 'urban', 'births', 'young', 'old', 'life',
      'migrants',
    ],
    Cities: ['cities', 'dense-cities'],
  },
  Defence: {
    Overall: ['defence-score', 'soldiers', 'satellites'],
    Air: ['fighter-jets', 'combat-aircraft', 'helicopters'],
    Land: ['tanks'],
    Sea: ['carriers', 'destroyers', 'frigates', 'nuclear-subs', 'other-subs', 'launch-cells'],
    Missiles: ['warheads', 'ballistic-range', 'cruise-range', 'cruise-speed'],
  },
  'Health & education': {
    Health: ['health', 'doctors', 'nurses', 'beds', 'doctors-total', 'nurses-total', 'beds-total'],
    'Study and research': ['literacy', 'college', 'researchers', 'research-spend'],
    'Best in India': [
      'india-overall', 'india-engineering', 'india-medical', 'india-universities', 'india-colleges',
      'india-management',
    ],
  },
}

// The group a list belongs to. A list not named above goes in "More".
function groupOf(item: Summary) {
  const groups = GROUPS[item.category]
  if (!groups) return item.group
  return Object.keys(groups).find((name) => groups[name].includes(item.id)) ?? 'More'
}

// In the order the groups name them, with any others at the end.
function arrange(list: Summary[]) {
  const order = Object.values(GROUPS).flatMap((groups) => Object.values(groups).flat())
  const at = (id: string) => (order.includes(id) ? order.indexOf(id) : order.length)
  return list.map((item) => ({ ...item, group: groupOf(item) })).sort((a, b) => at(a.id) - at(b.id))
}

const onMap = new Set(countries.features.map((country) => country.properties.name))
// The number inside a value, for the length of its bar. Text has none.
function amount(value: number | string) {
  if (typeof value === 'number') return Math.max(0, value)
  return Number(/\d*\.?\d+/.exec(value.replaceAll(',', ''))?.[0] ?? 0)
}

async function getJson<T>(url: string, signal: AbortSignal) {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return (await response.json()) as T
}

// Give it key={id}, so a new ranking starts at the top ten.
function Table({ id, onCountry }: { id: string; onCountry: (name: string) => void }) {
  const [ranking, setRanking] = useState<Ranking>()
  const [failed, setFailed] = useState(false)
  const [all, setAll] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    getJson<Ranking>(`/api/rankings/${id}`, controller.signal)
      .then(setRanking)
      .catch(() => !controller.signal.aborted && setFailed(true))
    return () => controller.abort()
  }, [id])

  if (!ranking)
    return <p className="panel-copy">{failed ? 'Could not load this ranking.' : 'Loading…'}</p>

  const largest = Math.max(0, ...ranking.rows.map((row) => amount(row.value)))

  // India is always shown, with its true place.
  const rows = ranking.rows
    .map((row, index) => ({ ...row, place: row.place ?? index + 1 }))
    .filter((row, index) => all || index < 10 || row.name === 'India')

  return (
    <>
      <div className="rank-head">
        <h3>{ranking.title}</h3>
        <Share />
      </div>
      {ranking.ours && (
        <p className="rank-ours">
          <strong>Orbivect’s view.</strong> Our own ranking, not an official one. {ranking.method}
        </p>
      )}
      {!ranking.ours && ranking.method && <p className="profile-source">{ranking.method}</p>}
      <ol className="rank-list">
        {rows.map((row) => (
          <li
            key={`${row.place}-${row.name}`}
            style={{ '--share': largest ? amount(row.value) / largest : 0 } as React.CSSProperties}
            className={
              row.name === 'India' || /\bIndia\b/.test(row.detail ?? '') ? 'rank-india' : undefined
            }
          >
            <b>{row.place}</b>
            {onMap.has(row.name) ? (
              <button type="button" onClick={() => onCountry(row.name)}>
                {row.name}
              </button>
            ) : (
              <span>{row.name}</span>
            )}
            <em>
              {format(row.value, ranking.unit)}
              {row.year && <small> {row.year}</small>}
            </em>
            {row.detail && <small className="rank-detail">{row.detail}</small>}
          </li>
        ))}
      </ol>
      {ranking.rows.length > 10 && (
        <button type="button" className="secondary-button" onClick={() => setAll(!all)}>
          {all ? 'Show top 10' : `Show all ${ranking.rows.length}`}
        </button>
      )}
      {ranking.source === 'ICC' && (
        <p className="profile-source">
          Official ICC ranking{ranking.as_of && `, as of ${ranking.as_of}`}, as listed on Wikipedia.
          The number is the rating.{' '}
          <a href={ranking.url} target="_blank" rel="noreferrer">
            See ICC’s site
          </a>
          .
        </p>
      )}
      {ranking.source && ranking.source !== 'ICC' && (
        <p className="profile-source">
          Data:{' '}
          {ranking.url ? (
            <a href={ranking.url} target="_blank" rel="noreferrer">
              {ranking.source}
            </a>
          ) : (
            ranking.source
          )}{' '}
          (
          {ranking.source === 'UNDP' ? (
            <a href="https://creativecommons.org/licenses/by/3.0/igo/" target="_blank" rel="noreferrer">
              CC BY 3.0 IGO
            </a>
          ) : ranking.source === 'World Bank' ? (
            'CC BY 4.0'
          ) : (
            'CC BY-SA'
          )}
          ).
        </p>
      )}
    </>
  )
}

function Rankings({ onCountry }: { onCountry: (name: string) => void }) {
  const [list, setList] = useState<Summary[]>([])
  const [category, setCategory] = useState('Economy')
  // A shared link names the list to open.
  const [chosen, setChosen] = useState(
    () => new URLSearchParams(window.location.search).get('list') ?? 'gdp',
  )
  const [sport, setSport] = useState('Cricket')
  const [group, setGroup] = useState('Test')

  useEffect(() => {
    const controller = new AbortController()
    getJson<{ rankings: Summary[] }>('/api/rankings', controller.signal)
      .then((data) => {
        const all = arrange(data.rankings)
        const wanted = new URLSearchParams(window.location.search).get('list')
        const found = all.find((item) => item.id === wanted)
        if (found) {
          setCategory(found.category)
          if (found.category === 'Sports') {
            setSport(found.sport!)
            setGroup(found.group!)
          }
        } else setChosen('gdp')
        setList(all)
      })
      .catch(() => {})
    return () => controller.abort()
  }, [])

  // The address follows the list on screen, so it can be shared.
  const title = list.find((item) => item.id === chosen)?.title
  useEffect(() => {
    if (!title) return
    window.history.replaceState(null, '', `/rankings?list=${chosen}`)
    document.title = `${title} · Orbivect`
  }, [chosen, title])

  if (!list.length) return null
  const categories = [...new Set(list.map((item) => item.category))]
  const inCategory = list.filter((item) => item.category === category)
  const unique = (values: (string | undefined)[]) => [...new Set(values.filter(Boolean))] as string[]
  const sports = unique(inCategory.map((item) => item.sport))
  const groups = unique(inCategory.filter((item) => item.sport === sport).map((item) => item.group))
  // Sports have their own groups, one set for each sport.
  const parts = unique(inCategory.map((item) => item.group))
  const part = inCategory.find((item) => item.id === chosen)?.group
  const shown = sports.length
    ? inCategory.filter((item) => item.sport === sport && item.group === group)
    : inCategory.filter((item) => item.group === part)

  const openSport = (name: string, wanted?: string) => {
    const lists = list.filter((item) => item.sport === name)
    const first = lists.find((item) => item.group === wanted) ?? lists[0]
    setSport(name)
    setGroup(first.group!)
    setChosen(first.id)
  }

  return (
    <section className="rankings" id="rankings">
      <p className="eyebrow">Rankings</p>
      <h2>How countries compare</h2>
      <div className="chips" role="group" aria-label="Category">
        {categories.map((name) => (
          <button
            key={name}
            type="button"
            className={name === category ? 'chip chip-on' : 'chip'}
            aria-pressed={name === category}
            onClick={() => {
              setCategory(name)
              if (name === 'Sports') openSport('Cricket', 'Test')
              else setChosen(list.find((item) => item.category === name)!.id)
            }}
          >
            {name}
          </button>
        ))}
      </div>
      {sports.length > 0 && (
        <>
          <div className="chips rank-sports" role="group" aria-label="Sport">
            {sports.map((name) => (
              <button
                key={name}
                type="button"
                className={name === sport ? 'chip chip-on' : 'chip'}
                aria-pressed={name === sport}
                onClick={() => openSport(name)}
              >
                {name}
              </button>
            ))}
          </div>
          {groups.length > 1 && (
            <div className="rank-choices" role="group" aria-label="Format or group">
              {groups.map((name) => (
                <button
                  key={name}
                  type="button"
                  aria-pressed={name === group}
                  onClick={() => openSport(sport, name)}
                >
                  {name}
                </button>
              ))}
            </div>
          )}
        </>
      )}
      {sports.length === 0 && parts.length > 1 && (
        <div className="chips rank-sports" role="group" aria-label="Group">
          {parts.map((name) => (
            <button
              key={name}
              type="button"
              className={name === part ? 'chip chip-on' : 'chip'}
              aria-pressed={name === part}
              onClick={() => setChosen(inCategory.find((item) => item.group === name)!.id)}
            >
              {name}
            </button>
          ))}
        </div>
      )}
      <div className="rank-choices" role="group" aria-label="Ranking">
        {shown.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-pressed={item.id === chosen}
            onClick={() => setChosen(item.id)}
          >
            {item.title}
          </button>
        ))}
      </div>
      <Table key={chosen} id={chosen} onCountry={onCountry} />
    </section>
  )
}

export default Rankings
