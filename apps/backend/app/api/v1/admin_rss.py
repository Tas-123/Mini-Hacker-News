from datetime import datetime, timezone
import math

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin, verify_csrf_origin
from app.api.v1.admin_articles import normalize_slug
from app.core.database import get_db
from app.models.article import Article
from app.models.category import Category
from app.models.rss_item import RSSItem
from app.models.rss_source import RSSSource
from app.schemas.admin import AdminArticleItem
from app.schemas.rss import (
    RSSConvertRequest,
    RSSConvertResponse,
    RSSFetchAllResponse,
    RSSFetchResult,
    RSSItemListResponse,
    RSSItemResponse,
    RSSSourceCreate,
    RSSSourceItem,
    RSSSourceListResponse,
    RSSSourceUpdate,
)
from app.services.rss_fetcher import (
    FeedFetchError,
    SSRFValidationError,
    fetch_and_parse_feed,
    validate_public_http_url,
)

router = APIRouter(
    prefix="/admin",
    tags=["admin-rss"],
    dependencies=[Depends(require_admin)],
)


def _source_to_schema(db: Session, source: RSSSource) -> RSSSourceItem:
    count = (
        db.scalar(select(func.count(RSSItem.id)).where(RSSItem.rss_source_id == source.id))
        or 0
    )
    return RSSSourceItem(
        id=source.id,
        name=source.name,
        feed_url=source.feed_url,
        site_url=source.site_url,
        category_id=source.category_id,
        category_name=source.category.name if source.category else None,
        is_active=source.is_active,
        last_fetched_at=source.last_fetched_at,
        created_at=source.created_at,
        item_count=count,
    )


def _unique_article_slug(db: Session, title: str) -> str:
    base = normalize_slug(None, title)[:240]
    candidate = base
    suffix = 2
    while db.scalar(select(Article.id).where(Article.slug == candidate)) is not None:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def _ingest_source(db: Session, source: RSSSource) -> RSSFetchResult:
    try:
        fetched = fetch_and_parse_feed(
            source.feed_url,
            etag=source.etag,
            last_modified=source.last_modified,
        )
    except (SSRFValidationError, FeedFetchError) as exc:
        return RSSFetchResult(
            source_id=source.id,
            source_name=source.name,
            status="error",
            items_fetched=0,
            items_created=0,
            duplicates_skipped=0,
            message=str(exc),
        )

    now = datetime.now(timezone.utc)
    source.last_fetched_at = now

    if fetched.not_modified:
        db.commit()
        return RSSFetchResult(
            source_id=source.id,
            source_name=source.name,
            status="not_modified",
            items_fetched=0,
            items_created=0,
            duplicates_skipped=0,
            message="Feed not modified since last fetch.",
        )

    source.etag = fetched.etag
    source.last_modified = fetched.last_modified

    existing_guids = set(
        db.scalars(select(RSSItem.guid).where(RSSItem.rss_source_id == source.id)).all()
    )
    existing_links = set(
        db.scalars(select(RSSItem.link).where(RSSItem.rss_source_id == source.id)).all()
    )

    created = 0
    skipped = 0
    for entry in fetched.entries:
        if entry.guid in existing_guids or entry.link in existing_links:
            skipped += 1
            continue
        existing_guids.add(entry.guid)
        existing_links.add(entry.link)
        db.add(
            RSSItem(
                rss_source_id=source.id,
                guid=entry.guid,
                title=entry.title,
                link=entry.link,
                summary=entry.summary,
                published_at=entry.published_at,
            )
        )
        created += 1

    db.commit()
    return RSSFetchResult(
        source_id=source.id,
        source_name=source.name,
        status="fetched",
        items_fetched=len(fetched.entries),
        items_created=created,
        duplicates_skipped=skipped,
        message=f"Fetched {len(fetched.entries)} items ({created} new, {skipped} skipped).",
    )


@router.get("/rss-sources", response_model=RSSSourceListResponse)
def list_rss_sources(db: Session = Depends(get_db)):
    """List all configured RSS sources with item counts."""
    try:
        stmt = (
            select(RSSSource, func.count(RSSItem.id).label("item_count"))
            .outerjoin(RSSItem, RSSItem.rss_source_id == RSSSource.id)
            .options(joinedload(RSSSource.category))
            .group_by(RSSSource.id)
            .order_by(RSSSource.id.asc())
        )
        rows = db.execute(stmt).unique().all()
        items = [
            RSSSourceItem(
                id=src.id,
                name=src.name,
                feed_url=src.feed_url,
                site_url=src.site_url,
                category_id=src.category_id,
                category_name=src.category.name if src.category else None,
                is_active=src.is_active,
                last_fetched_at=src.last_fetched_at,
                created_at=src.created_at,
                item_count=count,
            )
            for src, count in rows
        ]
        return RSSSourceListResponse(items=items, total=len(items))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while listing RSS sources") from exc


