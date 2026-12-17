import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  createAdminArticle,
  deleteAdminArticle,
  fetchAdminArticles,
  fetchAdminCategories,
  updateAdminArticle,
} from '../api/admin'
import { logoutAdmin } from '../api/auth'
import ArticleForm from '../components/admin/ArticleForm'
import CategoryManager from '../components/admin/CategoryManager'
import RssManager from '../components/admin/RssManager'
import Footer from '../components/layout/Footer'
import Header from '../components/layout/Header'
import type {
  AdminArticleItem,
  AdminArticlePayload,
  AdminCategoryItem,
  ArticleStatus,
  UserPublic,
} from '../types/api'
import '../App.css'

type AdminPageProps = {
  user: UserPublic
}

function AdminPage({ user }: AdminPageProps) {
  const navigate = useNavigate()
  const [tab, setTab] = useState<'articles' | 'categories' | 'rss'>('articles')
  const [articles, setArticles] = useState<AdminArticleItem[]>([])
  const [categories, setCategories] = useState<AdminCategoryItem[]>([])
  const [categoriesLoaded, setCategoriesLoaded] = useState(false)
  const [categoriesError, setCategoriesError] = useState<string | null>(null)
  const [totalArticles, setTotalArticles] = useState(0)
  const [publishedCount, setPublishedCount] = useState(0)
  const [draftCount, setDraftCount] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [statusFilter, setStatusFilter] = useState<'all' | ArticleStatus>('all')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [search, setSearch] = useState('')
  const [loadedKey, setLoadedKey] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [editingArticle, setEditingArticle] = useState<AdminArticleItem | null>(null)
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null)
  const [signingOut, setSigningOut] = useState(false)

  const pageSize = 8
  const requestKey = `${page}:${statusFilter}:${categoryFilter}:${search.trim()}`
  const loading = loadedKey !== requestKey

  const loadCategories = useCallback(async () => {
    try {
      const data = await fetchAdminCategories()
      setCategories(data.items)
      setCategoriesError(null)
    } catch (err: unknown) {
      setCategoriesError(
        err instanceof Error ? err.message : 'Unable to load categories.',
      )
    } finally {
      setCategoriesLoaded(true)
    }
  }, [])

  const loadArticles = useCallback(async () => {
    try {
      const data = await fetchAdminArticles({
        page,
        pageSize,
        status: statusFilter,
        category: categoryFilter || undefined,
        q: search.trim() || undefined,
      })
      setArticles(data.items)
      setTotalArticles(data.total)
      setTotalPages(data.total_pages)
      setPublishedCount(data.published_count)
      setDraftCount(data.draft_count)
      setError(null)
      setLoadedKey(requestKey)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to load articles.')
      setLoadedKey(requestKey)
    }
  }, [page, statusFilter, categoryFilter, search, requestKey])

  useEffect(() => {
    const controller = new AbortController()
    fetchAdminCategories(controller.signal)
      .then((data) => {
        setCategories(data.items)
        setCategoriesError(null)
        setCategoriesLoaded(true)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        setCategoriesError(
          err instanceof Error ? err.message : 'Unable to load categories.',
        )
        setCategoriesLoaded(true)
      })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    fetchAdminArticles({
      page,
      pageSize,
      status: statusFilter,
      category: categoryFilter || undefined,
      q: search.trim() || undefined,
      signal: controller.signal,
    })
      .then((data) => {
        setArticles(data.items)
        setTotalArticles(data.total)
        setTotalPages(data.total_pages)
        setPublishedCount(data.published_count)
        setDraftCount(data.draft_count)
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
  }, [page, statusFilter, categoryFilter, search, requestKey])

  async function handleLogout() {
    setSigningOut(true)
    try {
      await logoutAdmin()
    } finally {
      navigate('/admin/login', { replace: true })
    }
  }

  async function handleSaveArticle(
    payload: AdminArticlePayload,
    existingId?: number,
  ) {
    if (existingId !== undefined) {
      await updateAdminArticle(existingId, payload)
    } else {
      await createAdminArticle(payload)
    }
    setShowForm(false)
    setEditingArticle(null)
    await Promise.all([loadArticles(), loadCategories()])
  }

  async function handleToggleStatus(article: AdminArticleItem) {
    setError(null)
    try {
      const nextStatus: ArticleStatus =
        article.status === 'published' ? 'draft' : 'published'
      await updateAdminArticle(article.id, { status: nextStatus })
      await loadArticles()
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to update status.')
    }
  }

  async function handleToggleFeatured(article: AdminArticleItem) {
    setError(null)
    try {
      await updateAdminArticle(article.id, { is_featured: !article.is_featured })
      await loadArticles()
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to update featured flag.')
    }
  }

  async function handleDeleteArticle(articleId: number) {
    setError(null)
    try {
      await deleteAdminArticle(articleId)
      setConfirmDeleteId(null)
      await Promise.all([loadArticles(), loadCategories()])
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to delete article.')
      setConfirmDeleteId(null)
    }
  }

  return (
    <div className="site-shell">
      <Header />
      <main className="content-section">
        <div className="admin-topbar">
          <div>
            <div className="section-kicker">EDITORIAL WORKSPACE</div>
            <h1 className="admin-title">
              Mini Hacker News <span>Admin</span>
            </h1>
            <p className="admin-subtitle">
              Signed in as <strong>{user.username}</strong> ({user.email})
            </p>
          </div>

          <div className="admin-topbar-actions">
            <Link className="admin-btn-secondary" to="/">
              View Public Site ↗
            </Link>
            <button
              type="button"
              className="admin-btn-danger"
              onClick={handleLogout}
              disabled={signingOut}
            >
              {signingOut ? 'Signing out...' : 'Sign out'}
            </button>
          </div>
        </div>

        <section className="admin-stats" aria-label="Editorial summary">
          <div className="admin-stat-card">
            <span>PUBLISHED</span>
            <strong>{publishedCount}</strong>
          </div>
          <div className="admin-stat-card">
            <span>DRAFTS</span>
            <strong>{draftCount}</strong>
          </div>
          <div className="admin-stat-card">
            <span>TOTAL ARTICLES</span>
            <strong>{publishedCount + draftCount}</strong>
          </div>
          <div className="admin-stat-card">
            <span>CATEGORIES</span>
            <strong>{categories.length}</strong>
          </div>
        </section>

        <div className="admin-tabs">
          <button
            type="button"
            className={`category-button ${tab === 'articles' ? 'selected' : ''}`}
            onClick={() => setTab('articles')}
          >
            Articles
          </button>
          <button
            type="button"
            className={`category-button ${tab === 'categories' ? 'selected' : ''}`}
            onClick={() => setTab('categories')}
          >
            Categories
          </button>
          <button
            type="button"
            className={`category-button ${tab === 'rss' ? 'selected' : ''}`}
            onClick={() => setTab('rss')}
          >
            RSS Feeds
          </button>
        </div>

        {error && <div className="admin-error" role="alert">{error}</div>}

        {tab === 'articles' ? (
          <div className="admin-stack">
            {showForm ? (
              <ArticleForm
                categories={categories}
                categoriesLoading={!categoriesLoaded}
                categoriesError={categoriesError}
                onRetryCategories={loadCategories}
                initialArticle={editingArticle}
                onSave={handleSaveArticle}
                onCancel={() => {
                  setShowForm(false)
                  setEditingArticle(null)
                }}
              />
            ) : (
              <div className="admin-panel">
                <div className="admin-toolbar">
                  <div className="admin-filters">
                    <select
                      aria-label="Filter by status"
                      value={statusFilter}
                      onChange={(e) => {
                        setStatusFilter(e.target.value as 'all' | ArticleStatus)
                        setPage(1)
                      }}
                    >
                      <option value="all">All statuses</option>
                      <option value="published">Published</option>
                      <option value="draft">Drafts</option>
                    </select>

                    <select
                      aria-label="Filter by category"
                      value={categoryFilter}
                      onChange={(e) => {
                        setCategoryFilter(e.target.value)
                        setPage(1)
                      }}
                    >
                      <option value="">All categories</option>
                      {categories.map((cat) => (
                        <option key={cat.id} value={cat.slug}>
                          {cat.name}
                        </option>
                      ))}
                    </select>

                    <input
                      type="search"
                      aria-label="Search admin articles"
                      placeholder="Search title or excerpt..."
                      value={search}
                      onChange={(e) => {
                        setSearch(e.target.value)
                        setPage(1)
                      }}
                    />
                  </div>

                  <button
                    type="button"
                    className="admin-submit"
                    onClick={() => {
                      setEditingArticle(null)
                      setShowForm(true)
                    }}
                  >
                    + New Article
                  </button>
                </div>

                {loading ? (
                  <div className="empty-state">
                    <span>⌕</span>
                    <h3>Loading articles...</h3>
                    <p>Fetching editorial inventory.</p>
                  </div>
                ) : articles.length === 0 ? (
                  <div className="empty-state">
                    <span>⌕</span>
                    <h3>No articles match your filters</h3>
                    <p>Adjust filters or create a new article.</p>
                  </div>
                ) : (
                  <div className="admin-table-wrap">
                    <table className="admin-table">
                      <thead>
                        <tr>
                          <th>Title</th>
                          <th>Category</th>
                          <th>Status</th>
                          <th>Featured</th>
                          <th>Actions</th>
                        </tr>
                      </thead>
                      <tbody>
                        {articles.map((article) => (
                          <tr key={article.id}>
                            <td>
                              <strong>{article.title}</strong>
                              <div className="admin-muted">/{article.slug}</div>
                            </td>
                            <td>{article.category.name}</td>
                            <td>
                              <span className={`admin-badge ${article.status}`}>
                                {article.status}
                              </span>
                            </td>
                            <td>
                              <button
                                type="button"
                                className={`admin-badge ${article.is_featured ? 'featured' : ''}`}
                                onClick={() => handleToggleFeatured(article)}
                              >
                                {article.is_featured ? '★ Featured' : 'Set Featured'}
                              </button>
                            </td>
                            <td>
                              <div className="admin-actions">
                                <button
                                  type="button"
                                  className="admin-btn-secondary"
                                  onClick={() => handleToggleStatus(article)}
                                >
                                  {article.status === 'published' ? 'Unpublish' : 'Publish'}
                                </button>
                                <button
                                  type="button"
                                  className="admin-btn-secondary"
                                  onClick={() => {
                                    setEditingArticle(article)
                                    setShowForm(true)
                                  }}
                                >
                                  Edit
                                </button>
                                {confirmDeleteId === article.id ? (
                                  <>
                                    <button
                                      type="button"
                                      className="admin-btn-danger"
                                      onClick={() => handleDeleteArticle(article.id)}
                                    >
                                      Confirm
                                    </button>
                                    <button
                                      type="button"
                                      className="admin-btn-secondary"
                                      onClick={() => setConfirmDeleteId(null)}
                                    >
                                      Cancel
                                    </button>
                                  </>
                                ) : (
                                  <button
                                    type="button"
                                    className="admin-btn-danger"
                                    onClick={() => setConfirmDeleteId(article.id)}
                                  >
                                    Delete
                                  </button>
                                )}
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {!loading && totalArticles > 0 && (
                  <div className="pagination">
                    <span>
                      Page {page} of {totalPages} ({totalArticles} matching)
                    </span>
                    <div>
                      <button
                        disabled={page === 1}
                        onClick={() => setPage((p) => p - 1)}
                      >
                        ← Previous
                      </button>
                      <button
                        disabled={page === totalPages}
                        onClick={() => setPage((p) => p + 1)}
                      >
                        Next →
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        ) : tab === 'categories' ? (
          <CategoryManager
            categories={categories}
            onRefresh={async () => {
              await Promise.all([loadCategories(), loadArticles()])
            }}
          />
        ) : (
          <RssManager
            categories={categories}
            onDraftCreated={async (draftArticle) => {
              await loadArticles()
              setEditingArticle(draftArticle)
              setShowForm(true)
              setTab('articles')
            }}
          />
        )}
      </main>
      <Footer />
    </div>
  )
}

export default AdminPage
