"""Database queries for sessions (drives). A session has no table of its own: it is every row of the janelas table
with the same session_id, so these queries group that table."""

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, defer

from app.models.janela import Janela
from app.repositories.janela import build_conditions
from app.schemas.janela import JanelaFilters


def session_summaries_query() -> Select:
    """One row per session, totalled over all its windows."""
    return select(
        Janela.session_id,
        func.min(Janela.vehicle_id).label("vehicle_id"),
        func.min(Janela.inicio).label("inicio"),
        func.max(Janela.fim).label("fim"),
        func.count().label("janelas"),
        func.sum(Janela.dist_m).label("total_dist_m"),
        func.avg(Janela.avg_speed_kmh).label("avg_speed_kmh"),
    ).group_by(Janela.session_id)


def matching_sessions_query(f: JanelaFilters) -> Select:
    """Summaries of the sessions with at least one window matching the filters.

    The filters only choose sessions: the totals are always of the whole session, so the filters go in a
    subquery on session_id instead of in the WHERE of the totals.
    """
    query = session_summaries_query()
    if conditions := build_conditions(f):
        query = query.where(Janela.session_id.in_(select(Janela.session_id).where(*conditions)))
    return query


def count_sessions(db: Session, f: JanelaFilters) -> int:
    """How many sessions have at least one window matching the filters."""
    return db.scalar(select(func.count()).select_from(matching_sessions_query(f).subquery()))


def list_sessions(db: Session, f: JanelaFilters, limit: int, offset: int) -> list[dict]:
    """One page of the matching sessions' summaries, newest first."""
    rows = db.execute(
        matching_sessions_query(f).order_by(func.min(Janela.inicio).desc()).limit(limit).offset(offset)
    ).mappings()
    return [dict(r) for r in rows]


def get_session_summary(db: Session, session_id: int) -> dict | None:
    """The session's totals, or None if no window has that session_id."""
    row = db.execute(session_summaries_query().where(Janela.session_id == session_id)).mappings().first()
    return dict(row) if row is not None else None


def list_segments(db: Session, session_id: int) -> list[Janela]:
    """Every window of the session in driving order, with its GPS path but without the heavy features column."""
    rows = db.scalars(
        select(Janela).options(defer(Janela.features)).where(Janela.session_id == session_id).order_by(Janela.inicio)
    ).all()
    return list(rows)
