import { useEffect, useState } from 'react'
import { reducedMotion } from '../motion'

/** A number that climbs from zero to its value. */
function CountUp({ value, format = String }: { value: number; format?: (n: number) => string }) {
  const [shown, setShown] = useState(() => (reducedMotion() ? value : 0))

  useEffect(() => {
    if (reducedMotion()) return
    let frame = 0
    let start: number | undefined
    const step = (time: number) => {
      start ??= time
      const part = Math.min(1, (time - start) / 900)
      // Fast at first, then settling.
      setShown(part === 1 ? value : Math.round(value * (1 - (1 - part) ** 3)))
      if (part < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [value])

  // Without movement the newest value is shown at once.
  return <>{format(reducedMotion() ? value : shown)}</>
}

export default CountUp
