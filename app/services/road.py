"""Rules for roads: which roads are listed, how a road's counts become shares, and what its detail includes. The SQL
is in app.repositories.road."""

from collections import defaultdict

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.janela import UNKNOWN_CLASS
from app.repositories import road as road_repository
from app.schemas.road import (
    PageParams,
    RoadConditionProfile,
    RoadDetail,
    RoadSessionPage,
    RoadSummary,
    Speed,
    Spread,
    TrafficHour,
)
from app.services.errors import NotFoundError


def shares(counts: dict[str, int]) -> dict[str, float]:
    """Counts -> shares of their total, the biggest first (ties by name, so the order is stable)."""
    total = sum(counts.values())
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return {name: round(count / total, 4) for name, count in ranked}


def segment_counts_per_road(rows: list[dict]) -> dict[str, dict[str, int]]:
    """(road_ref, road_condition, segment_count) rows -> road_ref -> class -> segment count."""
    per_road = defaultdict(dict)
    for row in rows:
        per_road[row["road_ref"]][row["road_condition"]] = row["segment_count"]
    return per_road


def summarize(totals: dict, segment_counts: dict[str, int]) -> RoadSummary:
    """A road's list entry from its totals and its segments per class."""
    road_condition = shares(segment_counts)
    return RoadSummary(**totals, road_condition=road_condition, main_road_condition=next(iter(road_condition)))


def list_roads(db: Session) -> list[RoadSummary]:
    """Every named road with at least one classified segment, the one driven in the most sessions first."""
    segment_counts = segment_counts_per_road(road_repository.count_segments_per_class(db, settings.CONF_MIN))
    return [summarize(totals, segment_counts[totals["road_ref"]])
            for totals in road_repository.list_road_totals(db, settings.CONF_MIN)]


def traffic_by_hour(rows: list[dict]) -> list[TrafficHour]:
    """(hour, traffic_flow, pass_count) rows -> each hour's pass count and traffic class shares, in hour order."""
    per_hour = defaultdict(dict)
    for row in rows:
        per_hour[int(row["hour"])][row["traffic_flow"]] = row["pass_count"]
    return [TrafficHour(hour=hour, pass_count=sum(counts.values()), classes=shares(counts))
            for hour, counts in sorted(per_hour.items())]


def get_road(db: Session, road_ref: str, page: PageParams) -> RoadDetail:
    """The road's profile, its segments and one page of its sessions; raises NotFoundError when the road has no
    classified segment (it is not in the roads list)."""
    conf_min = settings.CONF_MIN
    overview = road_repository.get_road_overview(db, road_ref, conf_min)
    if overview is None:
        raise NotFoundError("Road not found")

    segment_counts = segment_counts_per_road(road_repository.count_segments_per_class(db, conf_min, road_ref))
    summary = summarize({key: overview[key] for key in RoadSummary.model_fields if key in overview},
                        segment_counts[road_ref])
    sessions = road_repository.list_sessions(db, road_ref, conf_min, page.limit, page.offset)
    for session in sessions:
        # a session none of whose passes could be classified alone has no own class
        session["own_road_condition"] = session["own_road_condition"] or UNKNOWN_CLASS

    return RoadDetail(
        **summary.model_dump(),
        street_names=road_repository.list_street_names(db, road_ref, conf_min),
        osm_highway=overview["osm_highway"],
        first_seen=overview["first_seen"],
        model_version=overview["model_version"],
        road_condition_profile=RoadConditionProfile(
            classes=summary.road_condition,
            median_confidence=overview["median_confidence"],
            pass_agreement=overview["pass_agreement"],
            median_roughness_by_class=road_repository.median_roughness_per_class(db, road_ref, conf_min),
        ),
        traffic_flow=shares(road_repository.count_passes_per_traffic_class(db, road_ref, conf_min)),
        traffic_by_hour=traffic_by_hour(
            road_repository.count_passes_per_hour_and_traffic_class(db, road_ref, conf_min)),
        speed_kmh=Speed(p25=overview["speed_p25"], median=overview["median_speed_kmh"], p75=overview["speed_p75"],
                        p85=overview["speed_p85"], limit_kmh=overview["speed_limit_kmh"],
                        time_over_limit_share=overview["time_over_limit_share"]),
        roughness=Spread(p25=overview["roughness_p25"], median=overview["roughness_median"],
                         p75=overview["roughness_p75"]),
        segments=road_repository.list_segments(db, road_ref, conf_min),
        sessions=RoadSessionPage(total=summary.session_count, limit=page.limit, offset=page.offset, items=sessions),
    )
