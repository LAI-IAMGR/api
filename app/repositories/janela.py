from sqlalchemy import ColumnElement, Select, func, select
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


def list_janelas(db: Session, f: JanelaFilters, limit: int, offset: int) -> tuple[int, list[Janela]]:
    conditions = build_conditions(f)
    total = db.scalar(select(func.count()).select_from(Janela).where(*conditions))
    rows = db.scalars(
        select(Janela)
        .options(*WITHOUT_JSON)
        .where(*conditions)
        .order_by(Janela.session_id, Janela.inicio)
        .limit(limit)
        .offset(offset)
    ).all()
    return total, list(rows)


def get_janela(db: Session, janela_key: str) -> Janela | None:
    return db.get(Janela, janela_key)


def label_counts(db: Session, f: JanelaFilters) -> dict[str, dict[str, int]]:
    """Counts per class of each target's prediction under <target>_pred, and of its old rule label under <target>."""
    conditions = build_conditions(f)
    cols = [f"{t}_pred" for t in TARGETS] + [f"{t}_label" for t in TARGETS]
    counts = {}
    for name in cols:
        col = getattr(Janela, name)
        rows = db.execute(select(col, func.count()).where(*conditions).group_by(col).order_by(col)).all()
        counts[name.removesuffix("_label")] = {(label if label is not None else "unlabeled"): n for label, n in rows}
    return counts


def road_summaries(db: Session, f: JanelaFilters) -> list[dict]:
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


def session_summaries_query() -> Select:
    return select(
        Janela.session_id,
        func.min(Janela.vehicle_id).label("vehicle_id"),
        func.min(Janela.inicio).label("inicio"),
        func.max(Janela.fim).label("fim"),
        func.count().label("janelas"),
        func.sum(Janela.dist_m).label("total_dist_m"),
        func.avg(Janela.avg_speed_kmh).label("avg_speed_kmh"),
    ).group_by(Janela.session_id)


def list_sessions(db: Session, f: JanelaFilters, limit: int, offset: int) -> tuple[int, list[dict]]:
    """Sessions with at least one window matching the filters; the totals are always of the whole session."""
    query = session_summaries_query()
    if conditions := build_conditions(f):
        query = query.where(Janela.session_id.in_(select(Janela.session_id).where(*conditions)))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(query.order_by(func.min(Janela.inicio).desc()).limit(limit).offset(offset)).mappings()
    return total, [dict(r) for r in rows]


def get_session(db: Session, session_id: int) -> dict | None:
    """The whole drive: its summary and every window in driving order, each with its GPS path."""
    summary = db.execute(session_summaries_query().where(Janela.session_id == session_id)).mappings().first()
    if summary is None:
        return None
    segments = db.scalars(
        select(Janela).options(defer(Janela.features)).where(Janela.session_id == session_id).order_by(Janela.inicio)
    ).all()
    return {**summary, "model_version": segments[0].model_version, "segments": list(segments)}
