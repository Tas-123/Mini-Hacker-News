from datetime import datetime, timezone
import math
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin, verify_csrf_origin
from app.core.database import get_db
from app.models.article import Article
from app.models.category import Category
from app.schemas.admin import (
    AdminArticleCreate,
    AdminArticleItem,
    AdminArticleListResponse,
    AdminArticleUpdate,
)

router = APIRouter(
    prefix="/admin/articles",
    tags=["admin-articles"],
    dependencies=[Depends(require_admin)],
)

SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def normalize_slug(raw_slug: str | None, fallback_title: str) -> str:
    candidate = (raw_slug or "").strip().lower()
    if not candidate:
        candidate = re.sub(r"[^a-z0-9]+", "-", fallback_title.lower()).strip("-")
    if not candidate or not SLUG_PATTERN.match(candidate):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Slug must contain lowercase letters, numbers, and hyphens only.",
        )
    return candidate


def _unfeature_other_articles(db: Session, exclude_id: int | None = None) -> None:
    stmt = update(Article).where(Article.is_featured.is_(True))
    if exclude_id is not None:
        stmt = stmt.where(Article.id != exclude_id)
    db.execute(stmt.values(is_featured=False))


@router.get("", response_model=AdminArticleListResponse)
def list_admin_articles(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: str = Query(default="all", alias="status", pattern="^(all|draft|published)$"),
    category: str | None = Query(default=None, min_length=1, max_length=120),
    q: str | None = Query(default=None, min_length=1, max_length=200),
    db: Session = Depends(get_db),
):
    """List all articles (draft and published) with filters and summary counts."""
    try:
        filters = []
        if status_filter != "all":
            filters.append(Article.status == status_filter)
        if category:
            filters.append(Article.category.has(Category.slug == category.strip().lower()))
        if q and q.strip():
            term = f"%{q.strip()}%"
            filters.append(or_(Article.title.ilike(term), Article.excerpt.ilike(term)))

        total = db.scalar(select(func.count(Article.id)).where(*filters)) or 0
        published_count = (
            db.scalar(select(func.count(Article.id)).where(Article.status == "published")) or 0
        )
        draft_count = (
            db.scalar(select(func.count(Article.id)).where(Article.status == "draft")) or 0
        )
        total_pages = max(1, math.ceil(total / page_size))
        offset = (page - 1) * page_size

        stmt = (
            select(Article)
            .options(joinedload(Article.category))
            .where(*filters)
            .order_by(Article.updated_at.desc(), Article.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        items = list(db.scalars(stmt).all())

        return AdminArticleListResponse(
            items=[AdminArticleItem.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            published_count=published_count,
            draft_count=draft_count,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while listing articles") from exc


@router.get("/{article_id}", response_model=AdminArticleItem)
def get_admin_article(article_id: int, db: Session = Depends(get_db)):
    """Fetch a single article (draft or published) by ID."""
    article = db.scalar(
        select(Article).options(joinedload(Article.category)).where(Article.id == article_id)
    )
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")
    return AdminArticleItem.model_validate(article)


@router.post(
    "",
    response_model=AdminArticleItem,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf_origin)],
)
def create_admin_article(payload: AdminArticleCreate, db: Session = Depends(get_db)):
    """Create a draft or published article with unique slug and single-featured enforcement."""
    category = db.scalar(select(Category).where(Category.id == payload.category_id))
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    slug = normalize_slug(payload.slug, payload.title)
    existing = db.scalar(select(Article.id).where(Article.slug == slug))
    if existing is not None:
        raise HTTPException(status_code=409, detail="Article slug already exists")

    published_at = (
        datetime.now(timezone.utc) if payload.status == "published" else None
    )

    try:
        if payload.is_featured:
            _unfeature_other_articles(db)

        article = Article(
            title=payload.title.strip(),
            slug=slug,
            excerpt=payload.excerpt.strip(),
            content=payload.content.strip() if payload.content else None,
            category_id=payload.category_id,
            source=payload.source.strip(),
            author=payload.author.strip(),
            read_time=payload.read_time.strip(),
            icon=payload.icon.strip(),
            theme=payload.theme,
            is_featured=payload.is_featured,
            status=payload.status,
            published_at=published_at,
        )
        db.add(article)
        db.commit()
        db.refresh(article)
        article = db.scalar(
            select(Article).options(joinedload(Article.category)).where(Article.id == article.id)
        )
        return AdminArticleItem.model_validate(article)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Article slug already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while creating article") from exc


@router.patch(
    "/{article_id}",
    response_model=AdminArticleItem,
    dependencies=[Depends(verify_csrf_origin)],
)
def update_admin_article(
    article_id: int,
    payload: AdminArticleUpdate,
    db: Session = Depends(get_db),
):
    """Update an article's content, status, or featured flag atomically."""
    article = db.scalar(
        select(Article).options(joinedload(Article.category)).where(Article.id == article_id)
    )
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")

    updates = payload.model_dump(exclude_unset=True)

    if "category_id" in updates:
        cat_exists = db.scalar(select(Category.id).where(Category.id == updates["category_id"]))
        if cat_exists is None:
            raise HTTPException(status_code=404, detail="Category not found")

    if "slug" in updates:
        new_slug = normalize_slug(updates["slug"], updates.get("title", article.title))
        dup = db.scalar(select(Article.id).where(Article.slug == new_slug, Article.id != article_id))
        if dup is not None:
            raise HTTPException(status_code=409, detail="Article slug already exists")
        updates["slug"] = new_slug

    if "status" in updates:
        next_status = updates["status"]
        if next_status == "published" and article.status != "published":
            article.published_at = datetime.now(timezone.utc)
        elif next_status == "draft":
            article.published_at = None

    try:
        if updates.get("is_featured") is True:
            _unfeature_other_articles(db, exclude_id=article_id)

        for field, value in updates.items():
            if isinstance(value, str) and field not in {"content"}:
                value = value.strip()
            setattr(article, field, value)

        db.commit()
        db.refresh(article)
        article = db.scalar(
            select(Article).options(joinedload(Article.category)).where(Article.id == article.id)
        )
        return AdminArticleItem.model_validate(article)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Article slug already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while updating article") from exc


@router.delete(
    "/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_csrf_origin)],
)
def delete_admin_article(article_id: int, db: Session = Depends(get_db)):
    """Delete an article by ID."""
    article = db.scalar(select(Article).where(Article.id == article_id))
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")

    try:
        db.delete(article)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while deleting article") from exc

