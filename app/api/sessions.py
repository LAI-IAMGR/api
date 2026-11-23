from typing import Annotated

from fastapi import APIRouter, Query

from app.db.session import DbSession
from app.schemas.janela import JanelaListParams, SessionDetail, SessionPage
from app.services import session as session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=SessionPage)
def list_sessions(db: DbSession, params: Annotated[JanelaListParams, Query()]):
    """Drives, newest first. The janela filters pick sessions that have at least one matching window."""
    return session_service.list_sessions(db, params)


@router.get("/{session_id}", response_model=SessionDetail)
def get_session(session_id: int, db: DbSession):
    """The whole drive split into its windows (segments), in driving order, each with its GPS path."""
    return session_service.get_session(db, session_id)
