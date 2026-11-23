from typing import Annotated

from fastapi import APIRouter, Query

from app.db.session import DbSession
from app.schemas.janela import (
    JanelaDetail,
    JanelaFilters,
    JanelaListParams,
    JanelaPage,
    RoadSummary,
)
from app.services import janela as janela_service

router = APIRouter(prefix="/janelas", tags=["janelas"])

Filters = Annotated[JanelaFilters, Query()]


@router.get("", response_model=JanelaPage)
def list_janelas(db: DbSession, params: Annotated[JanelaListParams, Query()]):
    return janela_service.list_janelas(db, params)


@router.get("/labels")
def label_counts(db: DbSession, filters: Filters) -> dict[str, dict[str, int]]:
    return janela_service.count_labels(db, filters)


@router.get("/roads", response_model=list[RoadSummary])
def road_summaries(db: DbSession, filters: Filters):
    return janela_service.list_road_summaries(db, filters)


@router.get("/{janela_key}", response_model=JanelaDetail)
def get_janela(janela_key: str, db: DbSession):
    return janela_service.get_janela(db, janela_key)
