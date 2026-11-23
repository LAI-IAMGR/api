"""Database queries on the janelas table. Only SQL lives here: the rules about what to ask and how to shape the
answer are in app.services.janela."""

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, defer

from app.models.janela import TARGETS, Janela
from app.schemas.janela import JanelaFilters

# prefix letters followed by the road number, e.g. A13-1 -> A, EN103-3 -> EN
ROAD_TYPE_SQL = func.substring(Janela.road_ref, "^([A-Z]+)[0-9]")

# filter name -> column
EQUALS = {"session_id": "session_id", "vehicle_id": "vehicle_id", "completa": "completa", "anomaly": "anomaly_label"}
ANY_OF = {
    "regime": "regime",
    "road_ref": "road_ref",
    "osm_highway": "osm_highway",
    **{t: f"{t}_label" for t in TARGETS},
    **{f"{t}_pred": f"{t}_pred" for t in TARGETS},
}
RANGES = {
    "avg_speed_kmh": ("min_avg_speed_kmh", "max_avg_speed_kmh"),
    "roughness_index": ("min_roughness", "max_roughness"),
    "inicio": ("inicio_from", "inicio_to"),
}

# the JSONB columns are heavy; lists only load them when the response has them
WITHOUT_JSON = (defer(Janela.features), defer(Janela.trajeto))


def build_conditions(f: JanelaFilters) -> list[ColumnElement[bool]]:
    """The WHERE conditions for the filters that are set; unset filters add nothing."""
    conditions = []
    for name, col in EQUALS.items():
        if (value := getattr(f, name)) is not None:
            conditions.append(getattr(Janela, col) == value)
    for name, col in ANY_OF.items():
        if values := getattr(f, name):
            conditions.append(getattr(Janela, col).in_(values))
    for col, (low, high) in RANGES.items():
        if (value := getattr(f, low)) is not None:
            conditions.append(getattr(Janela, col) >= value)
        if (value := getattr(f, high)) is not None:
            conditions.append(getattr(Janela, col) <= value)
    if f.road_type:
        conditions.append(ROAD_TYPE_SQL.in_(f.road_type))
    if f.has_road_ref is not None:
        conditions.append(Janela.road_ref.is_not(None) if f.has_road_ref else Janela.road_ref.is_(None))
    if f.osm_name:
        conditions.append(Janela.osm_name.icontains(f.osm_name, autoescape=True))
    return conditions


def count_janelas(db: Session, f: JanelaFilters) -> int:
    """How many windows match the filters."""
    return db.scalar(select(func.count()).select_from(Janela).where(*build_conditions(f)))


def list_janelas(db: Session, f: JanelaFilters, limit: int, offset: int) -> list[Janela]:
    """One page of the windows matching the filters, in driving order, without the heavy JSON columns."""
    rows = db.scalars(
        select(Janela)
        .options(*WITHOUT_JSON)
        .where(*build_conditions(f))
        .order_by(Janela.session_id, Janela.inicio)
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows)


def get_janela(db: Session, janela_key: str) -> Janela | None:
    """The whole window, or None if no window has that key."""
    return db.get(Janela, janela_key)


def count_per_value(db: Session, f: JanelaFilters, column_name: str) -> dict[str | None, int]:
    """How many windows matching the filters have each value of one column, in the column's order (NULL last)."""
    column = getattr(Janela, column_name)
    rows = db.execute(select(column, func.count()).where(*build_conditions(f)).group_by(column).order_by(column)).all()
    return {value: count for value, count in rows}


def road_summaries(db: Session, f: JanelaFilters) -> list[dict]:
    """Per road, totals of the windows matching the filters, the most travelled road first."""
    rows = db.execute(
        select(
            Janela.road_ref,
            ROAD_TYPE_SQL.label("road_type"),
            func.count().label("janelas"),
            func.count(Janela.session_id.distinct()).label("sessions"),
            func.sum(Janela.dist_m).label("total_dist_m"),
            func.avg(Janela.avg_speed_kmh).label("avg_speed_kmh"),
        )
        .where(*build_conditions(f))
        .group_by(Janela.road_ref)
        .order_by(func.count().desc())
    ).mappings()
    return [dict(r) for r in rows]
