import { useEffect, useState } from 'react'
import { CircleMarker } from 'react-leaflet'
import { countries, mainlandBounds } from '../mapData'

/** Rings spreading from the countries with news in the last hour. */
function Sonar() {
  const [names, setNames] = useState<string[]>([])

  useEffect(() => {
    const controller = new AbortController()
    const load = () =>
      fetch('/api/activity?hours=1', { signal: controller.signal })
        .then((response) => (response.ok ? response.json() : undefined))
        .then((body: { counts: Record<string, number> } | undefined) => {
          if (!body) return
          const busiest = Object.entries(body.counts).sort((a, b) => b[1] - a[1])
          setNames(busiest.slice(0, 8).map(([name]) => name))
        })
        .catch(() => {})
    load()
    const timer = setInterval(load, 5 * 60 * 1000)
    return () => {
      controller.abort()
      clearInterval(timer)
    }
  }, [])

  return names.map((name, index) => {
    const country = countries.features.find((item) => item.properties.name === name)
    if (!country) return null
    const [[south, west], [north, east]] = mainlandBounds(country)
    return (
      <CircleMarker
        key={name}
        center={[(south + north) / 2, (west + east) / 2]}
        radius={34}
        interactive={false}
        // A different start for each, so the rings do not all beat together.
        pathOptions={{ className: `sonar sonar-${index % 4}`, color: '#c9fff7', weight: 2.5, fill: false }}
      />
    )
  })
}

export default Sonar
