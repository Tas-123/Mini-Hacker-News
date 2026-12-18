import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { fetchArticles, fetchCategories, formatRelativeTime } from '../api/news'
import { trending } from '../data/trending'
import { useApiResource } from '../hooks/useApiResource'
import ArticleCard from '../components/ui/ArticleCard'
import EmptyState from '../components/ui/EmptyState'
import LoadingState from '../components/ui/LoadingState'
import Pagination from '../components/ui/Pagination'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function HomePage() {
  const navigate = useNavigate()
  const { hash, key } = useLocation()
  const [activeCategory, setActiveCategory] = useState('All News')
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [page, setPage] = useState(1)

  const categoriesResource = useApiResource(
    (signal) => fetchCategories(signal),
    [],
  )
  const categories = categoriesResource.data?.items ?? []

  const pageSize = 4
  const articlesResource = useApiResource(
    (signal) =>
      fetchArticles({
        page,
        pageSize,
        q: debouncedSearch.trim() || undefined,
        signal,
      }),
    [page, debouncedSearch.trim()],
    { fallbackError: 'Unable to load articles.' },
  )

  const articles = articlesResource.data?.items ?? []
  const featuredArticle = articlesResource.data?.featured ?? null
  const showFeaturedArticle =
    page === 1 && activeCategory === 'All News' && !search
  const visibleArticles =
    showFeaturedArticle && featuredArticle
      ? articles.filter((article) => article.id !== featuredArticle.id)
      : articles
  const totalArticles = articlesResource.data?.total ?? 0
  const totalPages = articlesResource.data?.total_pages ?? 1
  const loading = articlesResource.loading
  const error = articlesResource.error

  useEffect(() => {
    const handle = setTimeout(() => setDebouncedSearch(search), 350)
    return () => clearTimeout(handle)
  }, [search])

  useEffect(() => {
    if (!hash) {
      return
    }

    const target = document.getElementById(hash.slice(1))
    if (target) {
      target.scrollIntoView({ behavior: 'smooth' })
    }
  }, [hash, key])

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

              {showFeaturedArticle && featuredArticle && (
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
                  <LoadingState
                    title="Loading stories..."
                    message="Fetching the latest cybersecurity coverage."
                  />
                )}

                {!loading && error && (
                  <EmptyState
                    icon="⚠"
                    title="Unable to load stories"
                    message={error}
                  >
                    <button
                      onClick={() => {
                        changeSearch('')
                        changeCategory('All News')
                      }}
                    >
                      Retry
                    </button>
                  </EmptyState>
                )}

                {!loading && !error && visibleArticles.map((article) => (
                  <ArticleCard article={article} key={article.id} />
                ))}

                {!loading && !error && articles.length === 0 && (
                  <EmptyState
                    title="No stories found"
                    message="Try another search term or select a different category."
                  >
                    <button
                      onClick={() => {
                        changeSearch('')
                        changeCategory('All News')
                      }}
                    >
                      Clear filters
                    </button>
                  </EmptyState>
                )}
              </div>

              {!loading && !error && totalArticles > 0 && (
                <Pagination
                  page={page}
                  totalPages={totalPages}
                  onPageChange={setPage}
                />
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
