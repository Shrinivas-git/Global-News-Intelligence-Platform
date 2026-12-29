export interface Article {
  title: string
  url: string
  source: string
  category: string
  trade?: boolean
  published: string | null
  image?: string
  also: { source: string; url: string }[]
}

export interface NewsResponse {
  total: number
  articles: Article[]
  categories: Record<string, number>
  sources: string[]
}

export interface Filters {
  q: string
  category: string
  hours: number
  source: string
  sort: 'newest' | 'oldest' | 'source'
  trade: boolean
}
