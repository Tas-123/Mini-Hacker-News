from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.article import ArticleDetail

ArticleTheme = Literal["purple", "blue", "orange", "green", "pink", "cyan"]
ArticleStatus = Literal["draft", "published"]


class AdminArticleCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    slug: str | None = Field(default=None, max_length=255)
    excerpt: str = Field(min_length=10)
    content: str | None = None
    category_id: int = Field(ge=1)
    source: str = Field(default="Editorial Desk", min_length=1, max_length=120)
    author: str = Field(default="Editorial Team", min_length=1, max_length=120)
    read_time: str = Field(default="5 min read", min_length=1, max_length=50)
    icon: str = Field(default="◈", min_length=1, max_length=16)
    theme: ArticleTheme = "blue"
    is_featured: bool = False
    status: ArticleStatus = "draft"


class AdminArticleUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=255)
    slug: str | None = Field(default=None, max_length=255)
    excerpt: str | None = Field(default=None, min_length=10)
    content: str | None = None
    category_id: int | None = Field(default=None, ge=1)
    source: str | None = Field(default=None, min_length=1, max_length=120)
    author: str | None = Field(default=None, min_length=1, max_length=120)
    read_time: str | None = Field(default=None, min_length=1, max_length=50)
    icon: str | None = Field(default=None, min_length=1, max_length=16)
    theme: ArticleTheme | None = None
    is_featured: bool | None = None
    status: ArticleStatus | None = None


class AdminArticleItem(ArticleDetail):
    status: str


class AdminArticleListResponse(BaseModel):
    items: list[AdminArticleItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    published_count: int
    draft_count: int


class AdminCategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    slug: str | None = Field(default=None, max_length=120)
    description: str | None = None


class AdminCategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    slug: str | None = Field(default=None, max_length=120)
    description: str | None = None


class AdminCategoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None
    article_count: int
    created_at: datetime


class AdminCategoryListResponse(BaseModel):
    items: list[AdminCategoryItem]
    total: int

