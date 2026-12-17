import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ApiError, fetchCategoryBySlug, formatRelativeTime } from '../api/news'
import type { CategoryDetailResponse } from '../types/api'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function CategoryPage() {
  const { slug } = useParams()
  const [category, setCategory] = useState<CategoryDetailResponse | null>(null)
  const [loadedSlug, setLoadedSlug] = useState<string | null>(null)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const isInvalidSlug = !slug || slug === 'all-news'
  const loading = !isInvalidSlug && loadedSlug !== slug

  useEffect(() => {
    if (!slug || slug === 'all-news') {
      return
    }

    const controller = new AbortController()

    fetchCategoryBySlug(slug, controller.signal)
      .then((data) => {
        setCategory(data)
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
        setError(err instanceof Error ? err.message : 'Unable to load category.')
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
            <h1>Loading category...</h1>
            <p>Fetching stories for this category.</p>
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
            <h1>Unable to load category</h1>
            <p>{error}</p>
            <Link to="/">Back to homepage</Link>
          </div>
        </main>
        <Footer />
      </div>
    )
  }

  if (isInvalidSlug || notFound || !category) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <div className="empty-state">
            <span>⌕</span>
            <h1>Category not found</h1>
            <p>The category you're looking for doesn't exist.</p>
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

        <div className="section-heading">
          <div>
            <div className="section-kicker">CATEGORY</div>
            <h1>{category.name}</h1>
            <p>Explore the latest stories in {category.name}.</p>
          </div>
          <span className="article-count">
            {category.article_count} ARTICLES
          </span>
        </div>

        {category.articles.length > 0 ? (
          <div className="article-list">
            {category.articles.map((article) => (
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
            ))}
          </div>
        ) : (
          <div className="empty-state">
            <span>⌕</span>
            <h3>No stories in this category yet</h3>
            <p>Check back later or explore other cybersecurity topics.</p>
            <Link to="/">Back to homepage</Link>
          </div>
        )}
      </main>
      <Footer />
    </div>
  )
}

export default CategoryPage
