"""Rules for sessions (drives): paging, and what the detail of one drive includes. The SQL is in
app.repositories.session."""

from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories import session as session_repository
from app.schemas.janela import JanelaListParams, SessionDetail, SessionPage
from app.services.errors import NotFoundError


def list_sessions(db: Session, params: JanelaListParams) -> SessionPage:
    """One page of the drives with at least one window matching the filters, newest first, with how many match
    in all."""
    total = session_repository.count_sessions(db, params)
    items = session_repository.list_sessions(db, params, params.limit, params.offset)
    return SessionPage(total=total, limit=params.limit, offset=params.offset, items=items)


def get_session(db: Session, session_id: int) -> SessionDetail:
    """The whole drive: its totals, every window in driving order with its GPS path, the model version, and the
    confidence below which the front end shows a prediction as unknown. Raises NotFoundError if it does not exist."""
    summary = session_repository.get_session_summary(db, session_id)
    if summary is None:
        raise NotFoundError("Session not found")
    # a session only exists through its windows, so once it has a summary it has at least one segment
    segments = session_repository.list_segments(db, session_id)
    return SessionDetail(
        **summary,
        # scripts/load_janelas.py always reloads the whole table from one prever.py run, so every window has the same
        # model version and the first one stands for the drive
        model_version=segments[0].model_version,
        conf_min=settings.CONF_MIN,
        segments=segments,
    )
