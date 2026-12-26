import { categoryColors } from '../categories'
import type { Article } from '../types'

function ago(published: string) {
  const minutes = Math.max(0, Math.round((Date.now() - Date.parse(published)) / 60000))
  if (minutes < 60) return `${minutes} min ago`
  if (minutes < 1440) return `${Math.round(minutes / 60)} h ago`
  return `${Math.round(minutes / 1440)} d ago`
}

function NewsList({ articles }: { articles: Article[] }) {
  return (
    <ul className="news-list">
      {articles.map((article, index) => (
        <li key={article.url} style={{ animationDelay: `${Math.min(index, 12) * 45}ms` }}>
          <em style={{ color: categoryColors[article.category] }}>{article.category}</em>
          <a href={article.url} target="_blank" rel="noreferrer">
            {article.title}
          </a>
          <span>
            {article.source}
            {article.published && ` · ${ago(article.published)}`}
          </span>
        </li>
      ))}
    </ul>
  )
}

export default NewsList
