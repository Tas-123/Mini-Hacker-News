import { useState, type FormEvent } from 'react'
import type {
  AdminArticleItem,
  AdminArticlePayload,
  AdminCategoryItem,
  ArticleStatus,
  ArticleTheme,
} from '../../types/api'

type ArticleFormProps = {
  categories: AdminCategoryItem[]
  categoriesLoading: boolean
  categoriesError: string | null
  onRetryCategories: () => Promise<void>
  initialArticle: AdminArticleItem | null
  onSave: (payload: AdminArticlePayload, existingId?: number) => Promise<void>
  onCancel: () => void
}

const THEMES: ArticleTheme[] = ['purple', 'blue', 'orange', 'green', 'pink', 'cyan']

function ArticleForm({
  categories,
  categoriesLoading,
  categoriesError,
  onRetryCategories,
  initialArticle,
  onSave,
  onCancel,
}: ArticleFormProps) {
  const [title, setTitle] = useState(initialArticle?.title ?? '')
  const [slug, setSlug] = useState(initialArticle?.slug ?? '')
  const [excerpt, setExcerpt] = useState(initialArticle?.excerpt ?? '')
  const [content, setContent] = useState(initialArticle?.content ?? '')
  const [categoryId, setCategoryId] = useState<number>(
    initialArticle?.category.id ?? 0,
  )
  const [source, setSource] = useState(initialArticle?.source ?? 'Editorial Desk')
  const [author, setAuthor] = useState(initialArticle?.author ?? 'Editorial Team')
  const [readTime, setReadTime] = useState(initialArticle?.read_time ?? '5 min read')
  const [icon, setIcon] = useState(initialArticle?.icon ?? '◈')
  const [theme, setTheme] = useState<ArticleTheme>(
    (initialArticle?.theme as ArticleTheme) ?? 'blue',
  )
  const [status, setStatus] = useState<ArticleStatus>(initialArticle?.status ?? 'draft')
  const [isFeatured, setIsFeatured] = useState(initialArticle?.is_featured ?? false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const effectiveCategoryId =
    categoryId > 0 ? categoryId : (categories[0]?.id ?? 0)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (title.trim().length < 3) {
      setError('Title must be at least 3 characters.')
      return
    }
    if (excerpt.trim().length < 10) {
      setError('Excerpt must be at least 10 characters.')
      return
    }
    if (!effectiveCategoryId) {
      setError('Please select a category.')
      return
    }

    setSaving(true)
    setError(null)
    try {
      await onSave(
        {
          title: title.trim(),
          slug: slug.trim() || null,
          excerpt: excerpt.trim(),
          content: content.trim() || null,
          category_id: effectiveCategoryId,
          source: source.trim() || 'Editorial Desk',
          author: author.trim() || 'Editorial Team',
          read_time: readTime.trim() || '5 min read',
          icon: icon.trim() || '◈',
          theme,
          status,
          is_featured: isFeatured,
        },
        initialArticle?.id,
      )
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to save article.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="admin-panel admin-form" onSubmit={handleSubmit}>
      <div className="admin-panel-header">
        <h2>{initialArticle ? 'Edit Article' : 'Create Article'}</h2>
        <button type="button" className="admin-btn-secondary" onClick={onCancel}>
          Cancel
        </button>
      </div>

      <div className="admin-form-grid">
        <label className="admin-field">
          <span>Title *</span>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Enter article headline"
            disabled={saving}
          />
        </label>

        <label className="admin-field">
          <span>Slug (optional, auto-generated)</span>
          <input
            type="text"
            value={slug}
            onChange={(e) => setSlug(e.target.value)}
            placeholder="e.g. critical-enterprise-flaw"
            disabled={saving}
          />
        </label>

        <label className="admin-field">
          <span>Category *</span>
          <select
            value={effectiveCategoryId || ''}
            onChange={(e) => setCategoryId(Number(e.target.value))}
            disabled={saving || categoriesLoading || categories.length === 0}
          >
            {categoriesLoading ? (
              <option value="">Loading categories...</option>
            ) : categories.length === 0 ? (
              <option value="">No categories available</option>
            ) : (
              categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))
            )}
          </select>
          {categoriesError && (
            <div className="admin-field-error">
              <span>{categoriesError}</span>
              <button
                type="button"
                className="admin-btn-secondary"
                onClick={onRetryCategories}
              >
                Retry
              </button>
            </div>
          )}
        </label>

        <label className="admin-field">
          <span>Status</span>
          <select
            value={status}
            onChange={(e) => setStatus(e.target.value as ArticleStatus)}
            disabled={saving}
          >
            <option value="draft">Draft</option>
            <option value="published">Published</option>
          </select>
        </label>

        <label className="admin-field">
          <span>Source</span>
          <input
            type="text"
            value={source}
            onChange={(e) => setSource(e.target.value)}
            disabled={saving}
          />
        </label>

        <label className="admin-field">
          <span>Author</span>
          <input
            type="text"
            value={author}
            onChange={(e) => setAuthor(e.target.value)}
            disabled={saving}
          />
        </label>

        <label className="admin-field">
          <span>Read time</span>
          <input
            type="text"
            value={readTime}
            onChange={(e) => setReadTime(e.target.value)}
            disabled={saving}
          />
        </label>

        <div className="admin-field-row">
          <label className="admin-field">
            <span>Icon</span>
            <input
              type="text"
              value={icon}
              onChange={(e) => setIcon(e.target.value)}
              maxLength={8}
              disabled={saving}
            />
          </label>
          <label className="admin-field">
            <span>Theme</span>
            <select
              value={theme}
              onChange={(e) => setTheme(e.target.value as ArticleTheme)}
              disabled={saving}
            >
              {THEMES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <label className="admin-field">
        <span>Excerpt *</span>
        <textarea
          rows={3}
          value={excerpt}
          onChange={(e) => setExcerpt(e.target.value)}
          placeholder="Concise summary shown in article lists"
          disabled={saving}
        />
      </label>

      <label className="admin-field">
        <span>Full Content</span>
        <textarea
          rows={6}
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Full article body (optional) — Markdown supported: **bold**, *italic*, # headings, - lists, [links](https://…), `code`, > quotes, ---"
          disabled={saving}
        />
        <small className="admin-muted">
          Markdown formatting is supported and rendered on the public article page.
        </small>
      </label>

      <label className="admin-checkbox">
        <input
          type="checkbox"
          checked={isFeatured}
          onChange={(e) => setIsFeatured(e.target.checked)}
          disabled={saving}
        />
        <span>Set as featured article (automatically unfeatures any previous featured article)</span>
      </label>

      {error && <div className="admin-error" role="alert">{error}</div>}

      <div className="admin-form-actions">
        <button type="submit" className="admin-submit" disabled={saving}>
          {saving ? 'Saving...' : initialArticle ? 'Update Article' : 'Save Article'}
        </button>
        <button type="button" className="admin-btn-secondary" onClick={onCancel} disabled={saving}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export default ArticleForm

