from fastapi import APIRouter

from app.db.session import DbSession
from app.services import health as health_service

router = APIRouter(tags=["health"])


@router.get("/health/db")
def db_health(db: DbSession) -> dict[str, str]:
    """{"status": "ok", "database": <Postgres version>} when the database answers; 500 when it does not."""
    return health_service.check_database(db)
