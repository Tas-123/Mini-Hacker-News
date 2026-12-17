import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchArticles, formatRelativeTime } from '../api/news'
import type { ArticleListItem } from '../types/api'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function SearchPage() {
  const [searchParams] = useSearchParams()
  const query = searchParams.get('q')?.trim() || ''
  const [results, setResults] = useState<ArticleListItem[]>([])
  const [loadedQuery, setLoadedQuery] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loading = Boolean(query) && loadedQuery !== query

  useEffect(() => {
    if (!query) {
      return
    }

    const controller = new AbortController()

    fetchArticles({ q: query, pageSize: 50, signal: controller.signal })
      .then((data) => {
        setResults(data.items)
        setError(null)
        setLoadedQuery(query)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        setError(err instanceof Error ? err.message : 'Unable to search articles.')
        setLoadedQuery(query)
      })

    return () => controller.abort()
  }, [query])

  return (
    <div className="site-shell">
      <Header />

      <main className="content-section">
        <Link className="back-link" to="/">← Back to news</Link>

        <div className="section-heading">
          <div>
            <div className="section-kicker">SEARCH RESULTS</div>
            <h1>Search: <span>{query || 'All News'}</span></h1>
            <p>
              {query
                ? `Results matching "${query}".`
                : 'Enter a search term to find articles.'}
            </p>
          </div>

          <span className="article-count">
            {query && !loading && !error ? `${results.length} ARTICLES` : '0 ARTICLES'}
          </span>
        </div>

        {loading ? (
          <div className="empty-state">
            <span>⌕</span>
            <h3>Searching stories...</h3>
            <p>Looking up articles matching "{query}".</p>
          </div>
        ) : error ? (
          <div className="empty-state">
            <span>⚠</span>
            <h3>Search failed</h3>
            <p>{error}</p>
            <Link to="/">Back to homepage</Link>
          </div>
        ) : query && results.length > 0 ? (
          <div className="article-list">
            {results.map((article) => (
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
            <h3>{query ? 'No stories found' : 'Search for something'}</h3>
            <p>
              {query
                ? 'Try a different keyword.'
                : 'Go back to the homepage to explore security news.'}
            </p>
            <Link to="/">Back to homepage</Link>
          </div>
        )}
      </main>

      <Footer />
    </div>
  )
}

export default SearchPage
