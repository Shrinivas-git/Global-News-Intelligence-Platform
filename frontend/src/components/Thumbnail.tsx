import { useState } from 'react'
import { categoryColors } from '../categories'

interface ThumbnailProps {
  image?: string
  url: string
  category?: string
}

// The publisher's own picture, linked to the story. Without one, or if it does
// not load, a box in the topic's colour.
function Thumbnail({ image, url, category = 'News' }: ThumbnailProps) {
  const [broken, setBroken] = useState(false)
  return (
    <a
      className="thumb"
      href={url}
      target="_blank"
      rel="noreferrer"
      // The headline is the same link, so this one is skipped by the keyboard.
      tabIndex={-1}
      aria-hidden="true"
      style={{ '--topic': categoryColors[category] ?? '#55d6c9' } as React.CSSProperties}
    >
      {image && !broken ? (
        <img
          src={image}
          alt=""
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          onError={() => setBroken(true)}
        />
      ) : (
        <b>{category}</b>
      )}
    </a>
  )
}

export default Thumbnail
