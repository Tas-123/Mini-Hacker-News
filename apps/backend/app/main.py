from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.admin_articles import router as admin_articles_router
from app.api.v1.admin_categories import router as admin_categories_router
from app.api.v1.admin_rss import router as admin_rss_router
from app.api.v1.articles import router as articles_router
from app.api.v1.auth import router as auth_router
from app.api.v1.categories import router as categories_router
from app.api.v1.health import router as health_router
from app.core.config import settings

def api_docs_kwargs() -> dict[str, str | None]:
    """Expose interactive API docs only outside production."""
    if settings.APP_ENV.strip().lower() == "production":
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "openapi_url": "/openapi.json",
    }


app = FastAPI(
    title="Mini Hacker News API",
    version="0.1.0",
    **api_docs_kwargs(),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Accept", "Content-Type", "Authorization"],
)

app.include_router(health_router, prefix=settings.API_V1_PREFIX)
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(articles_router, prefix=settings.API_V1_PREFIX)
app.include_router(categories_router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_articles_router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_categories_router, prefix=settings.API_V1_PREFIX)
app.include_router(admin_rss_router, prefix=settings.API_V1_PREFIX)

