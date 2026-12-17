from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.article import Article
from app.models.category import Category
from app.schemas.article import ArticleListItem
from app.schemas.category import (
    CategoryDetailResponse,
    CategoryListItem,
    CategoryListResponse,
)

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=CategoryListResponse)
def list_categories(db: Session = Depends(get_db)):
    """Return all categories with published article counts."""
    try:
        stmt = (
            select(
                Category,
                func.count(Article.id).label("article_count"),
            )
            .outerjoin(
                Article,
                and_(Article.category_id == Category.id, Article.status == "published"),
            )
            .group_by(Category.id)
            .order_by(Category.id.asc())
        )
        rows = db.execute(stmt).all()
        items = [
            CategoryListItem(
                id=category.id,
                name=category.name,
                slug=category.slug,
                description=category.description,
                article_count=count,
            )
            for category, count in rows
        ]
        return CategoryListResponse(items=items, total=len(items))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while fetching categories") from exc


@router.get("/{slug}", response_model=CategoryDetailResponse)
def get_category(slug: str, db: Session = Depends(get_db)):
    """Return category details and its published articles, or 404 if unknown."""
    try:
        category = db.scalar(select(Category).where(Category.slug == slug))
        if category is None:
            raise HTTPException(status_code=404, detail="Category not found")

        articles_stmt = (
            select(Article)
            .options(joinedload(Article.category))
            .where(Article.category_id == category.id, Article.status == "published")
            .order_by(Article.published_at.desc(), Article.id.desc())
        )
        articles = list(db.scalars(articles_stmt).all())

        return CategoryDetailResponse(
            id=category.id,
            name=category.name,
            slug=category.slug,
            description=category.description,
            article_count=len(articles),
            articles=[ArticleListItem.model_validate(item) for item in articles],
        )
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while fetching category") from exc

