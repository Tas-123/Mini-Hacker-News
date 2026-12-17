import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError, fetchArticleBySlug, formatRelativeTime } from '../api/news'
import type { ArticleDetail } from '../types/api'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function ArticlePage() {
  const { slug } = useParams()
  const [article, setArticle] = useState<ArticleDetail | null>(null)
  const [loadedSlug, setLoadedSlug] = useState<string | null>(null)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const loading = Boolean(slug) && loadedSlug !== slug

  useEffect(() => {
    if (!slug) {
      return
    }

    const controller = new AbortController()

    fetchArticleBySlug(slug, controller.signal)
      .then((data) => {
        setArticle(data)
        setNotFound(false)
        setError(null)
        setLoadedSlug(slug)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        if (err instanceof ApiError && err.status === 404) {
          setNotFound(true)
          setError(null)
          setLoadedSlug(slug)
          return
        }
        setError(err instanceof Error ? err.message : 'Unable to load article.')
        setLoadedSlug(slug)
      })

    return () => controller.abort()
  }, [slug])

  if (loading) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <Link className="back-link" to="/">← Back to news</Link>
          <div className="empty-state">
            <span>⌕</span>
            <h1>Loading article...</h1>
            <p>Fetching the latest story details.</p>
          </div>
        </main>
        <Footer />
      </div>
    )
  }

  if (error) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <Link className="back-link" to="/">← Back to news</Link>
          <div className="empty-state">
            <span>⚠</span>
            <h1>Unable to load article</h1>
            <p>{error}</p>
            <Link to="/">Back to homepage</Link>
          </div>
        </main>
        <Footer />
      </div>
    )
  }

  if (notFound || !article) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <div className="empty-state">
            <span>⌕</span>
            <h1>Article not found</h1>
            <p>The article you're looking for doesn't exist or may have been moved.</p>
            <Link to="/">Back to homepage</Link>
          </div>
        </main>
        <Footer />
      </div>
    )
  }

  return (
    <div className="site-shell">
      <Header />
      <main className="content-section">
        <Link className="back-link" to="/">← Back to news</Link>

        <article className="featured-article">
          <div className={`article-art ${article.theme}`}>
            <span>{article.icon}</span>
          </div>

          <div className="featured-info">
            <div className="article-meta">
              <span className="article-category">{article.category.name}</span>
              <span>{formatRelativeTime(article.published_at)}</span>
            </div>

            <h1>{article.title}</h1>
            <p>{article.content || article.excerpt}</p>

            <div className="article-footer">
              <span>{article.author}</span>
              <span>{article.read_time}</span>
            </div>
          </div>
        </article>
      </main>
      <Footer />
    </div>
  )
}

export default ArticlePage
