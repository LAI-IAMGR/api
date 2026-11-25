"""Database queries for /roads. Only SQL lives here: app.services.road decides what to ask and shapes the answer.

Every query reads the same rows, the road's classified passes (classified_passes), so all the numbers of a road
describe the same passes."""

from sqlalchemy import ColumnElement, Select, case, func, null, select
from sqlalchemy.orm import Session

from app.models.janela import UNKNOWN_CLASS, Janela

# prefix letters followed by the road number, e.g. A13-1 -> A, EN103-3 -> EN
ROAD_TYPE_SQL = func.substring(Janela.road_ref, "^([A-Z]+)[0-9]")
# the pipeline decides traffic by the local hour of the day, so the hours here are Lisbon's too
LOCAL_TIMEZONE = "Europe/Lisbon"


def percentile(fraction: float, column: ColumnElement) -> ColumnElement:
    """The value below which `fraction` of the rows fall, interpolated; Postgres skips NULLs."""
    return func.percentile_cont(fraction).within_group(column)


def most_common(column: ColumnElement) -> ColumnElement:
    """The most frequent non-NULL value; on a tie Postgres takes the first in sort order."""
    return func.mode().within_group(column)


def classified_passes(conf_min: float) -> list[ColumnElement[bool]]:
    """Windows on a named road whose segment has a road condition the API shows: not unknown and at least
    conf_min confident (below it the front end shows unknown)."""
    return [Janela.road_ref.is_not(None), Janela.road_condition_pred != UNKNOWN_CLASS,
            Janela.road_condition_conf >= conf_min]


def shown_traffic_class(conf_min: float) -> ColumnElement:
    """The pass's traffic class, or unknown below conf_min, as the front end would show it."""
    return case((Janela.traffic_flow_conf >= conf_min, Janela.traffic_flow_pred), else_=UNKNOWN_CLASS)


def own_road_condition() -> ColumnElement:
    """The class the pass got on its own, before the road profile; NULL when it had none, so aggregates skip it."""
    return case((Janela.road_condition_window_pred != UNKNOWN_CLASS, Janela.road_condition_window_pred), else_=null())


def own_class_agrees() -> ColumnElement:
    """1 when the pass's own class is its segment's class, 0 when not, NULL when the pass had no class of its own,
    so an average is the share of agreeing passes among those that could agree."""
    return case((Janela.road_condition_window_pred == UNKNOWN_CLASS, null()),
                (Janela.road_condition_window_pred == Janela.road_condition_pred, 1.0), else_=0.0)


def road_totals_query(conf_min: float) -> Select:
    """One row per road with classified passes: its counts, median speed and latest pass."""
    return (
        select(
            Janela.road_ref,
            ROAD_TYPE_SQL.label("road_type"),
            func.count(Janela.road_segment_id.distinct()).label("segment_count"),
            func.count(Janela.session_id.distinct()).label("session_count"),
            func.count(Janela.vehicle_id.distinct()).label("vehicle_count"),
            func.count().label("pass_count"),
            percentile(0.5, Janela.avg_speed_kmh).label("median_speed_kmh"),
            func.max(Janela.fim).label("last_seen"),
        )
        .where(*classified_passes(conf_min))
        .group_by(Janela.road_ref)
    )


def list_road_totals(db: Session, conf_min: float) -> list[dict]:
    """Every road with classified passes, the one driven in the most sessions first."""
    query = road_totals_query(conf_min).order_by(func.count(Janela.session_id.distinct()).desc(), Janela.road_ref)
    return [dict(row) for row in db.execute(query).mappings()]


def count_segments_per_class(db: Session, conf_min: float, road_ref: str | None = None) -> list[dict]:
    """(road_ref, road_condition, segment_count) for every road, or for one; every pass over a segment has the
    segment's class, so counting distinct segments per class counts each segment once."""
    query = (
        select(Janela.road_ref, Janela.road_condition_pred.label("road_condition"),
               func.count(Janela.road_segment_id.distinct()).label("segment_count"))
        .where(*classified_passes(conf_min))
        .group_by(Janela.road_ref, Janela.road_condition_pred)
    )
    if road_ref is not None:
        query = query.where(Janela.road_ref == road_ref)
    return [dict(row) for row in db.execute(query).mappings()]


def get_road_overview(db: Session, road_ref: str, conf_min: float) -> dict | None:
    """The road's totals plus its speed, roughness and agreement statistics, or None if it has no classified pass."""
    query = (
        road_totals_query(conf_min)
        .add_columns(
            func.min(Janela.inicio).label("first_seen"),
            func.max(Janela.model_version).label("model_version"),
            most_common(Janela.osm_highway).label("osm_highway"),
            percentile(0.25, Janela.avg_speed_kmh).label("speed_p25"),
            percentile(0.75, Janela.avg_speed_kmh).label("speed_p75"),
            percentile(0.85, Janela.avg_speed_kmh).label("speed_p85"),
            percentile(0.5, Janela.speed_limit_kmh).label("speed_limit_kmh"),
            func.avg(Janela.over_limit_frac).label("time_over_limit_share"),
            percentile(0.25, Janela.roughness_index).label("roughness_p25"),
            percentile(0.5, Janela.roughness_index).label("roughness_median"),
            percentile(0.75, Janela.roughness_index).label("roughness_p75"),
            percentile(0.5, Janela.road_condition_conf).label("median_confidence"),
            func.avg(own_class_agrees()).label("pass_agreement"),
        )
        .where(Janela.road_ref == road_ref)
    )
    row = db.execute(query).mappings().first()
    return dict(row) if row is not None else None


