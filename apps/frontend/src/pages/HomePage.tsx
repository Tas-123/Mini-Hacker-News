import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { fetchArticles, fetchCategories, formatRelativeTime } from '../api/news'
import { trending } from '../data/articles'
import type { ArticleListItem, CategoryListItem } from '../types/api'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function HomePage() {
  const navigate = useNavigate()
  const { hash, key } = useLocation()
  const [activeCategory, setActiveCategory] = useState('All News')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [categories, setCategories] = useState<CategoryListItem[]>([])
  const [articles, setArticles] = useState<ArticleListItem[]>([])
  const [featuredArticle, setFeaturedArticle] = useState<ArticleListItem | null>(null)
  const [totalArticles, setTotalArticles] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [loadedKey, setLoadedKey] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const pageSize = 4
  const requestKey = `${page}:${search.trim()}`
  const loading = loadedKey !== requestKey

  useEffect(() => {
    if (!hash) {
      return
    }

    const target = document.getElementById(hash.slice(1))
    if (target) {
      target.scrollIntoView({ behavior: 'smooth' })
    }
  }, [hash, key])

  useEffect(() => {
    const controller = new AbortController()

    fetchCategories(controller.signal)
      .then((data) => {
        setCategories(data.items)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        // Keep All News button usable even if categories fail to load
      })

    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()

    fetchArticles({
      page,
      pageSize,
      q: search.trim() || undefined,
      signal: controller.signal,
    })
      .then((data) => {
        setArticles(data.items)
        setTotalArticles(data.total)
        setTotalPages(data.total_pages)
        setFeaturedArticle(data.featured)
        setError(null)
        setLoadedKey(requestKey)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        setError(err instanceof Error ? err.message : 'Unable to load articles.')
        setLoadedKey(requestKey)
      })

    return () => controller.abort()
  }, [page, search, requestKey])

  function changeCategory(category: string) {
    setActiveCategory(category)
    setPage(1)
  }

  function changeSearch(value: string) {
    setSearch(value)
    setPage(1)
  }

  return (
    <div className="site-shell">
      <Header />

      <main>
        <section className="hero-section">
          <div className="hero-content">
            <div className="eyebrow">
              <span className="live-dot" />
              YOUR CYBERSECURITY NEWSROOM
            </div>

            <h1>
              Stay ahead of
              <br />
              <span>the threats.</span>
            </h1>

            <p>
              The latest cybersecurity news, vulnerabilities, threat
              intelligence and research — all in one place.
            </p>

            <div className="hero-actions">
              <a href="#latest" className="primary-button">
                Explore latest news <span>→</span>
              </a>
              <a href="#categories" className="secondary-button">
                Browse categories
              </a>
            </div>

            <div className="hero-meta">
              <span><strong>01</strong> Independent coverage</span>
              <span><strong>02</strong> Security insights</span>
            </div>
          </div>

          <div className="hero-visual" aria-hidden="true">
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="visual-core">
              <span className="core-shield">⬡</span>
              <span className="core-check">✓</span>
            </div>
            <div className="floating-card card-top">
              <span className="status-dot" />
              THREAT MONITORING
              <strong>ACTIVE</strong>
            </div>
            <div className="floating-card card-bottom">
              <span>⌘</span>
              <div>
                <small>SECURITY INTELLIGENCE</small>
                <strong>Always informed.</strong>
              </div>
            </div>
          </div>
        </section>

        <section className="stats-strip" aria-label="Platform highlights">
          <div><strong>24/7</strong><span>Security coverage</span></div>
          <div><strong>Global</strong><span>Threat awareness</span></div>
          <div><strong>Curated</strong><span>Relevant updates</span></div>
          <div><strong>One place</strong><span>Security knowledge</span></div>
        </section>

        <section className="content-section" id="latest">
          <div className="section-heading">
            <div>
              <div className="section-kicker">THE NEWSROOM</div>
              <h2>Latest <span>security news.</span></h2>
              <p>Explore what's happening across the cybersecurity world.</p>
            </div>
            <span className="article-count">
              {totalArticles} ARTICLES
            </span>
          </div>

          <div className="news-layout">
            <div className="news-main">
              <div className="filter-toolbar" id="categories">
                <div className="category-list">
                  <button
                    className={`category-button ${
                      activeCategory === 'All News' ? 'selected' : ''
                    }`}
                    onClick={() => changeCategory('All News')}
                  >
                    All News
                  </button>
                  {categories.map((category) => (
                    <button
                      key={category.id}
                      className={`category-button ${
                        activeCategory === category.name ? 'selected' : ''
                      }`}
                      onClick={() => navigate(`/category/${category.slug}`)}
                    >
                      {category.name}
                    </button>
                  ))}
                </div>

                <label className="search-box">
                  <span>⌕</span>
                  <input
                    type="search"
                    placeholder="Search news..."
                    value={search}
                    onChange={(event) => changeSearch(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' && search.trim()) {
                        navigate(`/search?q=${encodeURIComponent(search.trim())}`)
                      }
                    }}
                    aria-label="Search news"
                  />
                  {search && (
                    <button
                      type="button"
                      className="clear-search"
                      onClick={() => changeSearch('')}
                      aria-label="Clear search"
                    >
                      ×
                    </button>
                  )}
                </label>
              </div>

              {page === 1 && activeCategory === 'All News' && !search && featuredArticle && (
                <Link
                  to={`/article/${featuredArticle.slug}`}
                  className="featured-article"
                >
                  <div className="featured-art">
                    <div className="featured-art-label">EDITOR'S PICK</div>
                    <div className="featured-symbol">⌘</div>
                    <div className="featured-art-caption">
                      <span>SECURITY</span>
                      <span>INTELLIGENCE</span>
                    </div>
                  </div>

                  <div className="featured-info">
                    <div className="article-meta">
                      <span className="article-category">FEATURED STORY</span>
                      <span>{formatRelativeTime(featuredArticle.published_at)}</span>
                    </div>
                    <h3>{featuredArticle.title}</h3>
                    <p>{featuredArticle.excerpt}</p>
                    <div className="article-footer">
                      <span>{featuredArticle.source}</span>
                      <span>{featuredArticle.read_time}</span>
                    </div>
                  </div>
                </Link>
              )}

              <div className="list-heading">
                <h3>Recent stories</h3>
                <span>NEWEST FIRST</span>
              </div>

              <div className="article-list">
                {loading && (
                  <div className="empty-state">
                    <span>⌕</span>
                    <h3>Loading stories...</h3>
                    <p>Fetching the latest cybersecurity coverage.</p>
                  </div>
                )}

                {!loading && error && (
                  <div className="empty-state">
                    <span>⚠</span>
                    <h3>Unable to load stories</h3>
                    <p>{error}</p>
                    <button
                      onClick={() => {
                        changeSearch('')
                        changeCategory('All News')
                      }}
                    >
                      Retry
                    </button>
                  </div>
                )}

                {!loading && !error && articles.map((article) => (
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

                {!loading && !error && articles.length === 0 && (
                  <div className="empty-state">
                    <span>⌕</span>
                    <h3>No stories found</h3>
                    <p>Try another search term or select a different category.</p>
                    <button
                      onClick={() => {
                        changeSearch('')
                        changeCategory('All News')
                      }}
                    >
                      Clear filters
                    </button>
                  </div>
                )}
              </div>

              {!loading && !error && totalArticles > 0 && (
                <div className="pagination">
                  <span>
                    Page {page} of {totalPages}
                  </span>
                  <div>
                    <button
                      disabled={page === 1}
                      onClick={() => setPage((current) => current - 1)}
                    >
                      ← Previous
                    </button>
                    <button
                      disabled={page === totalPages}
                      onClick={() => setPage((current) => current + 1)}
                    >
                      Next →
                    </button>
                  </div>
                </div>
              )}
            </div>

            <aside className="sidebar" id="trending">
              <div className="sidebar-card">
                <div className="sidebar-title">
                  <h3>Trending now</h3>
                  <span>↗</span>
                </div>
                <div className="trending-list">
                  {trending.map((item, index) => (
                    <div className="trending-item" key={item}>
                      <span className="trending-number">
                        0{index + 1}
                      </span>
                      <strong>{item}</strong>
                    </div>
                  ))}
                </div>
              </div>

              <div className="newsletter-card">
                <div className="newsletter-icon">✳</div>
                <span className="section-kicker">STAY INFORMED</span>
                <h3>Security news, without the noise.</h3>
                <p>
                  Your destination for cybersecurity updates and
                  research.
                </p>
                <a href="#latest">Explore the newsroom →</a>
              </div>

              <div className="sidebar-note">
                <span className="live-dot" />
                <div>
                  <strong>Built for security awareness</strong>
                  <p>Independent cybersecurity news and insights.</p>
                </div>
              </div>
            </aside>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  )
}

export default HomePage
