import { Link, useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { fetchArticleBySlug, formatRelativeTime } from '../api/news'
import { useApiResource } from '../hooks/useApiResource'
import { useSeoMeta } from '../hooks/useSeoMeta'
import EmptyState from '../components/ui/EmptyState'
import LoadingState from '../components/ui/LoadingState'
import MarkdownContent from '../components/ui/MarkdownContent'
import type { ArticleDetail } from '../types/api'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function ArticlePage() {
  const { slug } = useParams()

  const resource = useApiResource<ArticleDetail>(
    (signal) => fetchArticleBySlug(slug ?? '', signal),
    [slug],
    {
      enabled: Boolean(slug),
      fallbackError: 'Unable to load article.',
      onError: (err) =>
        err instanceof ApiError && err.status === 404 ? true : undefined,
    },
  )

  const article = resource.data
  const loading = resource.loading
  const error = resource.error

  useSeoMeta({
    title: article?.title ?? null,
    description: article?.excerpt ?? null,
    url:
      article && slug
        ? `${window.location.origin}/article/${slug}`
        : null,
    type: 'article',
  })

  if (loading) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <Link className="back-link" to="/">← Back to news</Link>
          <LoadingState
            title="Loading article..."
            message="Fetching the latest story details."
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
            title="Unable to load article"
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

  if (!article) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <EmptyState
            title="Article not found"
            message="The article you're looking for doesn't exist or may have been moved."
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
            {article.content ? (
              <MarkdownContent content={article.content} />
            ) : (
              <p>{article.excerpt}</p>
            )}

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
