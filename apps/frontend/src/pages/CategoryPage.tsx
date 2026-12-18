import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { fetchCategoryBySlug } from '../api/news'
import { useApiResource } from '../hooks/useApiResource'
import ArticleCard from '../components/ui/ArticleCard'
import EmptyState from '../components/ui/EmptyState'
import LoadingState from '../components/ui/LoadingState'
import type { CategoryDetailResponse } from '../types/api'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function CategoryPage() {
  const { slug } = useParams()
  const isInvalidSlug = !slug || slug === 'all-news'

  const resource = useApiResource<CategoryDetailResponse>(
    (signal) => fetchCategoryBySlug(slug ?? '', signal),
    [slug],
    {
      enabled: !isInvalidSlug,
      fallbackError: 'Unable to load category.',
      onError: (err) =>
        err instanceof ApiError && err.status === 404 ? true : undefined,
    },
  )

  const category = resource.data
  const loading = resource.loading
  const error = resource.error

  if (loading) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <Link className="back-link" to="/">← Back to news</Link>
          <LoadingState
            title="Loading category..."
            message="Fetching stories for this category."
            titleAs="h1"
          />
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
          <EmptyState
            icon="⚠"
            title="Unable to load category"
            message={error}
            titleAs="h1"
          >
            <Link to="/">Back to homepage</Link>
          </EmptyState>
        </main>
        <Footer />
      </div>
    )
  }

  if (isInvalidSlug || !category) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <EmptyState
            title="Category not found"
            message="The category you're looking for doesn't exist."
            titleAs="h1"
          >
            <Link to="/">Back to homepage</Link>
          </EmptyState>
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
              <ArticleCard article={article} key={article.id} />
            ))}
          </div>
        ) : (
          <EmptyState
            title="No stories in this category yet"
            message="Check back later or explore other cybersecurity topics."
          >
            <Link to="/">Back to homepage</Link>
          </EmptyState>
        )}
      </main>
      <Footer />
    </div>
  )
}

export default CategoryPage
