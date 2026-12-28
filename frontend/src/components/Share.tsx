import { useEffect, useRef, useState } from 'react'

// Simple line drawings, not the companies' logos.
const ICONS = {
  share: 'M18 8a3 3 0 1 0-3-3 3 3 0 0 0 3 3ZM6 15a3 3 0 1 0-3-3 3 3 0 0 0 3 3Zm12 7a3 3 0 1 0-3-3 3 3 0 0 0 3 3ZM8.6 13.5l6.8 4M15.4 6.5l-6.8 4',
  close: 'M6 6l12 12M18 6 6 18',
  WhatsApp: 'M21 11.5a8.5 8.5 0 0 1-12.6 7.4L3 21l2.1-5.4A8.5 8.5 0 1 1 21 11.5ZM9 9.5c0 3 2.5 5.5 5.5 5.5',
  X: 'M4 4l16 16M20 4 4 20',
  Facebook: 'M15 3h-2a4 4 0 0 0-4 4v14M6 12h8',
  LinkedIn: 'M5 10v10M5 4.5v.5M11 20V10m0 4a4 4 0 0 1 8 0v6',
  Reddit: 'M12 9c-4.4 0-8 2.2-8 5s3.6 5 8 5 8-2.200 8-5-3.600-5-8-5Zm0 0 1.500-6 4 1M9 13v.5M15 13v.5M9.500 16c1.500 1 3.500 1 5 0',
  Email: 'M3 6h18v12H3ZM3 7l9 7 9-7',
  'Copy link': 'M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1',
  Copied: 'M5 12l5 5L20 7',
  'More apps': 'M5 12v.5M12 12v.5M19 12v.5',
}

function Icon({ name }: { name: keyof typeof ICONS }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  )
}

function links(url: string, title: string) {
  const u = encodeURIComponent(url)
  const t = encodeURIComponent(title)
  return [
    ['WhatsApp', `https://wa.me/?text=${encodeURIComponent(`${title} ${url}`)}`],
    ['X', `https://twitter.com/intent/tweet?url=${u}&text=${t}`],
    ['Facebook', `https://www.facebook.com/sharer/sharer.php?u=${u}`],
    ['LinkedIn', `https://www.linkedin.com/sharing/share-offsite/?url=${u}`],
    ['Reddit', `https://www.reddit.com/submit?url=${u}&title=${t}`],
    ['Email', `mailto:?subject=${t}&body=${encodeURIComponent(`${title}\n${url}`)}`],
  ] as const
}

// Shares a story if given one, or else the address of the page as it is now.
function Share({ link, title }: { link?: string; title?: string }) {
  const [open, setOpen] = useState(false)
  const [copied, setCopied] = useState(false)
  const box = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const close = (event: Event) => {
      const escape = event instanceof KeyboardEvent && event.key === 'Escape'
      const outside = event.type === 'pointerdown' && !box.current?.contains(event.target as Node)
      if (escape || outside) setOpen(false)
    }
    document.addEventListener('keydown', close)
    document.addEventListener('pointerdown', close)
    return () => {
      document.removeEventListener('keydown', close)
      document.removeEventListener('pointerdown', close)
    }
  }, [open])

  useEffect(() => {
    if (!copied) return
    const timer = setTimeout(() => setCopied(false), 1600)
    return () => clearTimeout(timer)
  }, [copied])

  const url = link ?? window.location.href
  const heading = title ?? document.title
  const copy = () =>
    navigator.clipboard
      .writeText(url)
      .then(() => setCopied(true))
      .catch(() => window.prompt('Copy this link', url))

  return (
    <div className={link ? 'share share-story' : 'share'} ref={box}>
      <button type="button" className="share-main" aria-expanded={open} onClick={() => setOpen(!open)}>
        <Icon name={open ? 'close' : 'share'} />
        Share
      </button>
      {open && (
        <div className="share-menu" role="group" aria-label={link ? 'Share this story' : 'Share this page'}>
          {links(url, heading).map(([name, href]) => (
            <a key={name} href={href} target="_blank" rel="noreferrer" aria-label={name} data-tip={name}>
              <Icon name={name} />
            </a>
          ))}
          <button
            type="button"
            className={copied ? 'share-copied' : undefined}
            aria-label="Copy link"
            data-tip={copied ? 'Copied' : 'Copy link'}
            onClick={copy}
          >
            <Icon name={copied ? 'Copied' : 'Copy link'} />
          </button>
          {typeof navigator.share === 'function' && (
            <button
              type="button"
              aria-label="More apps"
              data-tip="More apps"
              // Closing the menu of the phone is not an error.
              onClick={() => navigator.share({ title: heading, url }).catch(() => {})}
            >
              <Icon name="More apps" />
            </button>
          )}
        </div>
      )}
    </div>
  )
}

export default Share
