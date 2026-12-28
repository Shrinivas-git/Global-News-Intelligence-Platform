import { useState } from 'react'
import { categoryColors } from '../categories'

function Subscribe({ country }: { country: string }) {
  const [email, setEmail] = useState('')
  const [topics, setTopics] = useState<string[]>([])
  const [onlyCountry, setOnlyCountry] = useState(false)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!topics.length) return setMessage('Pick at least one topic.')
    setBusy(true)
    try {
      const response = await fetch('/api/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, topics, country: onlyCountry ? country : '' }),
      })
      const body = await response.json()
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
        {country && (
          <label className="only-country">
            <input
              type="checkbox"
              checked={onlyCountry}
              onChange={(event) => setOnlyCountry(event.target.checked)}
            />
            Only news about {country}
          </label>
        )}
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
        </div>
        <p className="subscribe-note" role="status">
          {message || 'We email you a link to confirm. Unsubscribe any time.'}
        </p>
      </form>
    </section>
  )
}

export default Subscribe
