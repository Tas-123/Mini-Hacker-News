import { useState, type FormEvent } from 'react'
import {
  createAdminCategory,
  deleteAdminCategory,
  updateAdminCategory,
} from '../../api/admin'
import type { AdminCategoryItem } from '../../types/api'

type CategoryManagerProps = {
  categories: AdminCategoryItem[]
  onRefresh: () => Promise<void>
}

function CategoryManager({ categories, onRefresh }: CategoryManagerProps) {
  const [editingId, setEditingId] = useState<number | null>(null)
  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [description, setDescription] = useState('')
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function startEdit(cat: AdminCategoryItem) {
    setEditingId(cat.id)
    setName(cat.name)
    setSlug(cat.slug)
    setDescription(cat.description ?? '')
    setError(null)
  }

  function resetForm() {
    setEditingId(null)
    setName('')
    setSlug('')
    setDescription('')
    setError(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (name.trim().length < 2) {
      setError('Category name must be at least 2 characters.')
      return
    }

    setSaving(true)
    setError(null)
    try {
      const payload = {
        name: name.trim(),
        slug: slug.trim() || null,
        description: description.trim() || null,
      }
      if (editingId !== null) {
        await updateAdminCategory(editingId, payload)
      } else {
        await createAdminCategory(payload)
      }
      resetForm()
      await onRefresh()
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to save category.')
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(categoryId: number) {
    setError(null)
    try {
      await deleteAdminCategory(categoryId)
      setConfirmDeleteId(null)
      await onRefresh()
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to delete category.')
      setConfirmDeleteId(null)
    }
  }

  return (
    <div className="admin-stack">
      <form className="admin-panel admin-form" onSubmit={handleSubmit}>
        <div className="admin-panel-header">
          <h2>{editingId !== null ? 'Edit Category' : 'Add Category'}</h2>
          {editingId !== null && (
            <button type="button" className="admin-btn-secondary" onClick={resetForm}>
              Cancel edit
            </button>
          )}
        </div>

        <div className="admin-form-grid">
          <label className="admin-field">
            <span>Name *</span>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Cloud Security"
              disabled={saving}
            />
          </label>
          <label className="admin-field">
            <span>Slug (optional)</span>
            <input
              type="text"
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="cloud-security"
              disabled={saving}
            />
          </label>
        </div>

        <label className="admin-field">
          <span>Description</span>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Optional category summary"
            disabled={saving}
          />
        </label>

        {error && <div className="admin-error" role="alert">{error}</div>}

        <div>
          <button type="submit" className="admin-submit" disabled={saving}>
            {saving ? 'Saving...' : editingId !== null ? 'Update Category' : 'Create Category'}
          </button>
        </div>
      </form>

      <div className="admin-panel">
        <h2>Categories ({categories.length})</h2>
        {categories.length === 0 ? (
          <div className="empty-state">
            <span>⌕</span>
            <h3>No categories yet</h3>
            <p>Create your first category above.</p>
          </div>
        ) : (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Slug</th>
                  <th>Articles</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((cat) => (
                  <tr key={cat.id}>
                    <td><strong>{cat.name}</strong></td>
                    <td><code>{cat.slug}</code></td>
                    <td>{cat.article_count}</td>
                    <td>
                      <div className="admin-actions">
                        <button
                          type="button"
                          className="admin-btn-secondary"
                          onClick={() => startEdit(cat)}
                        >
                          Edit
                        </button>
                        {confirmDeleteId === cat.id ? (
                          <>
                            <button
                              type="button"
                              className="admin-btn-danger"
                              onClick={() => handleDelete(cat.id)}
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
                            onClick={() => setConfirmDeleteId(cat.id)}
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
    </div>
  )
}

export default CategoryManager

