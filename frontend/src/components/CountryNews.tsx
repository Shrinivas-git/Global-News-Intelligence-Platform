import { useEffect, useState } from 'react'

interface Article {
  title: string
  url: string
  source: string
  published: string | null
}

type State =
  | { status: 'loading' }
  | { status: 'error' }
  | { status: 'ready'; articles: Article[] }

// Give it key={country}, so a new selection starts from "loading".
function CountryNews({ country }: { country: string }) {
  const [state, setState] = useState<State>({ status: 'loading' })

  useEffect(() => {
    const controller = new AbortController()

    fetch(`/api/news?country=${encodeURIComponent(country)}`, {
      signal: controller.signal,
    })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        return response.json() as Promise<{ articles: Article[] }>
      })
      .then(({ articles }) => setState({ status: 'ready', articles }))
      .catch(() => {
        if (!controller.signal.aborted) setState({ status: 'error' })
      })

    return () => controller.abort()
  }, [country])

  if (state.status === 'loading') {
    return <p className="panel-copy">Loading news…</p>
  }

  if (state.status === 'error') {
    return (
      <p className="panel-copy">
        Could not load the news. Check that the backend is running.
      </p>
    )
  }

  if (state.articles.length === 0) {
    return (
      <p className="panel-copy">
        No recent headlines from BBC or Al Jazeera mention this country.
      </p>
    )
  }

  return (
    <ul className="news-list">
      {state.articles.map((article) => (
        <li key={article.url}>
          <a href={article.url} target="_blank" rel="noreferrer">
            {article.title}
          </a>
          <span>
            {article.source}
            {article.published &&
              ` · ${new Date(article.published).toLocaleString()}`}
          </span>
        </li>
      ))}
    </ul>
  )
}

export default CountryNews
