import { useCallback, useEffect, useState } from 'react'
import { flushSync } from 'react-dom'
import Advertise from './components/Advertise'
import Brief from './components/Brief'
import Compare from './components/Compare'
import CountryProfile from './components/CountryProfile'
import Explore from './components/Explore'
import Footer from './components/Footer'
import IndiaMap, { stateNames } from './components/IndiaMap'
import Insights from './components/Insights'
import InstallButton from './components/InstallButton'
import KeywordAlerts from './components/KeywordAlerts'
import type { Alert } from './components/KeywordAlerts'
import Intro from './components/Intro'
import Listen from './components/Listen'
import MapTools from './components/MapTools'
import NewsList from './components/NewsList'
import Popup from './components/Popup'
import Rankings from './components/Rankings'
import Subscribe from './components/Subscribe'
import Toolbar from './components/Toolbar'
import WorldMap from './components/WorldMap'
import type { MapRanking } from './components/WorldMap'
import { disasterColors } from './disasters'
import type { Disaster } from './disasters'
import { countries, legendGradient, rankGradient, unlistedColor } from './mapData'
import { reducedMotion } from './motion'
import { notify } from './notify'
import { useStored } from './storage'
import type { Article, Filters, NewsResponse } from './types'

export interface SelectedCountry {
  name: string
}

const defaults: Filters = { q: '', category: '', hours: 0, source: '', sort: 'newest', trade: false }

function savedFilters(): Filters {
  try {
    return { ...defaults, ...JSON.parse(localStorage.getItem('filters') ?? '{}'), q: '' }
  } catch {
    return defaults
  }
}

// A shared link such as /?country=India opens that country.
function linkedCountry(): SelectedCountry | null {
  const name = new URLSearchParams(window.location.search).get('country')
  return countries.features.some((country) => country.properties.name === name)
    ? { name: name! }
    : null
}

async function getJson<T>(url: string, signal: AbortSignal) {
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return (await response.json()) as T
}

