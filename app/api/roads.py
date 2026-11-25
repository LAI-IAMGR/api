from typing import Annotated

from fastapi import APIRouter, Query

from app.db.session import DbSession
from app.schemas.errors import ErrorMessage
from app.schemas.road import PageParams, RoadDetail, RoadSummary
from app.services import road as road_service

router = APIRouter(prefix="/roads", tags=["roads"])

# app.main turns the service's NotFoundError into this answer; declaring it puts it in the OpenAPI description
ROAD_NOT_FOUND = {404: {"model": ErrorMessage, "description": "No road with that ref has a classified segment"}}


@router.get("", response_model=list[RoadSummary])
def list_roads(db: DbSession):
    """Named roads with at least one classified 200 m segment, the one driven in the most sessions first."""
    return road_service.list_roads(db)


@router.get("/{road_ref}", response_model=RoadDetail, responses=ROAD_NOT_FOUND)
def get_road(road_ref: str, db: DbSession, page: Annotated[PageParams, Query()]):
    """The road's profile (class shares, speed, roughness, traffic by hour), its segments to draw it, and one page
    of the sessions that drove it (limit / offset)."""
    return road_service.get_road(db, road_ref, page)
