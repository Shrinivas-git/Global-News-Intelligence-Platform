import { useEffect, useState } from 'react'
import type { Disaster } from '../disasters'
import { eventsIn } from '../inCountry'
import Brief from './Brief'
import CountryRanks from './CountryRanks'
import CountUp from './CountUp'
import Share from './Share'
import Trends from './TrendChart'

interface Facts {
  description: string
  wiki: string
  population?: number
  population_year?: string
  area?: number
  capital: string[]
  languages: string[]
  currencies: string[]
  state?: string
  state_title?: string
  government?: string
  government_title?: string
}

interface Profile {
  facts: Facts | null
  updated: string
  counts: { stories: number; protests: number; conflict: number } | null
}

const compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 2 })

function rows(facts: Facts) {
  const sameLeader = facts.state === facts.government
  return [
    [
      'Population',
      facts.population && (
        <CountUp value={facts.population} format={(n) => compact.format(n)} />
      ),
      facts.population_year,
    ],
    [facts.capital.length > 1 ? 'Capitals' : 'Capital', facts.capital.join(', ')],
    [
      'Area',
      facts.area && <CountUp value={facts.area} format={(n) => `${n.toLocaleString('en')} km²`} />,
    ],
    [facts.state_title, facts.state],
    [facts.government_title, sameLeader ? '' : facts.government],
    ['Official languages', facts.languages.join(', ')],
    ['Currency', facts.currencies.join(', ')],
  ].filter((row) => row[0] && row[1])
}

// Give it key={name}, so a new selection starts empty.
function CountryProfile({
  name,
  onEmail,
  onOpen,
}: {
  name: string
  onEmail: () => void
  onOpen: (address: string) => void
}) {
  const [profile, setProfile] = useState<Profile>()
  const [events, setEvents] = useState<Disaster[]>()
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    const { signal } = controller
    fetch(`/api/country?name=${encodeURIComponent(name)}`, { signal })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        return response.json() as Promise<Profile>
      })
      .then(setProfile)
      .catch(() => !signal.aborted && setFailed(true))
    fetch('/api/disasters', { signal })
      .then((response) => (response.ok ? response.json() : undefined))
      .then((body) => body && setEvents(eventsIn(name, body.events as Disaster[])))
      .catch(() => {})
    return () => controller.abort()
  }, [name])

  const facts = profile?.facts
  const counts = profile?.counts
  const quakes = events?.filter((event) => event.kind === 'earthquake').length

  return (
    <section className="profile">
      <div className="profile-actions">
        <button type="button" className="follow" onClick={onEmail}>
          ✉ Email me this country’s news
        </button>
        <Share />
      </div>

      {!profile && (
        <p className="panel-copy">{failed ? 'Could not load the profile.' : 'Loading…'}</p>
      )}
      {facts?.description && <p className="profile-about">{facts.description}</p>}

      {profile && (
        <div className="profile-counts">
          {[
            [counts?.stories, 'stories, last 7 days'],
            [counts?.protests, 'about protests'],
            [counts?.conflict, 'about war or conflict'],
            [quakes, 'earthquakes (4.5+) this week'],
            [events && events.length - (quakes ?? 0), 'storms, floods, volcanoes'],
          ].map(([value, label]) => (
            <div key={label}>
              <strong>{value === undefined ? '–' : <CountUp value={value as number} />}</strong>
              <span>{label}</span>
            </div>
          ))}
        </div>
      )}

      {facts && (
        <dl className="profile-facts">
          {rows(facts).map(([label, value, note]) => (
            <div key={label as string}>
              <dt>{label}</dt>
              <dd>
                {value}
                {note && <small> ({note})</small>}
              </dd>
            </div>
          ))}
        </dl>
      )}

      <Trends name={name} />

      <CountryRanks name={name} onOpen={onOpen} />

      <Brief place={name} kind="country" />

      {facts && (
        <p className="profile-source">
          Facts: Wikidata; population: World Bank. Leaders and description:{' '}
          <a href={facts.wiki} target="_blank" rel="noreferrer">
            Wikipedia
          </a>{' '}
          (CC BY-SA). Checked {profile.updated}. Story counts come from the headlines we collect.
        </p>
      )}
    </section>
  )
}

export default CountryProfile
