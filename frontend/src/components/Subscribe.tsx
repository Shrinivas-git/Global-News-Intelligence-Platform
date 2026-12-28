import { useState } from 'react'
import { categoryColors } from '../categories'
import { countries } from '../mapData'
import { stateNames } from './IndiaMap'

const countryNames = countries.features.map((country) => country.properties.name).sort()
// Keep in step with backend/app/regions.json.
const regions = ['Asia', 'Europe', 'Africa', 'Middle East', 'Americas', 'Oceania']
const lists: Record<string, string[]> = {
  region: regions,
  country: countryNames,
  state: stateNames,
}
const placeKinds = [
  ['world', 'Whole world'],
  ['region', 'A region'],
  ['country', 'A country'],
  ['state', 'A state in India'],
  ['city', 'A city'],
]

function Subscribe({ country = '' }: { country?: string }) {
  const [email, setEmail] = useState('')
  const [topics, setTopics] = useState<string[]>([])
  const [placeType, setPlaceType] = useState(country ? 'country' : 'world')
  const [place, setPlace] = useState(country)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(0) // each success flies a new plane

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!topics.length) return setMessage('Pick at least one topic.')
    if (placeType !== 'world' && !place.trim()) return setMessage('Choose your place.')
    setBusy(true)
    try {
      const response = await fetch('/api/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email,
          topics,
          place_type: placeType,
          place: placeType === 'world' ? '' : place.trim(),
        }),
      })
      const body = await response.json()
      if (response.ok) setSent((count) => count + 1)
      setMessage(
        response.ok
          ? body.message
          : typeof body.detail === 'string'
            ? body.detail
            : 'Please check your details.',
      )
    } catch {
      setMessage('Could not reach the server.')
    }
    setBusy(false)
  }

  return (
    <section className="subscribe" id="subscribe">
      <p className="eyebrow">Free daily email</p>
      <h2>Get the news you care about</h2>
      <form onSubmit={submit}>
        <p className="subscribe-question">What topics?</p>
        <div className="chips">
          {Object.entries(categoryColors).map(([name, color]) => (
            <button
              key={name}
              type="button"
              className={topics.includes(name) ? 'chip chip-on' : 'chip'}
              style={{ '--chip': color } as React.CSSProperties}
              aria-pressed={topics.includes(name)}
              onClick={() =>
                setTopics(
                  topics.includes(name)
                    ? topics.filter((topic) => topic !== name)
                    : [...topics, name],
                )
              }
            >
              {name}
            </button>
          ))}
        </div>
        <p className="subscribe-question">News from where?</p>
        <div className="subscribe-row">
          <select
            aria-label="Kind of place"
            value={placeType}
            onChange={(event) => {
              setPlaceType(event.target.value)
              setPlace('')
            }}
          >
            {placeKinds.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
          {lists[placeType] && (
            <select aria-label="Place" value={place} onChange={(event) => setPlace(event.target.value)}>
              <option value="">Choose…</option>
              {lists[placeType].map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          )}
          {placeType === 'city' && (
            <input
              type="text"
              maxLength={40}
              placeholder="City name, e.g. Mysuru"
              aria-label="City name"
              value={place}
              onChange={(event) => setPlace(event.target.value)}
            />
          )}
        </div>
        <p className="subscribe-question">Where should we send it?</p>
        <div className="subscribe-row">
          <input
            type="email"
            required
            maxLength={254}
            placeholder="you@example.com"
            aria-label="Email address"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
          <button type="submit" disabled={busy}>
            {busy ? 'Sending…' : 'Subscribe'}
          </button>
          {sent > 0 && (
            <svg key={sent} className="paper-plane" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M22 2 2 10l8 3.5L13.5 22 22 2Z" />
              <path d="M22 2 10 13.500" />
            </svg>
          )}
        </div>
        <p className="subscribe-note" role="status">
          {message || 'We email you a link to confirm. Unsubscribe any time.'}
        </p>
      </form>
    </section>
  )
}

export default Subscribe
