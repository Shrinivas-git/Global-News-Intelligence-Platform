import { useEffect, useState } from 'react'

export interface Rank {
  id: string
  category: string
  title: string
  unit: string
  place: number
  of: number
  value: number | string
  year?: string
}

// Every list a country appears in. Undefined while loading, null if it failed.
export function useRanks(country: string) {
  const [result, setResult] = useState<{ country: string; ranks: Rank[] | null }>()

  useEffect(() => {
    if (!country) return
    const controller = new AbortController()
    const { signal } = controller
    fetch(`/api/country-ranks?name=${encodeURIComponent(country)}`, { signal })
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        return response.json() as Promise<{ ranks: Rank[] }>
      })
      .then(({ ranks }) => setResult({ country, ranks }))
      .catch(() => !signal.aborted && setResult({ country, ranks: null }))
    return () => controller.abort()
  }, [country])

  return result?.country === country ? result.ranks : undefined
}
