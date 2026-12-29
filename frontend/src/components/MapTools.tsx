import { useEffect, useState } from 'react'
import { format } from '../format'
import { countries } from '../mapData'
import type { MapRanking } from './WorldMap'

interface Choice {
  id: string
  category: string
  title: string
  sport?: string
}

interface Ranking {
  title: string
  unit: string
  rows: { name: string; value: number | string; place?: number }[]
}

// Lists about teams, players, cities, colleges or weapons cannot colour countries.
const notCountries = /^(india-|cities$|dense-cities$|ballistic-range$|cruise-)/
const onMap = new Set(countries.features.map((country) => country.properties.name))

// The last seven days (UTC, like the news dates), oldest first.
function lastWeek() {
  return Array.from({ length: 7 }, (_, index) =>
    new Date(Date.now() - (6 - index) * 86400000).toISOString().slice(0, 10),
  )
}

const dayName = new Intl.DateTimeFormat('en', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})

interface MapToolsProps {
  onRanking: (ranking: MapRanking | undefined) => void
  /** YYYY-MM-DD, or '' for all the news. */
  day: string
  onDay: (day: string) => void
}

function MapTools({ onRanking, day, onDay }: MapToolsProps) {
  const [choices, setChoices] = useState<Choice[]>([])
  const [chosen, setChosen] = useState('')
  const [playing, setPlaying] = useState(false)
  const days = lastWeek()
  const at = days.indexOf(day)

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/rankings', { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : undefined))
      .then((body) => {
        if (!body) return
        setChoices(
          (body.rankings as Choice[]).filter(
            (item) => !item.sport && item.category !== 'Sports' && !notCountries.test(item.id),
          ),
        )
      })
      .catch(() => {})
    return () => controller.abort()
  }, [])

  useEffect(() => {
    onRanking(undefined)
    if (!chosen) return
    const controller = new AbortController()
    fetch(`/api/rankings/${chosen}`, { signal: controller.signal })
      .then((response) => (response.ok ? (response.json() as Promise<Ranking>) : undefined))
      .then((data) => {
        if (!data) return
        const places: MapRanking['places'] = {}
        data.rows.forEach((row, index) => {
          if (!onMap.has(row.name)) return
          const place = row.place ?? index + 1
          places[row.name] = { place, text: format(row.value, data.unit) }
        })
        onRanking({ title: data.title, total: data.rows.length, places })
      })
      .catch(() => {})
    return () => controller.abort()
  }, [chosen, onRanking])

  // Leaving the world map puts everything back.
  useEffect(
    () => () => {
      onRanking(undefined)
      onDay('')
    },
    [onRanking, onDay],
  )

  useEffect(() => {
    if (!playing) return
    if (at < 0 || at >= 6) return setPlaying(false)
    const timer = setTimeout(() => onDay(days[at + 1]), 1400)
    return () => clearTimeout(timer)
  }, [playing, at, onDay])

  const categories = [...new Set(choices.map((item) => item.category))]

  return (
    <>
      <select
        className="map-select"
        aria-label="Colour the map by"
        value={chosen}
        onChange={(event) => {
          setChosen(event.target.value)
          setPlaying(false)
          onDay('')
        }}
      >
        <option value="">Colour: news</option>
        {categories.map((category) => (
          <optgroup key={category} label={category}>
            {choices
              .filter((item) => item.category === category)
              .map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
      {!chosen && (
        <button
          type="button"
          aria-pressed={at >= 0}
          onClick={() => {
            if (at >= 0) {
              setPlaying(false)
              onDay('')
            } else {
              onDay(days[0])
              setPlaying(true)
            }
          }}
        >
          ⏵ Replay week {at >= 0 ? 'on' : 'off'}
        </button>
      )}
      {at >= 0 && (
        <div className="replay">
          <strong>{dayName.format(new Date(day))}</strong>
          <input
            type="range"
            min="0"
            max="6"
            value={at}
            aria-label="Day of the week"
            aria-valuetext={dayName.format(new Date(day))}
            onChange={(event) => {
              setPlaying(false)
              onDay(days[Number(event.target.value)])
            }}
          />
          <button
            type="button"
            onClick={() => {
              if (!playing && at === 6) onDay(days[0])
              setPlaying(!playing)
            }}
          >
            {playing ? 'Pause' : 'Play'}
          </button>
        </div>
      )}
    </>
  )
}

export default MapTools
