import { useEffect, useState } from 'react'
import { countries } from '../mapData'
import Quiz, { localDay } from './Quiz'
import Share from './Share'
import Thumbnail from './Thumbnail'

interface BigStory {
  title: string
  stories: number
  publishers: number
  timeline: {
    title: string
    url: string
    source: string
    published: string | null
    image?: string
  }[]
}

interface Election {
  date: string
  country: string
  vote: string
}

interface Past {
  year: number
  text: string
  url: string
}

const tabs = [
  ['stories', 'Story so far'],
  ['quiz', 'Daily quiz'],
  ['elections', 'Elections'],
  ['history', 'Today in history'],
  ['tv', 'Live TV'],
] as const
type Tab = (typeof tabs)[number][0]

// The official YouTube channel of each broadcaster.
const channels = [
  ['Al Jazeera English', 'UCNye-wNBqNL5ZzHSJj3l8Bg'],
  ['DW News', 'UCknLrEdhRCp1aegoMqRaCZg'],
  ['France 24 English', 'UCQfwfsi5VrQ8yKZ-UWmAEFg'],
  ['Sky News', 'UCoMdktPbSTixAyNGwb-UYkQ'],
]

const dayName = new Intl.DateTimeFormat('en', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
})
const whenName = new Intl.DateTimeFormat('en', {
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})

// One list from the server, with its waiting and failed messages.
function useList<T>(url: string, key: string) {
  const [state, setState] = useState<{ items?: T[]; failed?: boolean }>({})
  useEffect(() => {
    const controller = new AbortController()
    fetch(url, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        return response.json() as Promise<Record<string, T[]>>
      })
      .then((body) => setState({ items: body[key] }))
      .catch(() => !controller.signal.aborted && setState({ failed: true }))
    return () => controller.abort()
  }, [url, key])
  return state
}

const waiting = (failed?: boolean) => (
  <p className="panel-copy">{failed ? 'Could not load this. Try again later.' : 'Loading…'}</p>
)

function Stories() {
  const { items, failed } = useList<BigStory>('/api/events', 'events')
  if (!items) return waiting(failed)
  if (!items.length) return <p className="panel-copy">No big story right now.</p>
  return (
    <>
      <p className="panel-copy">
        The most reported stories of the last three days, newest report first. Grouped
        automatically, so a report can be in the wrong place.
      </p>
      {items.map((story, index) => (
        <details key={story.title} className="story-line" open={index === 0}>
          <summary>
            <strong>{story.title}</strong>
            <span>
              {story.stories} reports · {story.publishers} publishers
            </span>
          </summary>
          <ol>
            {story.timeline.map((step) => (
              <li key={step.url}>
                {step.image && <Thumbnail image={step.image} url={step.url} />}
                <time>{step.published && whenName.format(new Date(step.published))}</time>
                <a href={step.url} target="_blank" rel="noreferrer">
                  {step.title}
                </a>
                <small>{step.source}</small>
              </li>
            ))}
          </ol>
        </details>
      ))}
    </>
  )
}

const onMap = new Set(countries.features.map((country) => country.properties.name))

function Elections({ onCountry }: { onCountry: (name: string) => void }) {
  const { items, failed } = useList<Election>('/api/elections', 'elections')
  if (!items) return waiting(failed)
  return (
    <>
      <p className="panel-copy">The next national votes. Dates can change.</p>
      <ul className="plain-list">
        {items.map((item) => (
          <li key={`${item.date}-${item.country}-${item.vote}`}>
            <time>{dayName.format(new Date(item.date))}</time>
            <div>
              {onMap.has(item.country) ? (
                <button type="button" onClick={() => onCountry(item.country)}>
                  {item.country}
                </button>
              ) : (
                <strong>{item.country}</strong>
              )}
              <small>{item.vote}</small>
            </div>
          </li>
        ))}
      </ul>
      <p className="profile-source">From Wikipedia (CC BY-SA).</p>
    </>
  )
}

function History() {
  const { items, failed } = useList<Past>(`/api/today?date=${localDay()}`, 'events')
  if (!items) return waiting(failed)
  return (
    <>
      <p className="panel-copy">What happened on this day in earlier years.</p>
      <ul className="plain-list">
        {items.map((item) => (
          <li key={item.text}>
            <time>{item.year}</time>
            <div>
              <p>{item.text}</p>
              {item.url && (
                <a href={item.url} target="_blank" rel="noreferrer">
                  Read more
                </a>
              )}
            </div>
          </li>
        ))}
      </ul>
      <p className="profile-source">From Wikipedia (CC BY-SA).</p>
    </>
  )
}

function LiveTV() {
  const [watching, setWatching] = useState('')
  return (
    <>
      <p className="panel-copy">
        Official live channels on YouTube. Nothing is loaded from YouTube until you pick one.
      </p>
      <div className="chips" role="group" aria-label="Channel">
        {channels.map(([name, id]) => (
          <button
            key={id}
            type="button"
            className={watching === id ? 'chip chip-on' : 'chip'}
            aria-pressed={watching === id}
            onClick={() => setWatching(watching === id ? '' : id)}
          >
            {name}
          </button>
        ))}
      </div>
      {watching && (
        <>
          <iframe
            key={watching}
            className="tv"
            title="Live news channel"
            src={`https://www.youtube-nocookie.com/embed/live_stream?channel=${watching}&autoplay=1`}
            allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
            referrerPolicy="strict-origin-when-cross-origin"
          />
          <p className="profile-source">
            Not playing?{' '}
            <a
              href={`https://www.youtube.com/channel/${watching}/live`}
              target="_blank"
              rel="noreferrer"
            >
              Open it on YouTube
            </a>
            .
          </p>
        </>
      )}
    </>
  )
}

// A shared link such as /explore?tab=quiz opens that tab.
function linkedTab(): Tab {
  const wanted = new URLSearchParams(window.location.search).get('tab')
  return tabs.find(([id]) => id === wanted)?.[0] ?? 'stories'
}

function Explore({ onCountry }: { onCountry: (name: string) => void }) {
  const [tab, setTab] = useState(linkedTab)
  const title = tabs.find(([id]) => id === tab)![1]

  // The address follows the tab on screen, so it can be shared.
  useEffect(() => {
    window.history.replaceState(null, '', `/explore?tab=${tab}`)
    document.title = `${title} · Orbivect`
  }, [tab, title])

  return (
    <section className="rankings explore">
      <p className="eyebrow">Explore</p>
      <div className="rank-head">
        <h2>{title}</h2>
        <Share />
      </div>
      <div className="chips" role="group" aria-label="Section">
        {tabs.map(([id, name]) => (
          <button
            key={id}
            type="button"
            className={id === tab ? 'chip chip-on' : 'chip'}
            aria-pressed={id === tab}
            onClick={() => setTab(id)}
          >
            {name}
          </button>
        ))}
      </div>
      {tab === 'stories' && <Stories />}
      {tab === 'quiz' && <Quiz />}
      {tab === 'elections' && <Elections onCountry={onCountry} />}
      {tab === 'history' && <History />}
      {tab === 'tv' && <LiveTV />}
    </section>
  )
}

export default Explore
