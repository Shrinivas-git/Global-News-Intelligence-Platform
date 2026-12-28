import { useEffect, useState } from 'react'

interface BriefData {
  total: number
  topics: string[]
  top: { title: string; url: string }[]
  ai: { summary: string; sources: { title: string; url: string }[] } | null
}

// Give it key={place}, so a new selection starts empty.
function Brief({ place, kind }: { place: string; kind: 'country' | 'state' }) {
  const [brief, setBrief] = useState<BriefData>()

  useEffect(() => {
    const controller = new AbortController()
    fetch(`/api/brief?${kind}=${encodeURIComponent(place)}`, { signal: controller.signal })
      .then((response) => (response.ok ? (response.json() as Promise<BriefData>) : undefined))
      .then(setBrief)
      .catch(() => {})
    return () => controller.abort()
  }, [place, kind])

  if (!brief || brief.total === 0) return null

  if (brief.ai) {
    return (
      <div className="brief">
        <strong>AI summary</strong>
        <p>{brief.ai.summary}</p>
        <ul>
          {brief.ai.sources.map((item) => (
            <li key={item.url}>
              <a href={item.url} target="_blank" rel="noreferrer">
                {item.title}
              </a>
            </li>
          ))}
        </ul>
        <small>Written by AI from these headlines. It can be wrong.</small>
      </div>
    )
  }

  return (
    <div className="brief">
      <strong>Last 24 hours</strong>
      <p>
        {brief.total} {brief.total === 1 ? 'story' : 'stories'}
        {brief.topics.length > 0 && `, mostly ${brief.topics.join(' and ')}`}.
      </p>
      <ul>
        {brief.top.map((item) => (
          <li key={item.url}>
            <a href={item.url} target="_blank" rel="noreferrer">
              {item.title}
            </a>
          </li>
        ))}
      </ul>
      <small>Made automatically by counting, not written by AI.</small>
    </div>
  )
}

export default Brief
