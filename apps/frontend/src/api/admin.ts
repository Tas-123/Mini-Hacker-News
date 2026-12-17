import { ApiError } from './news'
import type {
  AdminArticleItem,
  AdminArticleListResponse,
  AdminArticlePayload,
  AdminCategoryItem,
  AdminCategoryListResponse,
  AdminCategoryPayload,
  ArticleStatus,
} from '../types/api'

async function adminRequest<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    credentials: 'include',
    headers: {
      Accept: 'application/json',
      ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
      ...init?.headers,
    },
  })

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const payload = (await response.json()) as { detail?: string }
      if (payload.detail) {
        message = payload.detail
      }
    } catch {
      // Keep fallback message when body is not JSON
    }
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

export function fetchAdminArticles(params: {
  page?: number
  pageSize?: number
  status?: 'all' | ArticleStatus
  category?: string
  q?: string
  signal?: AbortSignal
}): Promise<AdminArticleListResponse> {
  const searchParams = new URLSearchParams()
  if (params.page !== undefined) {
    searchParams.set('page', String(params.page))
  }
  if (params.pageSize !== undefined) {
    searchParams.set('page_size', String(params.pageSize))
  }
  if (params.status) {
    searchParams.set('status', params.status)
  }
  if (params.category) {
    searchParams.set('category', params.category)
  }
  if (params.q && params.q.trim()) {
    searchParams.set('q', params.q.trim())
  }

  const qs = searchParams.toString()
  return adminRequest<AdminArticleListResponse>(
    qs ? `/api/v1/admin/articles?${qs}` : '/api/v1/admin/articles',
    { method: 'GET', signal: params.signal },
  )
}

export function createAdminArticle(
  payload: AdminArticlePayload,
): Promise<AdminArticleItem> {
  return adminRequest<AdminArticleItem>('/api/v1/admin/articles', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateAdminArticle(
  articleId: number,
  payload: Partial<AdminArticlePayload>,
): Promise<AdminArticleItem> {
  return adminRequest<AdminArticleItem>(`/api/v1/admin/articles/${articleId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export function deleteAdminArticle(articleId: number): Promise<void> {
  return adminRequest<void>(`/api/v1/admin/articles/${articleId}`, {
    method: 'DELETE',
  })
}

export function fetchAdminCategories(
  signal?: AbortSignal,
): Promise<AdminCategoryListResponse> {
  return adminRequest<AdminCategoryListResponse>('/api/v1/admin/categories', {
    method: 'GET',
    signal,
  })
}

export function createAdminCategory(
  payload: AdminCategoryPayload,
): Promise<AdminCategoryItem> {
  return adminRequest<AdminCategoryItem>('/api/v1/admin/categories', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateAdminCategory(
  categoryId: number,
  payload: Partial<AdminCategoryPayload>,
): Promise<AdminCategoryItem> {
  return adminRequest<AdminCategoryItem>(`/api/v1/admin/categories/${categoryId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export function deleteAdminCategory(categoryId: number): Promise<void> {
  return adminRequest<void>(`/api/v1/admin/categories/${categoryId}`, {
    method: 'DELETE',
  })
}

