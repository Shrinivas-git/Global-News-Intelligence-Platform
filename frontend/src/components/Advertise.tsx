import { useState } from 'react'

const empty = { name: '', email: '', company: '', message: '', website: '' }

function Advertise() {
  const [form, setForm] = useState(empty)
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)

  const field = (name: keyof typeof empty) => ({
    value: form[name],
    onChange: (event: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      setForm({ ...form, [name]: event.target.value }),
  })

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setBusy(true)
    try {
      const response = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      const body = await response.json()
      if (response.ok) setForm(empty)
      setStatus(
        response.ok
          ? body.message
          : typeof body.detail === 'string'
            ? body.detail
            : 'Please check your details.',
      )
    } catch {
      setStatus('Could not reach the server.')
    }
    setBusy(false)
  }

  return (
    <section className="subscribe advertise" id="advertise">
      <p className="eyebrow">Ads and promotions</p>
      <h2>Advertise with Orbivect</h2>
      <p className="advertise-intro">
        Want to reach people who follow world and Indian news? Tell us what you have in mind.
      </p>
      <form onSubmit={submit}>
        <div className="subscribe-row">
          <input type="text" required maxLength={60} placeholder="Your name" aria-label="Your name" {...field('name')} />
          <input type="email" required maxLength={254} placeholder="Your email" aria-label="Your email" {...field('email')} />
          <input type="text" maxLength={80} placeholder="Company (optional)" aria-label="Company" {...field('company')} />
        </div>
        <textarea required minLength={10} maxLength={1500} rows={4} placeholder="What would you like to promote?" aria-label="Message" {...field('message')} />
        {/* Hidden from people; only automatic spam programs fill it in. */}
        <input className="trap" type="text" tabIndex={-1} autoComplete="off" aria-hidden="true" {...field('website')} />
        <div className="subscribe-row">
          <button type="submit" disabled={busy}>
            {busy ? 'Sending…' : 'Send enquiry'}
          </button>
        </div>
        <p className="subscribe-note" role="status">
          {status || 'We use your details only to reply to you.'}
        </p>
      </form>
    </section>
  )
}

export default Advertise
