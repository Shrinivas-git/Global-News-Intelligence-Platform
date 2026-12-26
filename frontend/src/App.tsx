import { useState } from 'react'
import WorldMap from './components/WorldMap'
import { legendGradient } from './mapData'

export interface SelectedCountry {
  name: string
  activity: number
}

function App() {
  const [selectedCountry, setSelectedCountry] = useState<SelectedCountry | null>(
    null,
  )

  return (
    <main className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">Global News Intelligence</p>
          <h1>World Event Monitor</h1>
        </div>
        <div className="status-chip">
          <span className="status-dot" />
          Demo data
        </div>
      </header>

      <section className="map-layout">
        <div className="map-card">
          <WorldMap
            selectedCountry={selectedCountry}
            onCountrySelect={setSelectedCountry}
          />
        </div>

        <aside className="country-panel">
          {selectedCountry ? (
            <>
              <p className="eyebrow">Selected country</p>
              <h2>{selectedCountry.name}</h2>
              <div className="activity-score">
                <strong>{selectedCountry.activity}</strong>
                <span>sample events</span>
              </div>
              <p className="panel-copy">
                Country-level news and AI intelligence will appear here when the
                backend ingestion pipeline is connected.
              </p>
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
                Click any country to inspect its activity level. Warmer colours
                mean more events. These numbers are sample data.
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
