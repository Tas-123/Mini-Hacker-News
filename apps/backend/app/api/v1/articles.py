import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.article import Article
from app.models.category import Category
from app.schemas.article import ArticleDetail, ArticleListItem, ArticleListResponse

router = APIRouter(prefix="/articles", tags=["articles"])


@router.get("", response_model=ArticleListResponse)
def list_articles(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=4, ge=1, le=50),
    category: str | None = Query(default=None, min_length=1, max_length=120),
    q: str | None = Query(default=None, min_length=1, max_length=200),
    db: Session = Depends(get_db),
):
    """Return paginated published articles with optional category and search filters."""
    try:
        filters = [Article.status == "published"]

        if category:
            filters.append(Article.category.has(Category.slug == category.strip().lower()))

        if q and q.strip():
            term = f"%{q.strip()}%"
            filters.append(or_(Article.title.ilike(term), Article.excerpt.ilike(term)))

        total = db.scalar(select(func.count(Article.id)).where(*filters)) or 0
        total_pages = max(1, math.ceil(total / page_size))
        offset = (page - 1) * page_size

        stmt = (
            select(Article)
            .options(joinedload(Article.category))
            .where(*filters)
            .order_by(Article.published_at.desc(), Article.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = list(db.scalars(stmt).all())

        featured = None
        if page == 1 and not category and not (q and q.strip()):
            featured_stmt = (
                select(Article)
                .options(joinedload(Article.category))
                .where(Article.status == "published", Article.is_featured.is_(True))
                .order_by(Article.published_at.desc(), Article.id.desc())
                .limit(1)
            )
            featured_row = db.scalar(featured_stmt)
            if featured_row is not None:
                featured = ArticleListItem.model_validate(featured_row)

        return ArticleListResponse(
            items=[ArticleListItem.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            featured=featured,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while fetching articles") from exc


@router.get("/{slug}", response_model=ArticleDetail)
def get_article(slug: str, db: Session = Depends(get_db)):
    """Return a single published article by slug, or 404 if not found."""
    try:
        stmt = (
            select(Article)
            .options(joinedload(Article.category))
            .where(Article.slug == slug, Article.status == "published")
        )
        article = db.scalar(stmt)
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while fetching article") from exc

    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")

    return ArticleDetail.model_validate(article)

