import { ApiError } from './news'
import type {
  RSSConvertResponse,
  RSSFetchAllResponse,
  RSSFetchResult,
  RSSItemListResponse,
  RSSSourceItem,
  RSSSourceListResponse,
  RSSSourcePayload,
} from '../types/api'

async function rssRequest<T>(url: string, init?: RequestInit): Promise<T> {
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
      // Keep fallback message
    }
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

export function fetchRssSources(signal?: AbortSignal): Promise<RSSSourceListResponse> {
  return rssRequest<RSSSourceListResponse>('/api/v1/admin/rss-sources', {
    method: 'GET',
    signal,
  })
}

export function createRssSource(payload: RSSSourcePayload): Promise<RSSSourceItem> {
  return rssRequest<RSSSourceItem>('/api/v1/admin/rss-sources', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateRssSource(
  sourceId: number,
  payload: Partial<RSSSourcePayload>,
): Promise<RSSSourceItem> {
  return rssRequest<RSSSourceItem>(`/api/v1/admin/rss-sources/${sourceId}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export function deleteRssSource(sourceId: number): Promise<void> {
  return rssRequest<void>(`/api/v1/admin/rss-sources/${sourceId}`, {
    method: 'DELETE',
  })
}

export function fetchSingleRssSource(sourceId: number): Promise<RSSFetchResult> {
  return rssRequest<RSSFetchResult>(`/api/v1/admin/rss-sources/${sourceId}/fetch`, {
    method: 'POST',
  })
}

export function fetchAllRssSources(): Promise<RSSFetchAllResponse> {
  return rssRequest<RSSFetchAllResponse>('/api/v1/admin/rss-sources/fetch-all', {
    method: 'POST',
  })
}

export function fetchRssItems(params: {
  page?: number
  pageSize?: number
  sourceId?: number
  status?: 'all' | 'pending' | 'converted'
  signal?: AbortSignal
}): Promise<RSSItemListResponse> {
  const qs = new URLSearchParams()
  if (params.page !== undefined) {
    qs.set('page', String(params.page))
  }
  if (params.pageSize !== undefined) {
    qs.set('page_size', String(params.pageSize))
  }
  if (params.sourceId !== undefined) {
    qs.set('source_id', String(params.sourceId))
  }
  if (params.status) {
    qs.set('status', params.status)
  }

  const query = qs.toString()
  return rssRequest<RSSItemListResponse>(
    query ? `/api/v1/admin/rss-items?${query}` : '/api/v1/admin/rss-items',
    { method: 'GET', signal: params.signal },
  )
}

export function convertRssItemToDraft(
  itemId: number,
  categoryId?: number,
): Promise<RSSConvertResponse> {
  return rssRequest<RSSConvertResponse>(`/api/v1/admin/rss-items/${itemId}/convert`, {
    method: 'POST',
    body: JSON.stringify(categoryId !== undefined ? { category_id: categoryId } : {}),
  })
}

