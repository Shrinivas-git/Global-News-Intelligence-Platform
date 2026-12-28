import { useEffect, useRef, useState } from 'react'
import { countries } from '../mapData'

// Opening scene: the countries appear as dots on a spinning globe, news arcs fly
// between cities, then the globe unrolls into the flat map.

const RAD = Math.PI / 180
const TOTAL_MS = 5200

const cities: [number, number][] = [
  [-77, 38.9], [-0.1, 51.5], [37.6, 55.7], [77.2, 28.6], [116.4, 39.9],
  [139.7, 35.7], [31.2, 30], [-47.9, -15.8], [151.2, -33.9], [28, -26.2],
]

function borderDots() {
  const dots: [number, number][] = []
  for (const { geometry } of countries.features) {
    const polygons =
      geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates
    for (const [ring] of polygons) {
      let last: number[] | undefined
      for (const point of ring) {
        // Keep the dots about evenly spaced.
        if (last && Math.hypot(point[0] - last[0], point[1] - last[1]) < 0.9) continue
        last = point
        dots.push([((point[0] + 540) % 360) - 180, point[1]])
      }
    }
  }
  return dots
}

const clamp = (value: number) => Math.min(1, Math.max(0, value))
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)

function Intro({ onDone }: { onDone: () => void }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [leaving, setLeaving] = useState(false)

  useEffect(() => {
    const canvas = canvasRef.current!
    const context = canvas.getContext('2d')!
    const dots = borderDots()
    const ratio = Math.min(window.devicePixelRatio || 1, 2)
    let width = 0
    let height = 0
    let frame = 0

    const resize = () => {
      width = window.innerWidth
      height = window.innerHeight
      canvas.width = width * ratio
      canvas.height = height * ratio
      context.setTransform(ratio, 0, 0, ratio, 0, 0)
    }
    resize()
    window.addEventListener('resize', resize)

    const start = performance.now()
    const draw = (now: number) => {
      const elapsed = now - start
      const radius = Math.min(width, height) * 0.34
      const flatWidth = Math.min(width * 0.92, height * 1.5)
      const spin = 80 - elapsed * 0.045

      // Screen position of a point: on the globe, then blended towards flat.
      const place = (lon: number, lat: number, flat: number, lift = 0) => {
        const lambda = (lon - spin) * RAD
        const phi = lat * RAD
        const size = radius * (1 + lift)
        const x = size * Math.cos(phi) * Math.sin(lambda)
        const y = -size * Math.sin(phi)
        const front = Math.cos(phi) * Math.cos(lambda)
        return {
          x: width / 2 + x + ((lon / 360) * flatWidth - x) * flat,
          y: height / 2 + y + ((-lat / 360) * flatWidth - y - lift * radius) * flat,
          alpha: front > 0 ? 0.35 + front * 0.65 : 0.08,
        }
      }

      context.fillStyle = '#030a14'
      context.fillRect(0, 0, width, height)

      const unroll = clamp((elapsed - 2500) / 1600)

      // Glow behind the globe.
      const glow = context.createRadialGradient(
        width / 2, height / 2, radius * 0.6, width / 2, height / 2, radius * 1.7,
      )
      glow.addColorStop(0, 'rgba(36,214,186,0.20)')
      glow.addColorStop(1, 'rgba(36,214,186,0)')
      context.globalAlpha = 1 - unroll
      context.fillStyle = glow
      context.fillRect(0, 0, width, height)

      dots.forEach(([lon, lat], index) => {
        // West unrolls first, so it sweeps like a wave.
        const flat = ease(clamp(unroll * 1.6 - ((lon + 180) / 360) * 0.6))
        const appear = clamp((elapsed - (index % 97) * 9) / 500)
        const point = place(lon, lat, flat, (1 - ease(appear)) * 1.4)
        context.globalAlpha = appear * (point.alpha + (0.9 - point.alpha) * flat)
        context.fillStyle = index % 41 === 0 ? '#f7be50' : '#4fe3cf'
        context.fillRect(point.x, point.y, 1.6, 1.6)
      })

      // News arcs with a bright head.
      context.lineWidth = 1.5
      cities.forEach((from, index) => {
        const to = cities[(index + 3) % cities.length]
        const progress = clamp((elapsed - 500 - index * 170) / 900)
        if (!progress || unroll >= 1) return
        const turn = ((to[0] - from[0] + 540) % 360) - 180
        let head = { x: 0, y: 0 }
        context.beginPath()
        for (let step = 0; step <= 40 * progress; step++) {
          const t = step / 40
          head = place(
            from[0] + turn * t,
            from[1] + (to[1] - from[1]) * t,
            0,
            Math.sin(Math.PI * t) * 0.28,
          )
          if (step) context.lineTo(head.x, head.y)
          else context.moveTo(head.x, head.y)
        }
        context.globalAlpha = (1 - clamp(unroll * 2)) * 0.8
        context.strokeStyle = '#f04d67'
        context.stroke()
        context.fillStyle = '#ffffff'
        context.beginPath()
        context.arc(head.x, head.y, 2.4, 0, Math.PI * 2)
        context.fill()
      })

      context.globalAlpha = 1
      if (elapsed > TOTAL_MS - 600) setLeaving(true)
      if (elapsed > TOTAL_MS) onDone()
      else frame = requestAnimationFrame(draw)
    }
    frame = requestAnimationFrame(draw)

    const onKey = (event: KeyboardEvent) => event.key === 'Escape' && onDone()
    window.addEventListener('keydown', onKey)

    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('resize', resize)
      window.removeEventListener('keydown', onKey)
    }
  }, [onDone])

  return (
    <div className={leaving ? 'intro intro-leaving' : 'intro'}>
      <canvas ref={canvasRef} aria-hidden="true" />
      <div className="intro-title">
        <img className="intro-logo" src="/favicon.svg" alt="" />
        {'ORBIVECT'.split('').map((letter, index) => (
          <span key={index} style={{ animationDelay: `${1 + index * 0.06}s` }}>
            {letter === ' ' ? '\u00a0' : letter}
          </span>
        ))}
        <p>The world, as it happens</p>
      </div>
      <button type="button" className="intro-skip" onClick={onDone}>
        Skip
      </button>
    </div>
  )
}

export default Intro
