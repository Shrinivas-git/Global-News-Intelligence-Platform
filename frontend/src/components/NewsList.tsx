import { categoryColors } from '../categories'
import Share from './Share'
import Thumbnail from './Thumbnail'
import type { Article } from '../types'

function ago(published: string) {
  const minutes = Math.max(0, Math.round((Date.now() - Date.parse(published)) / 60000))
  if (minutes < 60) return `${minutes} min ago`
  if (minutes < 1440) return `${Math.round(minutes / 60)} h ago`
  return `${Math.round(minutes / 1440)} d ago`
}

interface NewsListProps {
  articles: Article[]
  saved: Article[]
  onToggleSave: (article: Article) => void
}

function NewsList({ articles, saved, onToggleSave }: NewsListProps) {
  return (
    <ul className="news-list">
      {articles.map((article, index) => {
        const isSaved = saved.some((item) => item.url === article.url)
        return (
          <li key={article.url} style={{ animationDelay: `${Math.min(index, 12) * 45}ms` }}>
            <Thumbnail image={article.image} url={article.url} category={article.category} />
            <em style={{ color: categoryColors[article.category] }}>{article.category}</em>
            {article.trade && <mark className="trade-tag">Trade</mark>}
            <a className="headline" href={article.url} target="_blank" rel="noreferrer">
              {article.title}
            </a>
            <span>
              {article.source}
              {article.published && ` · ${ago(article.published)}`}
            </span>
            {article.also?.length > 0 && (
              <span className="also">
                Also:{' '}
                {article.also.map((other) => (
                  <a key={other.url} href={other.url} target="_blank" rel="noreferrer">
                    {other.source}
                  </a>
                ))}
              </span>
            )}
            <div className="story-actions">
              <button type="button" aria-pressed={isSaved} onClick={() => onToggleSave(article)}>
                {isSaved ? '★ Saved' : '☆ Save'}
              </button>
              <Share link={article.url} title={article.title} />
            </div>
          </li>
        )
      })}
    </ul>
  )
}

export default NewsList
