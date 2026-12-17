export interface CategorySummary {
  id: number
  name: string
  slug: string
  description: string | null
}

export interface CategoryListItem extends CategorySummary {
  article_count: number
}

export interface CategoryListResponse {
  items: CategoryListItem[]
  total: number
}

export interface ArticleListItem {
  id: number
  title: string
  slug: string
  excerpt: string
  category: CategorySummary
  source: string
  author: string
  read_time: string
  icon: string
  theme: string
  is_featured: boolean
  published_at: string | null
}

export interface ArticleDetail extends ArticleListItem {
  content: string | null
  created_at: string
  updated_at: string
}

export interface ArticleListResponse {
  items: ArticleListItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
  featured: ArticleListItem | null
}

export interface CategoryDetailResponse extends CategoryListItem {
  articles: ArticleListItem[]
}

export interface UserPublic {
  id: number
  email: string
  username: string
  role: string
  is_active: boolean
  created_at: string
}

export interface AuthResponse {
  user: UserPublic
  message: string
}

export type ArticleTheme = 'purple' | 'blue' | 'orange' | 'green' | 'pink' | 'cyan'
export type ArticleStatus = 'draft' | 'published'

export interface AdminArticleItem extends ArticleDetail {
  status: ArticleStatus
}

export interface AdminArticleListResponse {
  items: AdminArticleItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
  published_count: number
  draft_count: number
}

export interface AdminArticlePayload {
  title: string
  slug?: string | null
  excerpt: string
  content?: string | null
  category_id: number
  source: string
  author: string
  read_time: string
  icon: string
  theme: ArticleTheme
  is_featured: boolean
  status: ArticleStatus
}

export interface AdminCategoryItem extends CategorySummary {
  article_count: number
  created_at: string
}

export interface AdminCategoryListResponse {
  items: AdminCategoryItem[]
  total: number
}

export interface AdminCategoryPayload {
  name: string
  slug?: string | null
  description?: string | null
}

export interface RSSSourceItem {
  id: number
  name: string
  feed_url: string
  site_url: string | null
  category_id: number | null
  category_name: string | null
  is_active: boolean
  last_fetched_at: string | null
  created_at: string
  item_count: number
}

export interface RSSSourceListResponse {
  items: RSSSourceItem[]
  total: number
}

export interface RSSSourcePayload {
  name: string
  feed_url: string
  site_url?: string | null
  category_id?: number | null
  is_active: boolean
}

export interface RSSFetchResult {
  source_id: number
  source_name: string
  status: 'fetched' | 'not_modified' | 'error'
  items_fetched: number
  items_created: number
  duplicates_skipped: number
  message: string
}

export interface RSSFetchAllResponse {
  results: RSSFetchResult[]
  total_sources: number
  total_created: number
}

export interface RSSItem {
  id: number
  rss_source_id: number
  source_name: string
  guid: string
  title: string
  link: string
  summary: string | null
  published_at: string | null
  article_id: number | null
  fetched_at: string
}

export interface RSSItemListResponse {
  items: RSSItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
  pending_count: number
  converted_count: number
}

export interface RSSConvertResponse {
  item: RSSItem
  article: AdminArticleItem
}

