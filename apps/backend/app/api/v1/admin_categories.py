from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import require_admin, verify_csrf_origin
from app.api.v1.admin_articles import normalize_slug
from app.core.database import get_db
from app.models.article import Article
from app.models.category import Category
from app.schemas.admin import (
    AdminCategoryCreate,
    AdminCategoryItem,
    AdminCategoryListResponse,
    AdminCategoryUpdate,
)

router = APIRouter(
    prefix="/admin/categories",
    tags=["admin-categories"],
    dependencies=[Depends(require_admin)],
)


def _category_with_count(db: Session, category: Category) -> AdminCategoryItem:
    count = (
        db.scalar(select(func.count(Article.id)).where(Article.category_id == category.id)) or 0
    )
    return AdminCategoryItem(
        id=category.id,
        name=category.name,
        slug=category.slug,
        description=category.description,
        article_count=count,
        created_at=category.created_at,
    )


@router.get("", response_model=AdminCategoryListResponse)
def list_admin_categories(db: Session = Depends(get_db)):
    """List all categories with total assigned article counts (draft + published)."""
    try:
        stmt = (
            select(Category, func.count(Article.id).label("article_count"))
            .outerjoin(Article, Article.category_id == Category.id)
            .group_by(Category.id)
            .order_by(Category.id.asc())
        )
        rows = db.execute(stmt).all()
        items = [
            AdminCategoryItem(
                id=category.id,
                name=category.name,
                slug=category.slug,
                description=category.description,
                article_count=count,
                created_at=category.created_at,
            )
            for category, count in rows
        ]
        return AdminCategoryListResponse(items=items, total=len(items))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=500, detail="Database error while listing categories") from exc


@router.post(
    "",
    response_model=AdminCategoryItem,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf_origin)],
)
def create_admin_category(payload: AdminCategoryCreate, db: Session = Depends(get_db)):
    """Create a new category with unique name and slug validation."""
    name = payload.name.strip()
    slug = normalize_slug(payload.slug, name)

    dup = db.scalar(
        select(Category.id).where((Category.name == name) | (Category.slug == slug))
    )
    if dup is not None:
        raise HTTPException(status_code=409, detail="Category name or slug already exists")

    try:
        category = Category(
            name=name,
            slug=slug,
            description=payload.description.strip() if payload.description else None,
        )
        db.add(category)
        db.commit()
        db.refresh(category)
        return _category_with_count(db, category)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category name or slug already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while creating category") from exc


@router.patch(
    "/{category_id}",
    response_model=AdminCategoryItem,
    dependencies=[Depends(verify_csrf_origin)],
)
def update_admin_category(
    category_id: int,
    payload: AdminCategoryUpdate,
    db: Session = Depends(get_db),
):
    """Update category name, slug, or description."""
    category = db.scalar(select(Category).where(Category.id == category_id))
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates:
        updates["name"] = updates["name"].strip()
        dup_name = db.scalar(
            select(Category.id).where(Category.name == updates["name"], Category.id != category_id)
        )
        if dup_name is not None:
            raise HTTPException(status_code=409, detail="Category name already exists")

    if "slug" in updates:
        new_slug = normalize_slug(updates["slug"], updates.get("name", category.name))
        dup_slug = db.scalar(
            select(Category.id).where(Category.slug == new_slug, Category.id != category_id)
        )
        if dup_slug is not None:
            raise HTTPException(status_code=409, detail="Category slug already exists")
        updates["slug"] = new_slug

    try:
        for field, value in updates.items():
            if field == "description" and isinstance(value, str):
                value = value.strip() or None
            setattr(category, field, value)

        db.commit()
        db.refresh(category)
        return _category_with_count(db, category)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category name or slug already exists") from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while updating category") from exc


@router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_csrf_origin)],
)
def delete_admin_category(category_id: int, db: Session = Depends(get_db)):
    """Safely delete a category only when no articles reference it."""
    category = db.scalar(select(Category).where(Category.id == category_id))
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    assigned_count = (
        db.scalar(select(func.count(Article.id)).where(Article.category_id == category_id)) or 0
    )
    if assigned_count > 0:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete category while articles are assigned to it",
        )

    try:
        db.delete(category)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Database error while deleting category") from exc

