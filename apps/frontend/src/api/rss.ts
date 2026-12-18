import { apiRequest } from './client'
import type {
  RSSConvertResponse,
  RSSFetchAllResponse,
  RSSFetchResult,
  RSSItemListResponse,
  RSSSourceItem,
  RSSSourceListResponse,
  RSSSourcePayload,
} from '../types/api'

const ADMIN_CREDENTIALS = { credentials: 'include' as const }

export function fetchRssSources(signal?: AbortSignal): Promise<RSSSourceListResponse> {
  return apiRequest<RSSSourceListResponse>('/api/v1/admin/rss-sources', {
    ...ADMIN_CREDENTIALS,
    signal,
  })
}

export function createRssSource(payload: RSSSourcePayload): Promise<RSSSourceItem> {
  return apiRequest<RSSSourceItem>('/api/v1/admin/rss-sources', {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
    body: payload,
  })
}

export function updateRssSource(
  sourceId: number,
  payload: Partial<RSSSourcePayload>,
): Promise<RSSSourceItem> {
  return apiRequest<RSSSourceItem>(`/api/v1/admin/rss-sources/${sourceId}`, {
    ...ADMIN_CREDENTIALS,
    method: 'PATCH',
    body: payload,
  })
}

export function deleteRssSource(sourceId: number): Promise<void> {
  return apiRequest<void>(`/api/v1/admin/rss-sources/${sourceId}`, {
    ...ADMIN_CREDENTIALS,
    method: 'DELETE',
  })
}

export function fetchSingleRssSource(sourceId: number): Promise<RSSFetchResult> {
  return apiRequest<RSSFetchResult>(`/api/v1/admin/rss-sources/${sourceId}/fetch`, {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
  })
}

export function fetchAllRssSources(): Promise<RSSFetchAllResponse> {
  return apiRequest<RSSFetchAllResponse>('/api/v1/admin/rss-sources/fetch-all', {
    ...ADMIN_CREDENTIALS,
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
  return apiRequest<RSSItemListResponse>(
    query ? `/api/v1/admin/rss-items?${query}` : '/api/v1/admin/rss-items',
    { ...ADMIN_CREDENTIALS, signal: params.signal },
  )
}

export function convertRssItemToDraft(
  itemId: number,
  categoryId?: number,
): Promise<RSSConvertResponse> {
  return apiRequest<RSSConvertResponse>(`/api/v1/admin/rss-items/${itemId}/convert`, {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
    body: categoryId !== undefined ? { category_id: categoryId } : {},
  })
}
