import type {
  ArticleDetail,
  ArticleListResponse,
  CategoryDetailResponse,
  CategoryListResponse,
} from '../types/api'

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function requestJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, {
    headers: { Accept: 'application/json' },
    signal,
  })

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const payload = (await response.json()) as { detail?: string }
      if (payload.detail) {
        message = payload.detail
      }
    } catch {
      // Keep default status message when response body is not JSON
    }
    throw new ApiError(response.status, message)
  }

  return (await response.json()) as T
}

export function fetchArticles(params: {
  page?: number
  pageSize?: number
  category?: string
  q?: string
  signal?: AbortSignal
}): Promise<ArticleListResponse> {
  const searchParams = new URLSearchParams()
  if (params.page !== undefined) {
    searchParams.set('page', String(params.page))
  }
  if (params.pageSize !== undefined) {
    searchParams.set('page_size', String(params.pageSize))
  }
  if (params.category) {
    searchParams.set('category', params.category)
  }
  if (params.q && params.q.trim()) {
    searchParams.set('q', params.q.trim())
  }

  const query = searchParams.toString()
  return requestJson<ArticleListResponse>(
    query ? `/api/v1/articles?${query}` : '/api/v1/articles',
    params.signal,
  )
}

export function fetchArticleBySlug(
  slug: string,
  signal?: AbortSignal,
): Promise<ArticleDetail> {
  return requestJson<ArticleDetail>(
    `/api/v1/articles/${encodeURIComponent(slug)}`,
    signal,
  )
}

export function fetchCategories(signal?: AbortSignal): Promise<CategoryListResponse> {
  return requestJson<CategoryListResponse>('/api/v1/categories', signal)
}

export function fetchCategoryBySlug(
  slug: string,
  signal?: AbortSignal,
): Promise<CategoryDetailResponse> {
  return requestJson<CategoryDetailResponse>(
    `/api/v1/categories/${encodeURIComponent(slug)}`,
    signal,
  )
}

export function formatRelativeTime(publishedAt: string | null): string {
  if (!publishedAt) {
    return 'Just now'
  }

  const timestamp = Date.parse(publishedAt)
  if (Number.isNaN(timestamp)) {
    return ''
  }

  const diffMinutes = Math.max(1, Math.floor((Date.now() - timestamp) / 60000))
  if (diffMinutes < 60) {
    return `${diffMinutes} min ago`
  }

  const diffHours = Math.floor(diffMinutes / 60)
  if (diffHours === 1) {
    return '1 hour ago'
  }
  if (diffHours < 24) {
    return `${diffHours} hours ago`
  }

  const diffDays = Math.floor(diffHours / 24)
  return diffDays === 1 ? '1 day ago' : `${diffDays} days ago`
}

