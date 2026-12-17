
import { Link, useSearchParams } from 'react-router-dom'
import { articles } from '../data/articles'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function SearchPage() {
  const [searchParams] = useSearchParams()
  const query = searchParams.get('q')?.trim() || ''

  const results = articles.filter((article) => {
    const searchableText = [
      article.title,
      article.excerpt,
      article.category,
      article.source,
    ]
      .join(' ')
      .toLowerCase()

    return searchableText.includes(query.toLowerCase())
  })

  return (
    <>
      <Header />

      <main className="content-section">
        <Link to="/">← Back to news</Link>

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
            {results.length} ARTICLES
          </span>
        </div>

        {query && results.length > 0 ? (
          <div className="article-list">
            {results.map((article) => {
              const slug = article.title
                .toLowerCase()
                .replace(/[^a-z0-9]+/g, '-')
                .replace(/^-|-$/g, '')

              return (
                <Link
                  to={`/article/${slug}`}
                  className="article-card"
                  key={article.id}
                >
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
              )
            })}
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
    </>
  )
}

export default SearchPage
