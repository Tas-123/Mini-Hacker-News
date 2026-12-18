import { Link } from 'react-router-dom'
import { formatRelativeTime } from '../../api/news'
import type { ArticleListItem } from '../../types/api'

type ArticleCardProps = {
  article: ArticleListItem
}

function ArticleCard({ article }: ArticleCardProps) {
  return (
    <Link
      to={`/article/${article.slug}`}
      className="article-card"
      key={article.id}
    >
      <div className={`article-art ${article.theme}`}>
        <span>{article.icon}</span>
      </div>

      <div className="article-content">
        <div className="article-meta">
          <span className="article-category">
            {article.category.name}
          </span>
          <span>{formatRelativeTime(article.published_at)}</span>
        </div>
        <h3>{article.title}</h3>
        <p>{article.excerpt}</p>
        <div className="article-footer">
          <span>{article.source}</span>
          <span>{article.read_time}</span>
        </div>
      </div>
      <span className="article-arrow">↗</span>
    </Link>
  )
}

export default ArticleCard
