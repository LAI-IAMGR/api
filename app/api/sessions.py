from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.core.config import settings
from app.db.session import DbSession
from app.repositories import janela as repo
from app.schemas.janela import JanelaListParams, SessionDetail, SessionPage

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=SessionPage)
def list_sessions(db: DbSession, params: Annotated[JanelaListParams, Query()]):
    """Drives, newest first. The janela filters pick sessions that have at least one matching window."""
    total, items = repo.list_sessions(db, params, params.limit, params.offset)
    return SessionPage(total=total, limit=params.limit, offset=params.offset, items=items)


@router.get("/{session_id}", response_model=SessionDetail)
def get_session(session_id: int, db: DbSession):
    """The whole drive split into its windows (segments), in driving order, each with its GPS path."""
    session = repo.get_session(db, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {**session, "conf_min": settings.CONF_MIN}
