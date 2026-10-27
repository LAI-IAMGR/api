from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.models.janela import TARGETS, Janela
from app.schemas.janela import JanelaFilters

# prefix letters followed by the road number, e.g. A13-1 -> A, EN103-3 -> EN
ROAD_TYPE_SQL = func.substring(Janela.road_ref, "^([A-Z]+)[0-9]")

EQUALS = ("session_id", "imei", "completa", "anomaly")
ANY_OF = ("regime", "road_ref", "osm_highway", *TARGETS)
RANGES = {
    "avg_speed_kmh": ("min_avg_speed_kmh", "max_avg_speed_kmh"),
    "roughness_index": ("min_roughness", "max_roughness"),
    "inicio": ("inicio_from", "inicio_to"),
}


def build_conditions(f: JanelaFilters) -> list[ColumnElement[bool]]:
    conditions = []
    for name in EQUALS:
        if (value := getattr(f, name)) is not None:
            conditions.append(getattr(Janela, name) == value)
    for name in ANY_OF:
        if values := getattr(f, name):
            conditions.append(getattr(Janela, name).in_(values))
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
        select(Janela).where(*conditions).order_by(Janela.session_id, Janela.inicio).limit(limit).offset(offset)
    ).all()
    return total, list(rows)


def get_janela(db: Session, janela_id: int) -> Janela | None:
    return db.get(Janela, janela_id)


def label_counts(db: Session, f: JanelaFilters) -> dict[str, dict[str, int]]:
    conditions = build_conditions(f)
    counts = {}
    for target in TARGETS:
        col = getattr(Janela, target)
        rows = db.execute(select(col, func.count()).where(*conditions).group_by(col).order_by(col)).all()
        counts[target] = {(label if label is not None else "unlabeled"): n for label, n in rows}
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
