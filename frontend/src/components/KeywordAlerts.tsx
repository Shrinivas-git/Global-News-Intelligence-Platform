import { useEffect, useState } from 'react'
import { canNotify } from '../notify'
import { useStored } from '../storage'
import type { Article, NewsResponse } from '../types'

export interface Alert {
  label: string
  article: Article
}

interface KeywordAlertsProps {
  tick: number
  onShow: (word: string) => void
  onNews: (alert: Alert) => void
}

const MAX_WORDS = 5

function KeywordAlerts({ tick, onShow, onNews }: KeywordAlertsProps) {
  const [words, setWords] = useStored<string[]>('alertWords', [])
  const [counts, setCounts] = useState<Record<string, number>>({})
  const [draft, setDraft] = useState('')
  const [wanted, setWanted] = useStored('notify', false)
  const [permission, setPermission] = useState(canNotify ? Notification.permission : 'denied')
  const notifying = wanted && permission === 'granted'

  const toggleNotify = async () => {
    if (notifying) return setWanted(false)
    const answer = await Notification.requestPermission()
    setPermission(answer)
    setWanted(answer === 'granted')
  }

  useEffect(() => {
    const controller = new AbortController()
    words.forEach((word) => {
      const query = new URLSearchParams({ q: word, hours: '24', limit: '1' })
      fetch(`/api/news?${query}`, { signal: controller.signal })
        .then((response) => (response.ok ? (response.json() as Promise<NewsResponse>) : undefined))
        .then((data) => {
          if (!data) return
          setCounts((current) => ({ ...current, [word]: data.total }))
          const [latest] = data.articles
          if (!latest) return
          // Show each newest story only once, also after a refresh.
          const seenKey = `alertSeen:${word}`
          if (localStorage.getItem(seenKey) === latest.url) return
          localStorage.setItem(seenKey, latest.url)
          onNews({ label: `New for “${word}”`, article: latest })
        })
        .catch(() => {})
    })
    return () => controller.abort()
  }, [words, tick, onNews])

  const add = (event: React.FormEvent) => {
    event.preventDefault()
    const word = draft.trim().toLowerCase()
    if (word && !words.includes(word) && words.length < MAX_WORDS) setWords([...words, word])
    setDraft('')
  }

  return (
    <div className="keyword-alerts">
      <strong>My alerts</strong>
      {words.map((word) => (
        <span key={word} className="keyword">
          <button type="button" onClick={() => onShow(word)} title="Show these stories">
            {word} <small>{counts[word] ?? '…'}</small>
          </button>
          <button
            type="button"
            aria-label={`Remove alert ${word}`}
            onClick={() => setWords(words.filter((item) => item !== word))}
          >
            ×
          </button>
        </span>
      ))}
      {words.length < MAX_WORDS && (
        <form onSubmit={add}>
          <input
            value={draft}
            maxLength={40}
            placeholder="e.g. rice export"
            aria-label="Word or phrase to watch"
            onChange={(event) => setDraft(event.target.value)}
          />
          <button type="submit">Add</button>
        </form>
      )}
      {canNotify && (
        <button type="button" className="notify" aria-pressed={notifying} onClick={toggleNotify}>
          🔔 {notifying ? 'Notifications on' : 'Notify me'}
        </button>
      )}
      <em>
        {permission === 'denied' && canNotify
          ? 'Notifications are blocked in your browser settings.'
          : 'Works while this page is open.'}
      </em>
    </div>
  )
}

export default KeywordAlerts
