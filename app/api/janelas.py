from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from app.db.session import DbSession
from app.repositories import janela as repo
from app.schemas.janela import (
    JanelaDetail,
    JanelaFilters,
    JanelaListParams,
    JanelaPage,
    RoadSummary,
)

router = APIRouter(prefix="/janelas", tags=["janelas"])

Filters = Annotated[JanelaFilters, Query()]


@router.get("", response_model=JanelaPage)
def list_janelas(db: DbSession, params: Annotated[JanelaListParams, Query()]):
    total, items = repo.list_janelas(db, params, params.limit, params.offset)
    return JanelaPage(
        total=total, limit=params.limit, offset=params.offset, items=items
    )


@router.get("/labels")
def label_counts(db: DbSession, filters: Filters) -> dict[str, dict[str, int]]:
    return repo.label_counts(db, filters)


@router.get("/roads", response_model=list[RoadSummary])
def road_summaries(db: DbSession, filters: Filters):
    return repo.road_summaries(db, filters)


@router.get("/{janela_key}", response_model=JanelaDetail)
def get_janela(janela_key: str, db: DbSession):
    janela = repo.get_janela(db, janela_key)
    if janela is None:
        raise HTTPException(status_code=404, detail="Janela not found")
    return janela
