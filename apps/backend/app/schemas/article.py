from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.category import CategorySummary


class ArticleListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    slug: str
    excerpt: str
    category: CategorySummary
    source: str
    author: str
    read_time: str
    icon: str
    theme: str
    is_featured: bool
    published_at: datetime | None


class ArticleDetail(ArticleListItem):
    content: str | None
    created_at: datetime
    updated_at: datetime


class ArticleListResponse(BaseModel):
    items: list[ArticleListItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    featured: ArticleListItem | None = None

