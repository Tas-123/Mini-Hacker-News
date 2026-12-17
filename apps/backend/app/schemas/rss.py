from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.admin import AdminArticleItem


class RSSSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    feed_url: str = Field(min_length=8, max_length=500)
    site_url: str | None = Field(default=None, max_length=500)
    category_id: int | None = Field(default=None, ge=1)
    is_active: bool = True


class RSSSourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    feed_url: str | None = Field(default=None, min_length=8, max_length=500)
    site_url: str | None = Field(default=None, max_length=500)
    category_id: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class RSSSourceItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    feed_url: str
    site_url: str | None
    category_id: int | None
    category_name: str | None
    is_active: bool
    last_fetched_at: datetime | None
    created_at: datetime
    item_count: int


class RSSSourceListResponse(BaseModel):
    items: list[RSSSourceItem]
    total: int


class RSSFetchResult(BaseModel):
    source_id: int
    source_name: str
    status: Literal["fetched", "not_modified", "error"]
    items_fetched: int
    items_created: int
    duplicates_skipped: int
    message: str


class RSSFetchAllResponse(BaseModel):
    results: list[RSSFetchResult]
    total_sources: int
    total_created: int


class RSSItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rss_source_id: int
    source_name: str
    guid: str
    title: str
    link: str
    summary: str | None
    published_at: datetime | None
    article_id: int | None
    fetched_at: datetime


class RSSItemListResponse(BaseModel):
    items: list[RSSItemResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    pending_count: int
    converted_count: int


class RSSConvertRequest(BaseModel):
    category_id: int | None = Field(default=None, ge=1)


class RSSConvertResponse(BaseModel):
    item: RSSItemResponse
    article: AdminArticleItem

