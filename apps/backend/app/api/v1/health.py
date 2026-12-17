from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import check_db_connection, get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Report API and database connectivity status safely."""
    if check_db_connection(db):
        return {"status": "ok", "database": "connected"}

    return JSONResponse(
        status_code=503,
        content={"status": "degraded", "database": "unavailable"},
    )

