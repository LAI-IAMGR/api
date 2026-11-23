"""The health check's answer. The query is in app.repositories.health."""

from sqlalchemy.orm import Session

from app.repositories import health as health_repository


def check_database(db: Session) -> dict[str, str]:
    """Status ok and the server version when the database answers. If it does not, the query raises, the API
    answers 500, and Railway and the Docker healthcheck see the failure."""
    return {"status": "ok", "database": health_repository.get_database_version(db)}
