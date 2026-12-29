import { useEffect, useState } from 'react'
import { format } from '../format'

interface Series {
  id: string
  title: string
  unit: string
  points: [number, number][]
}

const WIDTH = 320
const HEIGHT = 70
const PAD = 6

function Chart({ title, unit, points }: Series) {
  const [at, setAt] = useState<number>()
  const values = points.map(([, value]) => value)
  const low = Math.min(...values)
  const spread = Math.max(...values) - low || 1
  const first = points[0][0]
  const years = points[points.length - 1][0] - first || 1
  const x = (year: number) => PAD + ((year - first) / years) * (WIDTH - 2 * PAD)
  const y = (value: number) => HEIGHT - PAD - ((value - low) / spread) * (HEIGHT - 2 * PAD)
  const shown = points[at ?? points.length - 1]

  // The point nearest to the pointer.
  const point = (event: React.PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect()
    const year = first + (((event.clientX - box.left) / box.width) * WIDTH - PAD) / ((WIDTH - 2 * PAD) / years)
    const gaps = points.map(([other]) => Math.abs(other - year))
    setAt(gaps.indexOf(Math.min(...gaps)))
  }

  return (
    <figure className="trend">
      <figcaption>
        <span>{title}</span>
        <strong>
          {format(shown[1], unit)} <small>{shown[0]}</small>
        </strong>
      </figcaption>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={`${title}: ${format(points[0][1], unit)} in ${first}, ${format(
          values[values.length - 1],
          unit,
        )} in ${first + years}. Arrow keys show each year.`}
        tabIndex={0}
        onPointerMove={point}
        onPointerDown={point}
        onPointerLeave={() => setAt(undefined)}
        onBlur={() => setAt(undefined)}
        onKeyDown={(event) => {
          const step = event.key === 'ArrowLeft' ? -1 : event.key === 'ArrowRight' ? 1 : 0
          if (!step) return
          event.preventDefault()
          setAt((current) =>
            Math.min(points.length - 1, Math.max(0, (current ?? points.length - 1) + step)),
          )
        }}
      >
        {at !== undefined && <line x1={x(shown[0])} x2={x(shown[0])} y1="0" y2={HEIGHT} />}
        <polyline points={points.map(([year, value]) => `${x(year)},${y(value)}`).join(' ')} />
        <circle cx={x(shown[0])} cy={y(shown[1])} r="4" />
      </svg>
      <div className="trend-ends">
        <span>
          {first}: {format(points[0][1], unit)}
        </span>
        <span>{first + years}</span>
      </div>
    </figure>
  )
}

// Ten years of a country, one small chart for each figure.
function Trends({ name }: { name: string }) {
  const [series, setSeries] = useState<Series[]>([])

  useEffect(() => {
    const controller = new AbortController()
    fetch(`/api/trends?name=${encodeURIComponent(name)}`, { signal: controller.signal })
      .then((response) => (response.ok ? response.json() : undefined))
      .then((body) => body && setSeries(body.series as Series[]))
      .catch(() => {})
    return () => controller.abort()
  }, [name])

  if (!series.length) return null
  const years = [...new Set(series.flatMap((item) => item.points.map(([year]) => year)))].sort()

  return (
    <div className="trends">
      <h3>Last 10 years</h3>
      {series.map((item) => (
        <Chart key={item.id} {...item} />
      ))}
      <details>
        <summary>See the numbers</summary>
        <div className="trend-table">
          <table>
            <thead>
              <tr>
                <th scope="col">Year</th>
                {series.map((item) => (
                  <th key={item.id} scope="col">
                    {item.title}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {years.map((year) => (
                <tr key={year}>
                  <th scope="row">{year}</th>
                  {series.map((item) => {
                    const found = item.points.find(([other]) => other === year)
                    return <td key={item.id}>{found ? format(found[1], item.unit) : '–'}</td>
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
      <p className="profile-source">Data: World Bank (CC BY 4.0).</p>
    </div>
  )
}

export default Trends
