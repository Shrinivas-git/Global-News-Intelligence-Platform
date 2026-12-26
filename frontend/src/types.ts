export interface Article {
  title: string
  url: string
  source: string
  category: string
  published: string | null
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
}
