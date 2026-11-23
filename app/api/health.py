from fastapi import APIRouter

from app.db.session import DbSession
from app.services import health as health_service

router = APIRouter(tags=["health"])


@router.get("/health/db")
def db_health(db: DbSession):
    return health_service.check_database(db)