function App() {
  const [intro, setIntro] = useState(true) // plays on every open and refresh
  const [filters, setFilters] = useState(savedFilters)
  const [view, setView] = useStored<'world' | 'india'>('view', 'world')
  const india = view === 'india'
  const [selectedCountry, setSelectedCountry] = useState(linkedCountry)
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [news, setNews] = useState<{ key: string; data?: NewsResponse }>({ key: '' })
  const [headlines, setHeadlines] = useState<NewsResponse>()
  const [limit, setLimit] = useState(30)
  const [tick, setTick] = useState(0)
  const [saved, setSaved] = useStored<Article[]>('saved', [])
  const [watched, setWatched] = useStored<string[]>('watched', [])
  const [theme, setTheme] = useStored<'dark' | 'light'>('theme', 'dark')
  const [showSaved, setShowSaved] = useState(false)
  const [mapRanking, setMapRanking] = useState<MapRanking>()
  const [replayDay, setReplayDay] = useState('')
  const [path, setPath] = useState(window.location.pathname)
  const page = path.replace(/\/$/, '')
  const onRankings = page === '/rankings'
  const onCompare = page === '/compare'
  const onExplore = page === '/explore'
  const onHome = !onRankings && !onCompare && !onExplore
  const [emailCountry, setEmailCountry] = useState('')
  const [popup, setPopup] = useState<'subscribe' | 'advertise'>()
  const openEmail = (country = '') => {
    setEmailCountry(country)
    setPopup('subscribe')
  }
  const [alert, setAlert] = useState<Article>()
  const [wordAlert, setWordAlert] = useState<Alert>()
  const [showDisasters, setShowDisasters] = useStored('showDisasters', false)
  const [disasters, setDisasters] = useState<{ events: Disaster[]; failed: boolean }>()

  useEffect(() => {
    if (!showDisasters) return
    const controller = new AbortController()
    getJson<{ events: Disaster[] }>('/api/disasters', controller.signal)
      .then(({ events }) => setDisasters({ events, failed: false }))
      .catch(() => !controller.signal.aborted && setDisasters({ events: [], failed: true }))
    return () => controller.abort()
  }, [showDisasters, tick])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
  }, [theme])

  const toggleSave = (article: Article) =>
    setSaved((list) =>
      list.some((item) => item.url === article.url)
        ? list.filter((item) => item.url !== article.url)
        : [article, ...list].slice(0, 100),
    )
  const toggleWatch = (name: string) =>
    setWatched((list) =>
      list.includes(name) ? list.filter((item) => item !== name) : [...list, name],
    )

  // Alert for a recent story that three or more publishers report, once each.
  useEffect(() => {
    const controller = new AbortController()
    getJson<NewsResponse>('/api/news?hours=6&limit=100', controller.signal)
      .then(({ articles }) => {
        const big = articles
          .filter((article) => article.also.length >= 2)
          .sort((a, b) => b.also.length - a.also.length)[0]
        if (big && localStorage.getItem('lastAlert') !== big.url) {
          localStorage.setItem('lastAlert', big.url)
          setAlert(big)
        }
      })
      .catch(() => {})
    return () => controller.abort()
  }, [tick])

  // The same alerts as on the page, also as phone notifications if asked for.
  useEffect(() => {
    if (alert && localStorage.getItem('notify') === 'true')
      void notify('Big story', alert.title, alert.url)
  }, [alert])
  useEffect(() => {
    if (wordAlert && localStorage.getItem('notify') === 'true')
      void notify(wordAlert.label, wordAlert.article.title, wordAlert.article.url)
  }, [wordAlert])

  // A linked country is on the world map, whichever map was last used.
  useEffect(() => {
    if (linkedCountry()) setView('world')
  }, [setView])

  // Pages change without reloading, so the opening animation does not replay.
  useEffect(() => {
    const back = () => setPath(window.location.pathname)
    window.addEventListener('popstate', back)
    return () => window.removeEventListener('popstate', back)
  }, [])
  // Rankings and Compare set their own address and title.
  const linked = !india ? selectedCountry?.name : undefined
  useEffect(() => {
    if (!onHome) return
    const query = linked ? `?${new URLSearchParams({ country: linked })}` : ''
    window.history.replaceState(null, '', `/${query}`)
    document.title = linked ? `${linked} news and facts · Orbivect` : 'Orbivect'
  }, [onHome, linked])
  // The new page opens as a circle from where the visitor clicked.
  const goTo = (next: string, from?: { clientX: number; clientY: number }) => {
    window.history.pushState(null, '', next)
    const show = () => {
      flushSync(() => setPath(next.split('?')[0]))
      window.scrollTo({ top: 0 })
    }
    if (!document.startViewTransition || reducedMotion()) return show()
    const { style } = document.documentElement
    style.setProperty('--wipe-x', `${from?.clientX ?? window.innerWidth / 2}px`)
    style.setProperty('--wipe-y', `${from?.clientY ?? window.innerHeight / 2}px`)
    document.startViewTransition(show)
  }
  const follow = (event: React.MouseEvent, next: string) => {
    // Leave "open in a new tab" clicks to the browser.
    if (event.ctrlKey || event.metaKey || event.shiftKey) return
    event.preventDefault()
    goTo(next, event)
  }

  const finishIntro = useCallback(() => setIntro(false), [])

  const change = (update: Partial<Filters>) => {
    setFilters((current) => ({ ...current, ...update }))
    setLimit(30)
  }
  const select = (country: SelectedCountry | null) => {
    setSelectedCountry(country)
    setLimit(30)
  }

  const switchView = (next: 'world' | 'india') => {
    if (next === view) return
    setView(next)
    setCounts({})
    setShowSaved(false)
    select(null)
    change({ source: '', q: '' })
  }
  // Countries are picked from charts and follows, which belong to the world map.
  const openCountry = (name: string) => {
    switchView('world')
    setShowSaved(false)
    select({ name })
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
    trade: String(filters.trade),
  }).toString()
  const api = india ? '/api/india' : '/api'
  const newsKey = `${api}/news?${shared}&${new URLSearchParams({
    [india ? 'state' : 'country']: selectedCountry?.name ?? '',
    sort: filters.sort,
    limit: String(limit),
  })}`

  useEffect(() => {
    const controller = new AbortController()
    // A short wait, so that typing does not send a request per letter.
    const timer = setTimeout(() => {
      getJson<NewsResponse>(newsKey, controller.signal)
        .then((data) => setNews({ key: newsKey, data }))
        .catch(() => !controller.signal.aborted && setNews({ key: newsKey }))
    }, 250)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [newsKey, tick])

  // The map's counts, for all the news or for the one day being replayed.
  useEffect(() => {
    const controller = new AbortController()
    const day = !india && replayDay ? `&day=${replayDay}` : ''
    const timer = setTimeout(() => {
      getJson<{ counts: Record<string, number> }>(
        `${api}/activity?${shared}${day}`,
        controller.signal,
      )
        .then((data) => setCounts(data.counts))
        .catch(() => !controller.signal.aborted && setCounts({}))
    }, 250)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [api, india, replayDay, shared, tick])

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
          <div className="brand">
            <img src="/favicon.svg" alt="" width="56" height="56" />
            <div>
              <p className="eyebrow">Live world news</p>
              <h1>Orbivect</h1>
            </div>
          </div>
          <div className="header-actions">
            {!onHome && (
              <a className="status-chip" href="/" onClick={(event) => follow(event, '/')}>
                ← Back to the news
              </a>
            )}
            <button
              type="button"
              className="status-chip"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
            >
              {theme === 'dark' ? '☀ Light' : '☾ Dark'}
            </button>
            <button type="button" className="status-chip" onClick={() => openEmail()}>
              Get email updates
            </button>
            {!onCompare && (
              <a className="status-chip" href="/compare" onClick={(event) => follow(event, '/compare')}>
                ⇄ Compare
              </a>
            )}
            <InstallButton />
            {!onExplore && (
              <a className="status-chip" href="/explore" onClick={(event) => follow(event, '/explore')}>
                ✦ Explore
              </a>
            )}
            {onHome && (
              <>
                <button
                  type="button"
                  className="status-chip"
                  aria-pressed={showSaved}
                  onClick={() => setShowSaved(!showSaved)}
                >
                  ★ Saved ({saved.length})
                </button>
                <a
                  className="status-chip"
                  href="/rankings"
                  onClick={(event) => follow(event, '/rankings')}
                >
                  ♛ Rankings
                </a>
                <div className="status-chip">
                  <span className="status-dot" />
                  {status}
                </div>
              </>
            )}
          </div>
        </header>

        {onExplore ? (
          <Explore
            onCountry={(name) => {
              openCountry(name)
              goTo('/')
            }}
          />
        ) : onCompare ? (
          <Compare onOpen={goTo} />
        ) : onRankings ? (
          <Rankings
            onCountry={(name) => {
              openCountry(name)
              goTo('/')
            }}
          />
        ) : (
          <>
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

            <div className="view-switch" role="group" aria-label="Choose a map">
              <button type="button" aria-pressed={!india} onClick={() => switchView('world')}>
                World
              </button>
              <button type="button" aria-pressed={india} onClick={() => switchView('india')}>
                India by state
              </button>
            </div>

            <Toolbar
              places={india ? stateNames : undefined}
              filters={filters}
              counts={data?.categories ?? {}}
              sources={data?.sources ?? headlines?.sources ?? []}
              onChange={change}
              onCountry={(name) => select({ name })}
            />

            {watched.length > 0 && (
              <div className="watchlist">
                <strong>Following</strong>
                {watched.map((name) => (
                  <button key={name} type="button" className="chip" onClick={() => openCountry(name)}>
                    {name}
                    {!india && <small>{counts[name] ?? 0}</small>}
                  </button>
                ))}
              </div>
            )}

            <KeywordAlerts
              tick={tick}
              onNews={setWordAlert}
              onShow={(word) => {
                switchView('world')
                setShowSaved(false)
                select(null)
                change({ q: word, hours: 24 })
              }}
            />

            <section className="map-layout">
              <div className="map-card">
                {india ? (
                  <IndiaMap
                    selected={selectedCountry?.name}
                    counts={counts}
                    onSelect={(name) => select({ name })}
                  />
                ) : (
                  <>
                    <WorldMap
                      selectedCountry={selectedCountry}
                      counts={counts}
                      disasters={showDisasters ? (disasters?.events ?? []) : []}
                      onCountrySelect={select}
                      ranking={mapRanking}
                      light={theme === 'light'}
                    />
                    <div className="map-tools">
                      <div className="disaster-control">
                        <button
                          type="button"
                          aria-pressed={showDisasters}
                          onClick={() => setShowDisasters(!showDisasters)}
                        >
                          ⚠ Disasters {showDisasters ? 'on' : 'off'}
                        </button>
                        {showDisasters && (
                          <div>
                            {!disasters && 'Loading…'}
                            {disasters?.failed && 'Could not load disaster data.'}
                            {disasters && !disasters.failed && (
                              <>
                                {Object.entries(disasterColors).map(([kind, color]) => (
                                  <span key={kind}>
                                    <i style={{ background: color }} />
                                    {kind} {disasters.events.filter((e) => e.kind === kind).length}
                                  </span>
                                ))}
                                <small>USGS · NASA EONET</small>
                              </>
                            )}
                          </div>
                        )}
                      </div>
                      <MapTools onRanking={setMapRanking} day={replayDay} onDay={setReplayDay} />
                    </div>
                  </>
                )}
                <div className="legend map-legend">
                  {mapRanking && !india ? (
                    <>
                      <span className="legend-title">{mapRanking.title}</span>
                      <span>Lower</span>
                      <div
                        className="legend-gradient"
                        style={{ background: rankGradient(theme === 'light') }}
                      />
                      <span>Top of list</span>
                      <span className="legend-none">
                        <i style={{ background: unlistedColor(theme === 'light') }} />
                        No figure
                      </span>
                    </>
                  ) : (
                    <>
                      <span>Less news</span>
                      <div className="legend-gradient" style={{ background: legendGradient }} />
                      <span>More news</span>
                      {!india && <span className="sonar-key">◎ News in the last hour</span>}
                    </>
                  )}
                </div>
              </div>

              <aside className="country-panel">
                {showSaved ? (
                  <>
                    <p className="eyebrow">Kept in this browser</p>
                    <h2>Saved stories</h2>
                    <div className="news-scroll">
                      {saved.length === 0 ? (
                        <p className="panel-copy">Press “☆ Save” on a story to keep it here.</p>
                      ) : (
                        <NewsList articles={saved} saved={saved} onToggleSave={toggleSave} />
                      )}
                    </div>
                    <button type="button" className="secondary-button" onClick={() => setShowSaved(false)}>
                      Back to the news
                    </button>
                  </>
                ) : (
                  <>
                    <p className="eyebrow">{selectedCountry
                        ? india
                          ? 'Selected state'
                          : 'Selected country'
                        : india
                          ? 'Across India'
                          : 'Around the world'}</p>
                    <h2>{selectedCountry?.name ?? 'Top headlines'}</h2>
                    {data && (
                      <Listen
                        key={`${selectedCountry?.name}|${shared}`}
                        articles={data.articles}
                      />
                    )}
                    {selectedCountry && !india && (
                      <button
                        type="button"
                        className="follow"
                        aria-pressed={watched.includes(selectedCountry.name)}
                        onClick={() => toggleWatch(selectedCountry.name)}
                      >
                        {watched.includes(selectedCountry.name) ? '✓ Following' : '+ Follow'}
                      </button>
                    )}
                    {data && (india || !selectedCountry) && (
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
                    ) : (
                      <div
                        key={selectedCountry?.name}
                        className={loading ? 'news-scroll is-loading' : 'news-scroll'}
                      >
                        {selectedCountry && !india && (
                          <>
                            <CountryProfile
                              name={selectedCountry.name}
                              onEmail={() => openEmail(selectedCountry.name)}
                              onOpen={goTo}
                            />
                            <p className="result-count">
                              {data.total} {data.total === 1 ? 'story' : 'stories'}
                            </p>
                          </>
                        )}
                        {selectedCountry && india && (
                          <Brief key={selectedCountry.name} place={selectedCountry.name} kind="state" />
                        )}
                        {data.total === 0 && (
                          <p className="panel-copy">Nothing matches. Try removing a filter.</p>
                        )}
                        <NewsList articles={data.articles} saved={saved} onToggleSave={toggleSave} />
                        {data.total > data.articles.length && limit < 100 && (
                          <button type="button" className="secondary-button" onClick={() => setLimit(100)}>
                            Show more
                          </button>
                        )}
                      </div>
                    )}
                    {selectedCountry && (
                      <button type="button" className="secondary-button" onClick={() => select(null)}>
                        {india ? 'Back to all of India' : 'Back to the whole world'}
                      </button>
                    )}
                  </>
                )}
              </aside>
            </section>

            {!india && (
              <Insights
                tick={tick}
                onCountry={(name) => {
                  openCountry(name)
                  window.scrollTo({ top: 0 })
                }}
              />
            )}
          </>
        )}
        <Footer
          sources={headlines?.sources ?? []}
          onSubscribe={() => openEmail()}
          onAdvertise={() => setPopup('advertise')}
        />
        {popup && (
          <Popup onClose={() => setPopup(undefined)}>
            {popup === 'subscribe' ? <Subscribe country={emailCountry} /> : <Advertise />}
          </Popup>
        )}
        {!intro && (
          <div className="toasts">
            {[
              alert && {
                label: `Big story · ${alert.also.length + 1} publishers`,
                article: alert,
                close: () => setAlert(undefined),
              },
              wordAlert && { ...wordAlert, close: () => setWordAlert(undefined) },
            ].map(
              (toast) =>
                toast && (
                  <div key={toast.label} className="toast" role="status">
                    <strong>{toast.label}</strong>
                    <a href={toast.article.url} target="_blank" rel="noreferrer">
                      {toast.article.title}
                    </a>
                    <button type="button" aria-label="Close alert" onClick={toast.close}>
                      ×
                    </button>
                  </div>
                ),
            )}
          </div>
        )}
      </main>
    </>
  )
}

export default App
