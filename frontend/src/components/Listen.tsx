import { useEffect, useState } from 'react'
import type { Article } from '../types'

const canSpeak = 'speechSynthesis' in window

// Reads the first ten headlines aloud, with the browser's own voice.
// Give it a key, so a new list stops the old reading.
function Listen({ articles }: { articles: Article[] }) {
  const [playing, setPlaying] = useState(false)

  useEffect(
    () => () => {
      if (canSpeak) window.speechSynthesis.cancel()
    },
    [],
  )

  if (!canSpeak || !articles.length) return null

  const toggle = () => {
    window.speechSynthesis.cancel()
    if (playing) return setPlaying(false)
    const lines = articles.slice(0, 10).map((article) => {
      const line = new SpeechSynthesisUtterance(`${article.title}. From ${article.source}.`)
      line.lang = 'en'
      return line
    })
    lines[lines.length - 1].onend = () => setPlaying(false)
    lines.forEach((line) => window.speechSynthesis.speak(line))
    setPlaying(true)
  }

  return (
    <button type="button" className="follow listen" aria-pressed={playing} onClick={toggle}>
      {playing ? '■ Stop reading' : '▶ Listen to headlines'}
    </button>
  )
}

export default Listen
