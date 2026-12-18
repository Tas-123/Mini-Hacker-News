import { Link, useSearchParams } from 'react-router-dom'
import { fetchArticles } from '../api/news'
import { useApiResource } from '../hooks/useApiResource'
import ArticleCard from '../components/ui/ArticleCard'
import EmptyState from '../components/ui/EmptyState'
import LoadingState from '../components/ui/LoadingState'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function SearchPage() {
  const [searchParams] = useSearchParams()
  const query = searchParams.get('q')?.trim() || ''

  const resource = useApiResource(
    (signal) => fetchArticles({ q: query, pageSize: 50, signal }),
    [query],
    {
      enabled: Boolean(query),
      fallbackError: 'Unable to search articles.',
    },
  )

  const results = resource.data?.items ?? []
  const loading = resource.loading
  const error = resource.error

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
          <LoadingState
            title="Searching stories..."
            message={`Looking up articles matching "${query}".`}
          />
        ) : error ? (
          <EmptyState
            icon="⚠"
            title="Search failed"
            message={error}
          >
            <Link to="/">Back to homepage</Link>
          </EmptyState>
        ) : query && results.length > 0 ? (
          <div className="article-list">
            {results.map((article) => (
              <ArticleCard article={article} key={article.id} />
            ))}
          </div>
        ) : (
          <EmptyState
            title={query ? 'No stories found' : 'Search for something'}
            message={
              query
                ? 'Try a different keyword.'
                : 'Go back to the homepage to explore security news.'
            }
          >
            <Link to="/">Back to homepage</Link>
          </EmptyState>
        )}
      </main>

      <Footer />
    </div>
  )
}

export default SearchPage
