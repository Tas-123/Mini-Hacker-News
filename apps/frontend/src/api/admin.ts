import { apiRequest } from './client'
import type {
  AdminArticleItem,
  AdminArticleListResponse,
  AdminArticlePayload,
  AdminCategoryItem,
  AdminCategoryListResponse,
  AdminCategoryPayload,
  ArticleStatus,
} from '../types/api'

const ADMIN_CREDENTIALS = { credentials: 'include' as const }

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
  return apiRequest<AdminArticleListResponse>(
    qs ? `/api/v1/admin/articles?${qs}` : '/api/v1/admin/articles',
    { ...ADMIN_CREDENTIALS, signal: params.signal },
  )
}

export function createAdminArticle(
  payload: AdminArticlePayload,
): Promise<AdminArticleItem> {
  return apiRequest<AdminArticleItem>('/api/v1/admin/articles', {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
    body: payload,
  })
}

export function updateAdminArticle(
  articleId: number,
  payload: Partial<AdminArticlePayload>,
): Promise<AdminArticleItem> {
  return apiRequest<AdminArticleItem>(`/api/v1/admin/articles/${articleId}`, {
    ...ADMIN_CREDENTIALS,
    method: 'PATCH',
    body: payload,
  })
}

export function deleteAdminArticle(articleId: number): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/articles/${articleId}`, {
    ...ADMIN_CREDENTIALS,
    method: 'DELETE',
  })
}

export function fetchAdminCategories(
  signal?: AbortSignal,
): Promise<AdminCategoryListResponse> {
  return apiRequest<AdminCategoryListResponse>('/api/v1/admin/categories', {
    ...ADMIN_CREDENTIALS,
    signal,
  })
}

export function createAdminCategory(
  payload: AdminCategoryPayload,
): Promise<AdminCategoryItem> {
  return apiRequest<AdminCategoryItem>('/api/v1/admin/categories', {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
    body: payload,
  })
}

export function updateAdminCategory(
  categoryId: number,
  payload: Partial<AdminCategoryPayload>,
): Promise<AdminCategoryItem> {
  return apiRequest<AdminCategoryItem>(`/api/v1/admin/categories/${categoryId}`, {
    ...ADMIN_CREDENTIALS,
    method: 'PATCH',
    body: payload,
  })
}

export function deleteAdminCategory(categoryId: number): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/categories/${categoryId}`, {
    ...ADMIN_CREDENTIALS,
    method: 'DELETE',
  })
}