@router.post(
    "/rss-sources",
    response_model=RSSSourceItem,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf_origin)],
)
def create_rss_source(payload: RSSSourceCreate, db: Session = Depends(get_db)):
    """Create a new RSS feed source after SSRF and category validation."""
    try:
        feed_url = validate_public_http_url(payload.feed_url)
        site_url = validate_public_http_url(payload.site_url) if payload.site_url else None
    except SSRFValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.category_id is not None:
        cat_exists = db.scalar(select(Category.id).where(Category.id == payload.category_id))
        if cat_exists is None:
            raise HTTPException(status_code=404, detail="Category not found")

    if db.scalar(select(RSSSource.id).where(RSSSource.feed_url == feed_url)) is not None:
        raise HTTPException(status_code=409, detail="RSS feed URL already exists")

    try:
        source = RSSSource(
            name=payload.name.strip(),
            feed_url=feed_url,
            site_url=site_url,
            category_id=payload.category_id,
            is_active=payload.is_active,
        )
        db.add(source)
        db.commit()
        source = db.scalar(
            select(RSSSource).options(joinedload(RSSSource.category)).where(RSSSource.id == source.id)
        )
        return _source_to_schema(db, source)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="RSS feed URL already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while creating RSS source") from exc


@router.patch(
    "/rss-sources/{source_id}",
    response_model=RSSSourceItem,
    dependencies=[Depends(verify_csrf_origin)],
)
def update_rss_source(
    source_id: int,
    payload: RSSSourceUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing RSS source or toggle its active state."""
    source = db.scalar(
        select(RSSSource).options(joinedload(RSSSource.category)).where(RSSSource.id == source_id)
    )
    if source is None:
        raise HTTPException(status_code=404, detail="RSS source not found")

    updates = payload.model_dump(exclude_unset=True)
    if "feed_url" in updates and updates["feed_url"] is not None:
        try:
            updates["feed_url"] = validate_public_http_url(updates["feed_url"])
        except SSRFValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        dup = db.scalar(
            select(RSSSource.id).where(
                RSSSource.feed_url == updates["feed_url"], RSSSource.id != source_id
            )
        )
        if dup is not None:
            raise HTTPException(status_code=409, detail="RSS feed URL already exists")

    if "site_url" in updates:
        if updates["site_url"]:
            try:
                updates["site_url"] = validate_public_http_url(updates["site_url"])
            except SSRFValidationError as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
        else:
            updates["site_url"] = None

    if "category_id" in updates and updates["category_id"] is not None:
        cat_exists = db.scalar(select(Category.id).where(Category.id == updates["category_id"]))
        if cat_exists is None:
            raise HTTPException(status_code=404, detail="Category not found")

    try:
        for field, value in updates.items():
            if isinstance(value, str) and field == "name":
                value = value.strip()
            setattr(source, field, value)
        db.commit()
        source = db.scalar(
            select(RSSSource).options(joinedload(RSSSource.category)).where(RSSSource.id == source_id)
        )
        return _source_to_schema(db, source)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="RSS feed URL already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while updating RSS source") from exc


@router.delete(
    "/rss-sources/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_csrf_origin)],
)
def delete_rss_source(source_id: int, db: Session = Depends(get_db)):
    """Delete an RSS source (cascades to its RSS items; preserves converted draft articles)."""
    source = db.scalar(select(RSSSource).where(RSSSource.id == source_id))
    if source is None:
        raise HTTPException(status_code=404, detail="RSS source not found")

    try:
        db.delete(source)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while deleting RSS source") from exc


@router.post(
    "/rss-sources/fetch-all",
    response_model=RSSFetchAllResponse,
    dependencies=[Depends(verify_csrf_origin)],
)
def fetch_all_rss_sources(db: Session = Depends(get_db)):
    """Fetch all active RSS sources independently so one failure does not block others."""
    sources = list(db.scalars(select(RSSSource).where(RSSSource.is_active.is_(True)).order_by(RSSSource.id.asc())).all())
    results = [_ingest_source(db, src) for src in sources]
    return RSSFetchAllResponse(
        results=results,
        total_sources=len(sources),
        total_created=sum(r.items_created for r in results),
    )


@router.post(
    "/rss-sources/{source_id}/fetch",
    response_model=RSSFetchResult,
    dependencies=[Depends(verify_csrf_origin)],
)
def fetch_single_rss_source(source_id: int, db: Session = Depends(get_db)):
    """Fetch and ingest items from a single RSS source."""
    source = db.scalar(select(RSSSource).where(RSSSource.id == source_id))
    if source is None:
        raise HTTPException(status_code=404, detail="RSS source not found")
    return _ingest_source(db, source)


@router.get("/rss-items", response_model=RSSItemListResponse)
def list_rss_items(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    source_id: int | None = Query(default=None, ge=1),
    review_status: str = Query(
        default="pending", alias="status", pattern="^(all|pending|converted)$"
    ),
    db: Session = Depends(get_db),
):
    """List fetched RSS items for admin review."""
    try:
        filters = []
        if source_id is not None:
            filters.append(RSSItem.rss_source_id == source_id)
        if review_status == "pending":
            filters.append(RSSItem.article_id.is_(None))
        elif review_status == "converted":
            filters.append(RSSItem.article_id.is_not(None))

        total = db.scalar(select(func.count(RSSItem.id)).where(*filters)) or 0
        pending_count = (
            db.scalar(select(func.count(RSSItem.id)).where(RSSItem.article_id.is_(None))) or 0
        )
        converted_count = (
            db.scalar(select(func.count(RSSItem.id)).where(RSSItem.article_id.is_not(None))) or 0
        )
        total_pages = max(1, math.ceil(total / page_size))
        offset = (page - 1) * page_size

        stmt = (
            select(RSSItem)
            .options(joinedload(RSSItem.rss_source))
            .where(*filters)
            .order_by(RSSItem.published_at.desc(), RSSItem.id.desc())
            .offset(offset)
            .limit(page_size)
        )
        rows = list(db.scalars(stmt).all())
        items = [
            RSSItemResponse(
                id=row.id,
                rss_source_id=row.rss_source_id,
                source_name=row.rss_source.name,
                guid=row.guid,
                title=row.title,
                link=row.link,
                summary=row.summary,
                published_at=row.published_at,
                article_id=row.article_id,
                fetched_at=row.fetched_at,
            )
            for row in rows
        ]
        return RSSItemListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            pending_count=pending_count,
            converted_count=converted_count,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while listing RSS items") from exc


@router.post(
    "/rss-items/{item_id}/convert",
    response_model=RSSConvertResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf_origin)],
)
def convert_rss_item_to_draft(
    item_id: int,
    payload: RSSConvertRequest | None = None,
    db: Session = Depends(get_db),
):
    """Convert an RSS item into a draft Article (never auto-published)."""
    item = db.scalar(
        select(RSSItem).options(joinedload(RSSItem.rss_source)).where(RSSItem.id == item_id)
    )
    if item is None:
        raise HTTPException(status_code=404, detail="RSS item not found")

    if item.article_id is not None:
        raise HTTPException(status_code=409, detail="RSS item has already been converted to a draft")

    target_category_id = (
        payload.category_id if payload and payload.category_id is not None else item.rss_source.category_id
    )
    if target_category_id is None:
        first_cat = db.scalar(select(Category.id).order_by(Category.id.asc()).limit(1))
        if first_cat is None:
            raise HTTPException(status_code=422, detail="No category available for draft article")
        target_category_id = first_cat
    else:
        if db.scalar(select(Category.id).where(Category.id == target_category_id)) is None:
            raise HTTPException(status_code=404, detail="Category not found")

    slug = _unique_article_slug(db, item.title)
    excerpt = item.summary or item.title

    try:
        article = Article(
            title=item.title[:255],
            slug=slug,
            excerpt=excerpt,
            content=f"Source reference: {item.link}",
            category_id=target_category_id,
            source=item.rss_source.name[:120],
            author=item.rss_source.name[:120],
            read_time="3 min read",
            icon="◈",
            theme="blue",
            is_featured=False,
            status="draft",
            published_at=None,
        )
        db.add(article)
        db.flush()
        item.article_id = article.id
        db.commit()

        article = db.scalar(
            select(Article).options(joinedload(Article.category)).where(Article.id == article.id)
        )
        item_schema = RSSItemResponse(
            id=item.id,
            rss_source_id=item.rss_source_id,
            source_name=item.rss_source.name,
            guid=item.guid,
            title=item.title,
            link=item.link,
            summary=item.summary,
            published_at=item.published_at,
            article_id=item.article_id,
            fetched_at=item.fetched_at,
        )
        return RSSConvertResponse(
            item=item_schema,
            article=AdminArticleItem.model_validate(article),
        )
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while converting RSS item") from exc

