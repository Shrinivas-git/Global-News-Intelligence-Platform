import { useEffect, useState } from 'react'
import CountryNews from './components/CountryNews'
import WorldMap from './components/WorldMap'
import { legendGradient } from './mapData'

export interface SelectedCountry {
  name: string
}

function App() {
  const [selectedCountry, setSelectedCountry] = useState<SelectedCountry | null>(
    null,
  )
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [feedStatus, setFeedStatus] = useState('Loading news…')

  useEffect(() => {
    const load = () =>
      fetch('/api/activity')
        .then((response) => {
          if (!response.ok) throw new Error(`HTTP ${response.status}`)
          return response.json() as Promise<{ counts: Record<string, number> }>
        })
        .then((data) => {
          setCounts(data.counts)
          setFeedStatus('Live news')
        })
        .catch(() => setFeedStatus('News offline'))

    load()
    const timer = setInterval(load, 5 * 60 * 1000)
    return () => clearInterval(timer)
  }, [])

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">Global News Intelligence</p>
          <h1>World Event Monitor</h1>
        </div>
        <div className="status-chip">
          <span className="status-dot" />
          {feedStatus}
        </div>
      </header>

      <section className="map-layout">
        <div className="map-card">
          <WorldMap
            selectedCountry={selectedCountry}
            counts={counts}
            onCountrySelect={setSelectedCountry}
          />
        </div>

        <aside className="country-panel">
          {selectedCountry ? (
            <>
              <p className="eyebrow">Selected country</p>
              <h2>{selectedCountry.name}</h2>
              <CountryNews
                key={selectedCountry.name}
                country={selectedCountry.name}
              />
              <button
                className="secondary-button"
                type="button"
                onClick={() => setSelectedCountry(null)}
              >
                Clear selection
              </button>
            </>
          ) : (
            <>
              <p className="eyebrow">Explore the world</p>
              <h2>Select a country</h2>
              <p className="panel-copy">
                Click any country to read recent headlines. Warmer colours
                mean more headlines right now.
              </p>
              <div className="legend">
                <span>Low activity</span>
                <div
                  className="legend-gradient"
                  style={{ background: legendGradient }}
                />
                <span>High activity</span>
              </div>
            </>
          )}
        </aside>
      </section>
    </main>
  )
}

export default App
