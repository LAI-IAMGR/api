from fastapi import APIRouter
from sqlalchemy import text

from app.db.session import DbSession

router = APIRouter(tags=["health"])


@router.get("/health/db")
def db_health(db: DbSession):
    version = db.execute(text("SELECT version()")).scalar_one()
    return {"status": "ok", "database": version}
