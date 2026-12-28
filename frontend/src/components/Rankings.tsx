import { useEffect, useState } from 'react'
import { countries } from '../mapData'

interface Summary {
  id: string
  category: string
  title: string
  ours: boolean
}

interface Ranking extends Summary {
  unit: string
  source: string
  method: string
  rows: { name: string; value: number | string; year?: string; detail?: string }[]
}

const onMap = new Set(countries.features.map((country) => country.properties.name))
const short = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 2 })
const plain = new Intl.NumberFormat('en', { maximumFractionDigits: 1 })

function format(value: number | string, unit: string) {
  if (typeof value === 'string') return value
  if (unit === 'money') return `$${short.format(value)}`
  if (unit === 'number') return short.format(value)
  if (unit === 'percent') return `${plain.format(value)}%`
  if (unit === 'years') return `${plain.format(value)} years`
  if (unit === 'km2') return `${short.format(value)} km²`
  if (unit === 'tonnes') return `${short.format(value)} tonnes`
  if (unit === 'co2') return `${plain.format(value)} t`
  return plain.format(value)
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

  // India is always shown, with its true place.
  const rows = ranking.rows
    .map((row, index) => ({ ...row, place: index + 1 }))
    .filter((row) => all || row.place <= 10 || row.name === 'India')

  return (
    <>
      <h3>{ranking.title}</h3>
      {ranking.ours && (
        <p className="rank-ours">
          <strong>Orbivect’s view.</strong> Our own ranking, not an official one. {ranking.method}
        </p>
      )}
      <ol className="rank-list">
        {rows.map((row) => (
          <li key={row.name} className={row.name === 'India' ? 'rank-india' : undefined}>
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
      {ranking.source && (
        <p className="profile-source">
          Data: {ranking.source} ({ranking.source === 'World Bank' ? 'CC BY 4.0' : 'CC BY-SA'}).
        </p>
      )}
    </>
  )
}

function Rankings({ onCountry }: { onCountry: (name: string) => void }) {
  const [list, setList] = useState<Summary[]>([])
  const [category, setCategory] = useState('Economy')
  const [chosen, setChosen] = useState('gdp')

  useEffect(() => {
    const controller = new AbortController()
    getJson<{ rankings: Summary[] }>('/api/rankings', controller.signal)
      .then((data) => setList(data.rankings))
      .catch(() => {})
    return () => controller.abort()
  }, [])

  if (!list.length) return null
  const categories = [...new Set(list.map((item) => item.category))]
  const inCategory = list.filter((item) => item.category === category)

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
              setChosen(list.find((item) => item.category === name)!.id)
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <div className="rank-choices" role="group" aria-label="Ranking">
        {inCategory.map((item) => (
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
