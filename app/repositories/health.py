"""Database query for the health check."""

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_database_version(db: Session) -> str:
    """The Postgres server's version string; getting any answer proves the connection works."""
    return db.execute(text("SELECT version()")).scalar_one()
