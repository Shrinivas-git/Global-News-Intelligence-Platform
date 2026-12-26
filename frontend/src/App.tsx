import { useCallback, useEffect, useState } from 'react'
import Footer from './components/Footer'
import Intro from './components/Intro'
import NewsList from './components/NewsList'
import Subscribe from './components/Subscribe'
import Toolbar from './components/Toolbar'
import WorldMap from './components/WorldMap'
import { legendGradient } from './mapData'
import type { Filters, NewsResponse } from './types'

export interface SelectedCountry {
  name: string
}

const defaults: Filters = { q: '', category: '', hours: 0, source: '', sort: 'newest' }

function savedFilters(): Filters {
  try {
    return { ...defaults, ...JSON.parse(localStorage.getItem('filters') ?? '{}'), q: '' }
  } catch {
    return defaults
  }
}

async function getJson<T>(url: string, signal: AbortSignal) {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return (await response.json()) as T
}

function App() {
  const [intro, setIntro] = useState(true) // plays on every open and refresh
  const [filters, setFilters] = useState(savedFilters)
  const [selectedCountry, setSelectedCountry] = useState<SelectedCountry | null>(null)
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [news, setNews] = useState<{ key: string; data?: NewsResponse }>({ key: '' })
  const [headlines, setHeadlines] = useState<NewsResponse>()
  const [limit, setLimit] = useState(30)
  const [tick, setTick] = useState(0)

  const finishIntro = useCallback(() => setIntro(false), [])

  const change = (update: Partial<Filters>) => {
    setFilters((current) => ({ ...current, ...update }))
    setLimit(30)
  }
  const select = (country: SelectedCountry | null) => {
    setSelectedCountry(country)
    setLimit(30)
  }

  useEffect(() => {
    localStorage.setItem('filters', JSON.stringify(filters))
  }, [filters])

  // Refresh every five minutes.
  useEffect(() => {
    const timer = setInterval(() => setTick((value) => value + 1), 5 * 60 * 1000)
    return () => clearInterval(timer)
  }, [])

  const shared = new URLSearchParams({
    q: filters.q.trim(),
    category: filters.category,
    hours: String(filters.hours),
    source: filters.source,
  }).toString()
  const newsKey = `${shared}&${new URLSearchParams({
    country: selectedCountry?.name ?? '',
    sort: filters.sort,
    limit: String(limit),
  })}`

  useEffect(() => {
    const controller = new AbortController()
    // A short wait, so that typing does not send a request per letter.
    const timer = setTimeout(() => {
      getJson<NewsResponse>(`/api/news?${newsKey}`, controller.signal)
        .then((data) => setNews({ key: newsKey, data }))
        .catch(() => !controller.signal.aborted && setNews({ key: newsKey }))
      getJson<{ counts: Record<string, number> }>(`/api/activity?${shared}`, controller.signal)
        .then((data) => setCounts(data.counts))
        .catch(() => !controller.signal.aborted && setCounts({}))
    }, 250)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [newsKey, shared, tick])

  // The moving bar always shows the latest, whatever the filters are.
  useEffect(() => {
    const controller = new AbortController()
    getJson<NewsResponse>('/api/news?limit=15', controller.signal)
      .then(setHeadlines)
      .catch(() => {})
    return () => controller.abort()
  }, [tick])

  const loading = news.key !== newsKey
  const data = news.data
  const status = data ? 'Live news' : loading ? 'Loading news…' : 'News offline'

  return (
    <>
      {intro && <Intro onDone={finishIntro} />}
      <main className="app-shell">
        <header className="app-header">
          <div>
            <p className="eyebrow">Global News Intelligence</p>
            <h1>World Event Monitor</h1>
          </div>
          <div className="header-actions">
            <a className="status-chip" href="#subscribe">
              Get email updates
            </a>
            <div className="status-chip">
              <span className="status-dot" />
              {status}
            </div>
          </div>
        </header>

        {headlines && headlines.articles.length > 0 && (
          <div className="ticker">
            <strong>LATEST</strong>
            <div>
              <div className="ticker-track">
                {[...headlines.articles, ...headlines.articles].map((article, index) => (
                  <a key={index} href={article.url} target="_blank" rel="noreferrer">
                    {article.title}
                  </a>
                ))}
              </div>
            </div>
          </div>
        )}

        <Toolbar
          filters={filters}
          counts={data?.categories ?? {}}
          sources={data?.sources ?? headlines?.sources ?? []}
          onChange={change}
          onCountry={(name) => select({ name })}
        />

        <section className="map-layout">
          <div className="map-card">
            <WorldMap
              selectedCountry={selectedCountry}
              counts={counts}
              onCountrySelect={select}
            />
            <div className="legend map-legend">
              <span>Less news</span>
              <div className="legend-gradient" style={{ background: legendGradient }} />
              <span>More news</span>
            </div>
          </div>

          <aside className="country-panel">
            <p className="eyebrow">{selectedCountry ? 'Selected country' : 'Around the world'}</p>
            <h2>{selectedCountry?.name ?? 'Top headlines'}</h2>
            {data && (
              <p className="result-count">
                {data.total} {data.total === 1 ? 'story' : 'stories'}
              </p>
            )}
            {!data ? (
              <p className="panel-copy">
                {loading
                  ? 'Loading news…'
                  : 'Could not load the news. Check that the backend is running.'}
              </p>
            ) : data.total === 0 ? (
              <p className="panel-copy">Nothing matches. Try removing a filter.</p>
            ) : (
              <div className={loading ? 'news-scroll is-loading' : 'news-scroll'}>
                <NewsList articles={data.articles} />
                {data.total > data.articles.length && limit < 100 && (
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => setLimit(100)}
                  >
                    Show more
                  </button>
                )}
              </div>
            )}
            {selectedCountry && (
              <button type="button" className="secondary-button" onClick={() => select(null)}>
                Back to the whole world
              </button>
            )}
          </aside>
        </section>

        <Subscribe country={selectedCountry?.name ?? ''} />
        <Footer sources={headlines?.sources ?? []} onReplay={() => setIntro(true)} />
      </main>
    </>
  )
}

export default App
