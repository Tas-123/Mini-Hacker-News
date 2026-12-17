import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  convertRssItemToDraft,
  createRssSource,
  deleteRssSource,
  fetchAllRssSources,
  fetchRssItems,
  fetchRssSources,
  fetchSingleRssSource,
  updateRssSource,
} from '../../api/rss'
import type {
  AdminArticleItem,
  AdminCategoryItem,
  RSSFetchResult,
  RSSItem,
  RSSSourceItem,
} from '../../types/api'

type RssManagerProps = {
  categories: AdminCategoryItem[]
  onDraftCreated: (article: AdminArticleItem) => Promise<void>
}

function RssManager({ categories, onDraftCreated }: RssManagerProps) {
  const [sources, setSources] = useState<RSSSourceItem[]>([])
  const [items, setItems] = useState<RSSItem[]>([])
  const [pendingCount, setPendingCount] = useState(0)
  const [convertedCount, setConvertedCount] = useState(0)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [totalItems, setTotalItems] = useState(0)
  const [statusFilter, setStatusFilter] = useState<'pending' | 'converted' | 'all'>('pending')
  const [sourceFilter, setSourceFilter] = useState<string>('')

  const [editingId, setEditingId] = useState<number | null>(null)
  const [name, setName] = useState('')
  const [feedUrl, setFeedUrl] = useState('')
  const [siteUrl, setSiteUrl] = useState('')
  const [categoryId, setCategoryId] = useState<string>('')
  const [isActive, setIsActive] = useState(true)
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null)

  const [saving, setSaving] = useState(false)
  const [fetching, setFetching] = useState(false)
  const [convertingId, setConvertingId] = useState<number | null>(null)
  const [fetchSummary, setFetchSummary] = useState<RSSFetchResult[]>([])
  const [error, setError] = useState<string | null>(null)

  const pageSize = 8

  const loadSources = useCallback(async () => {
    const data = await fetchRssSources()
    setSources(data.items)
  }, [])

  const loadItems = useCallback(async () => {
    const data = await fetchRssItems({
      page,
      pageSize,
      sourceId: sourceFilter ? Number(sourceFilter) : undefined,
      status: statusFilter,
    })
    setItems(data.items)
    setTotalItems(data.total)
    setTotalPages(data.total_pages)
    setPendingCount(data.pending_count)
    setConvertedCount(data.converted_count)
  }, [page, sourceFilter, statusFilter])

  useEffect(() => {
    const controller = new AbortController()
    fetchRssSources(controller.signal)
      .then((data) => setSources(data.items))
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        setError(err instanceof Error ? err.message : 'Unable to load RSS sources.')
      })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    fetchRssItems({
      page,
      pageSize,
      sourceId: sourceFilter ? Number(sourceFilter) : undefined,
      status: statusFilter,
      signal: controller.signal,
    })
      .then((data) => {
        setItems(data.items)
        setTotalItems(data.total)
        setTotalPages(data.total_pages)
        setPendingCount(data.pending_count)
        setConvertedCount(data.converted_count)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        setError(err instanceof Error ? err.message : 'Unable to load RSS items.')
      })
    return () => controller.abort()
  }, [page, sourceFilter, statusFilter])

  function resetForm() {
    setEditingId(null)
    setName('')
    setFeedUrl('')
    setSiteUrl('')
    setCategoryId('')
    setIsActive(true)
    setError(null)
  }

  function startEdit(source: RSSSourceItem) {
    setEditingId(source.id)
    setName(source.name)
    setFeedUrl(source.feed_url)
    setSiteUrl(source.site_url ?? '')
    setCategoryId(source.category_id ? String(source.category_id) : '')
    setIsActive(source.is_active)
    setError(null)
  }

  async function handleSaveSource(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (name.trim().length < 2) {
      setError('Source name must be at least 2 characters.')
      return
    }
    if (!feedUrl.trim().startsWith('http')) {
      setError('Feed URL must start with http:// or https://.')
      return
    }

    setSaving(true)
    setError(null)
    try {
      const payload = {
        name: name.trim(),
        feed_url: feedUrl.trim(),
        site_url: siteUrl.trim() || null,
        category_id: categoryId ? Number(categoryId) : null,
        is_active: isActive,
      }
      if (editingId !== null) {
        await updateRssSource(editingId, payload)
      } else {
        await createRssSource(payload)
      }
      resetForm()
      await loadSources()
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to save RSS source.')
    } finally {
      setSaving(false)
    }
  }

  async function handleToggleActive(source: RSSSourceItem) {
    setError(null)
    try {
      await updateRssSource(source.id, { is_active: !source.is_active })
      await loadSources()
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to update source status.')
    }
  }

  async function handleDeleteSource(sourceId: number) {
    setError(null)
    try {
      await deleteRssSource(sourceId)
      setConfirmDeleteId(null)
      await Promise.all([loadSources(), loadItems()])
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to delete RSS source.')
      setConfirmDeleteId(null)
    }
  }

  async function handleFetchAll() {
    setFetching(true)
    setError(null)
    try {
      const res = await fetchAllRssSources()
      setFetchSummary(res.results)
      await Promise.all([loadSources(), loadItems()])
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to fetch RSS feeds.')
    } finally {
      setFetching(false)
    }
  }

  async function handleFetchOne(sourceId: number) {
    setFetching(true)
    setError(null)
    try {
      const res = await fetchSingleRssSource(sourceId)
      setFetchSummary([res])
      await Promise.all([loadSources(), loadItems()])
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to fetch RSS source.')
    } finally {
      setFetching(false)
    }
  }

  async function handleConvert(itemId: number) {
    setConvertingId(itemId)
    setError(null)
    try {
      const res = await convertRssItemToDraft(itemId)
      await loadItems()
      await onDraftCreated(res.article)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to convert RSS item.')
    } finally {
      setConvertingId(null)
    }
  }

  return (
    <div className="admin-stack">
      <form className="admin-panel admin-form" onSubmit={handleSaveSource}>
        <div className="admin-panel-header">
          <h2>{editingId !== null ? 'Edit RSS Source' : 'Add RSS Source'}</h2>
          {editingId !== null && (
            <button type="button" className="admin-btn-secondary" onClick={resetForm}>
              Cancel edit
            </button>
          )}
        </div>

        <div className="admin-form-grid">
          <label className="admin-field">
            <span>Source Name *</span>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. CISA Advisories"
              disabled={saving}
            />
          </label>

          <label className="admin-field">
            <span>Feed URL (HTTP/HTTPS) *</span>
            <input
              type="url"
              value={feedUrl}
              onChange={(e) => setFeedUrl(e.target.value)}
              placeholder="https://example.org/feed.xml"
              disabled={saving}
            />
          </label>

          <label className="admin-field">
            <span>Site URL (optional)</span>
            <input
              type="url"
              value={siteUrl}
              onChange={(e) => setSiteUrl(e.target.value)}
              placeholder="https://example.org"
              disabled={saving}
            />
          </label>

          <label className="admin-field">
            <span>Default Category</span>
            <select
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
              disabled={saving}
            >
              <option value="">None (use first available on convert)</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label className="admin-checkbox">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            disabled={saving}
          />
          <span>Active (include when fetching all feeds)</span>
        </label>

        {error && <div className="admin-error" role="alert">{error}</div>}

        <div>
          <button type="submit" className="admin-submit" disabled={saving}>
            {saving ? 'Saving...' : editingId !== null ? 'Update Source' : 'Add Source'}
          </button>
        </div>
      </form>

      <div className="admin-panel">
        <div className="admin-panel-header">
          <h2>RSS Sources ({sources.length})</h2>
          <button
            type="button"
            className="admin-submit"
            onClick={handleFetchAll}
            disabled={fetching || sources.length === 0}
          >
            {fetching ? 'Fetching...' : 'Fetch All Active Feeds'}
          </button>
        </div>

        {fetchSummary.length > 0 && (
          <div className="admin-fetch-summary">
            {fetchSummary.map((r) => (
              <div key={r.source_id} className={`admin-fetch-row ${r.status}`}>
                <strong>{r.source_name}:</strong> {r.message}
              </div>
            ))}
          </div>
        )}

        {sources.length === 0 ? (
          <div className="empty-state">
            <span>⌕</span>
            <h3>No RSS sources configured</h3>
            <p>Add a public cybersecurity RSS/Atom feed above to begin ingestion.</p>
          </div>
        ) : (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Items</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((src) => (
                  <tr key={src.id}>
                    <td>
                      <strong>{src.name}</strong>
                      <div className="admin-muted">{src.feed_url}</div>
                    </td>
                    <td>{src.category_name ?? '—'}</td>
                    <td>
                      <button
                        type="button"
                        className={`admin-badge ${src.is_active ? 'published' : 'draft'}`}
                        onClick={() => handleToggleActive(src)}
                      >
                        {src.is_active ? 'Active' : 'Disabled'}
                      </button>
                    </td>
                    <td>{src.item_count}</td>
                    <td>
                      <div className="admin-actions">
                        <button
                          type="button"
                          className="admin-btn-secondary"
                          onClick={() => handleFetchOne(src.id)}
                          disabled={fetching}
                        >
                          Fetch
                        </button>
                        <button
                          type="button"
                          className="admin-btn-secondary"
                          onClick={() => startEdit(src)}
                        >
                          Edit
                        </button>
                        {confirmDeleteId === src.id ? (
                          <>
                            <button
                              type="button"
                              className="admin-btn-danger"
                              onClick={() => handleDeleteSource(src.id)}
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
                            onClick={() => setConfirmDeleteId(src.id)}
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
      </div>

      <div className="admin-panel">
        <div className="admin-toolbar">
          <h2>
            Review Queue ({pendingCount} pending · {convertedCount} converted)
          </h2>

          <div className="admin-filters">
            <select
              aria-label="Filter RSS items by status"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as 'pending' | 'converted' | 'all')
                setPage(1)
              }}
            >
              <option value="pending">Pending Review</option>
              <option value="converted">Converted to Draft</option>
              <option value="all">All Items</option>
            </select>

            <select
              aria-label="Filter RSS items by source"
              value={sourceFilter}
              onChange={(e) => {
                setSourceFilter(e.target.value)
                setPage(1)
              }}
            >
              <option value="">All sources</option>
              {sources.map((src) => (
                <option key={src.id} value={src.id}>
                  {src.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {items.length === 0 ? (
          <div className="empty-state">
            <span>⌕</span>
            <h3>No RSS items in this view</h3>
            <p>Fetch an active RSS source to populate items for review.</p>
          </div>
        ) : (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Headline & Excerpt</th>
                  <th>Source</th>
                  <th>Review Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <strong>{item.title}</strong>
                      {item.summary && <div className="admin-muted">{item.summary}</div>}
                      <div className="admin-muted">
                        <a href={item.link} target="_blank" rel="noopener noreferrer">
                          View original source ↗
                        </a>
                      </div>
                    </td>
                    <td>{item.source_name}</td>
                    <td>
                      <span
                        className={`admin-badge ${item.article_id ? 'published' : 'draft'}`}
                      >
                        {item.article_id ? 'Draft Created' : 'Pending Review'}
                      </span>
                    </td>
                    <td>
                      {item.article_id ? (
                        <span className="admin-muted">Article #{item.article_id}</span>
                      ) : (
                        <button
                          type="button"
                          className="admin-btn-secondary"
                          disabled={convertingId === item.id}
                          onClick={() => handleConvert(item.id)}
                        >
                          {convertingId === item.id ? 'Creating...' : 'Create Draft'}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {totalItems > 0 && (
          <div className="pagination">
            <span>
              Page {page} of {totalPages} ({totalItems} items)
            </span>
            <div>
              <button disabled={page === 1} onClick={() => setPage((p) => p - 1)}>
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
    </div>
  )
}

export default RssManager