def list_street_names(db: Session, road_ref: str, conf_min: float) -> list[str]:
    """The OSM street names on the road's classified passes, the most driven first."""
    query = (
        select(Janela.osm_name)
        .where(*classified_passes(conf_min), Janela.road_ref == road_ref, Janela.osm_name.is_not(None))
        .group_by(Janela.osm_name)
        .order_by(func.count().desc(), Janela.osm_name)
    )
    return list(db.scalars(query))


def median_roughness_per_class(db: Session, road_ref: str, conf_min: float) -> dict[str, float | None]:
    """Road condition class -> median roughness index of the road's passes on segments of that class."""
    query = (
        select(Janela.road_condition_pred, percentile(0.5, Janela.roughness_index))
        .where(*classified_passes(conf_min), Janela.road_ref == road_ref)
        .group_by(Janela.road_condition_pred)
    )
    return {road_condition: roughness for road_condition, roughness in db.execute(query)}


def count_passes_per_traffic_class(db: Session, road_ref: str, conf_min: float) -> dict[str, int]:
    """Traffic class (unknown below conf_min) -> how many of the road's passes have it."""
    traffic_class = shown_traffic_class(conf_min)
    query = (
        select(traffic_class, func.count())
        .where(*classified_passes(conf_min), Janela.road_ref == road_ref)
        .group_by(traffic_class)
    )
    return {traffic_flow: count for traffic_flow, count in db.execute(query)}


def count_passes_per_hour_and_traffic_class(db: Session, road_ref: str, conf_min: float) -> list[dict]:
    """(hour, traffic_flow, pass_count) for the road, the hour being the Lisbon hour the pass started."""
    hour = func.extract("hour", func.timezone(LOCAL_TIMEZONE, Janela.inicio)).label("hour")
    traffic_class = shown_traffic_class(conf_min).label("traffic_flow")
    query = (
        select(hour, traffic_class, func.count().label("pass_count"))
        .where(*classified_passes(conf_min), Janela.road_ref == road_ref)
        .group_by(hour, traffic_class)
        .order_by(hour)
    )
    return [dict(row) for row in db.execute(query).mappings()]


def list_segments(db: Session, road_ref: str, conf_min: float) -> list[dict]:
    """The road's classified segments with their road profile, most common traffic class and middle point."""
    query = (
        select(
            Janela.road_segment_id.label("segment_id"),
            most_common(Janela.osm_name).label("osm_name"),
            # constant over a segment's passes (it is the segment's profile), so min just picks it
            func.min(Janela.road_condition_pred).label("road_condition"),
            func.min(Janela.road_condition_conf).label("road_condition_conf"),
            func.max(Janela.road_condition_sessions).label("profile_sessions"),
            most_common(shown_traffic_class(conf_min)).label("traffic_flow"),
            percentile(0.5, Janela.features["latitude_median"].as_float()).label("latitude"),
            percentile(0.5, Janela.features["longitude_median"].as_float()).label("longitude"),
        )
        .where(*classified_passes(conf_min), Janela.road_ref == road_ref)
        .group_by(Janela.road_segment_id)
        .order_by(Janela.road_segment_id)
    )
    return [dict(row) for row in db.execute(query).mappings()]


def list_sessions(db: Session, road_ref: str, conf_min: float, limit: int, offset: int) -> list[dict]:
    """One page of the sessions with classified passes on the road, newest first, each totalled over those passes."""
    query = (
        select(
            Janela.session_id,
            func.min(Janela.vehicle_id).label("vehicle_id"),
            func.min(Janela.inicio).label("inicio"),
            func.max(Janela.fim).label("fim"),
            func.count().label("pass_count"),
            func.sum(Janela.dist_m).label("dist_m"),
            percentile(0.5, Janela.avg_speed_kmh).label("median_speed_kmh"),
            most_common(own_road_condition()).label("own_road_condition"),
            func.avg(own_class_agrees()).label("agreement"),
            most_common(shown_traffic_class(conf_min)).label("traffic_flow"),
        )
        .where(*classified_passes(conf_min), Janela.road_ref == road_ref)
        .group_by(Janela.session_id)
        # session_id breaks ties so the pages never overlap
        .order_by(func.min(Janela.inicio).desc(), Janela.session_id)
        .limit(limit)
        .offset(offset)
    )
    return [dict(row) for row in db.execute(query).mappings()]
