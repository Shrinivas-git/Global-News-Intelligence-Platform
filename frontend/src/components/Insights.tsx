import { useEffect, useState } from 'react'
import { categoryColors } from '../categories'

interface Bar {
  name: string
  count: number
}

interface Stats {
  days: Bar[]
  countries: Bar[]
  categories: Bar[]
}

function Bars({ title, bars, onPick }: { title: string; bars: Bar[]; onPick?: (name: string) => void }) {
  const max = Math.max(1, ...bars.map((bar) => bar.count))
  return (
    <div className="chart">
      <h3>{title}</h3>
      {bars.map((bar) => (
        <button key={bar.name} type="button" disabled={!onPick} onClick={() => onPick?.(bar.name)}>
          <span>{bar.name === 'United States of America' ? 'United States' : bar.name}</span>
          <i>
            <b
              style={{
                width: `${(bar.count / max) * 100}%`,
                background: categoryColors[bar.name] ?? '#55d6c9',
              }}
            />
          </i>
          <small>{bar.count}</small>
        </button>
      ))}
    </div>
  )
}

function Insights({ tick, onCountry }: { tick: number; onCountry: (name: string) => void }) {
  const [stats, setStats] = useState<Stats>()

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/stats', { signal: controller.signal })
      .then((response) => (response.ok ? (response.json() as Promise<Stats>) : undefined))
      .then(setStats)
      .catch(() => {})
    return () => controller.abort()
  }, [tick])

  if (!stats) return null

  return (
    <section className="insights">
      <Bars title="Stories by day" bars={stats.days} />
      <Bars title="Busiest countries" bars={stats.countries} onPick={onCountry} />
      <Bars title="Topics" bars={stats.categories} />
    </section>
  )
}

export default Insights
