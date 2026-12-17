
import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { articles, categories, trending } from '../data/articles'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'
function HomePage() {
  const navigate = useNavigate()
  const [activeCategory, setActiveCategory] = useState('All News')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const pageSize = 4

  const filteredArticles = useMemo(() => {
    const query = search.trim().toLowerCase()

    return articles.filter((article) => {
      const matchesCategory =
        activeCategory === 'All News' ||
        article.category === activeCategory

      const matchesSearch =
        !query ||
        `${article.title} ${article.excerpt} ${article.category} ${article.source}`
          .toLowerCase()
          .includes(query)

      return matchesCategory && matchesSearch
    })
  }, [activeCategory, search])

  const totalPages = Math.max(
    1,
    Math.ceil(filteredArticles.length / pageSize),
  )

  const visibleArticles = filteredArticles.slice(
    (page - 1) * pageSize,
    page * pageSize,
  )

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
              {filteredArticles.length} ARTICLES
            </span>
          </div>

          <div className="news-layout">
            <div className="news-main">
              <div className="filter-toolbar" id="categories">
                <div className="category-list">
                  {categories.map((category) => (
                    <button
                      key={category}
                      className={`category-button ${activeCategory === category ? 'selected' : ''
                        }`}
                      onClick={() => {
                        if (category === 'All News') {
                          changeCategory(category)
                        } else {
                          const slug = category.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
                          navigate(`/category/${slug}`)
                        }
                      }}
                    >
                      {category}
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

              {page === 1 && activeCategory === 'All News' && !search && (
                <Link
                  to={`/article/${articles[0].title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')}`}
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
                      <span>{articles[0].time}</span>
                    </div>
                    <h3>{articles[0].title}</h3>
                    <p>{articles[0].excerpt}</p>
                    <div className="article-footer">
                      <span>{articles[0].source}</span>
                      <span>{articles[0].readTime}</span>
                    </div>
                  </div>
                </Link>
              )}

              <div className="list-heading">
                <h3>Recent stories</h3>
                <span>NEWEST FIRST</span>
              </div>

              <div className="article-list">
                {visibleArticles.map((article) => (
                  <Link to={`/article/${article.title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "")}`} className="article-card" key={article.id}>
                    <div className={`article-art ${article.theme}`}>
                      <span>{article.icon}</span>
                    </div>

                    <div className="article-content">
                      <div className="article-meta">
                        <span className="article-category">
                          {article.category}
                        </span>
                        <span>{article.time}</span>
                      </div>
                      <h3>{article.title}</h3>
                      <p>{article.excerpt}</p>
                      <div className="article-footer">
                        <span>{article.source}</span>
                        <span>{article.readTime}</span>
                      </div>
                    </div>
                    <span className="article-arrow">↗</span>
                  </Link>
                ))}

                {visibleArticles.length === 0 && (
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

              {filteredArticles.length > 0 && (
                <div className="pagination">
                  <span>
                    Page {page} of {totalPages}
                  </span>
                  <div>
                    <button
                      disabled={page === 1}
                      onClick={() => setPage((current) => current - 1)}
                    >
                      â† Previous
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

