from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from app.schemas.article import ArticleListItem


class CategorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None


class CategoryListItem(CategorySummary):
    article_count: int


class CategoryListResponse(BaseModel):
    items: list[CategoryListItem]
    total: int


class CategoryDetailResponse(CategoryListItem):
    articles: list[ArticleListItem]
