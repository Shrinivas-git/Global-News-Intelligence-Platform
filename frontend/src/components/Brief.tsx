import { useEffect, useState } from 'react'

interface BriefData {
  total: number
  topics: string[]
  top: { title: string; url: string }[]
}

// Give it key={country}, so a new selection starts empty.
function Brief({ country }: { country: string }) {
  const [brief, setBrief] = useState<BriefData>()

  useEffect(() => {
    const controller = new AbortController()
    fetch(`/api/brief?country=${encodeURIComponent(country)}`, { signal: controller.signal })
      .then((response) => (response.ok ? (response.json() as Promise<BriefData>) : undefined))
      .then(setBrief)
      .catch(() => {})
    return () => controller.abort()
  }, [country])

  if (!brief || brief.total === 0) return null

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
