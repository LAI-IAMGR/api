from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

# classification targets of research-lab/notebooks/02_sessoes.ipynb (rules / OSM / manual labels)
TARGETS = ("road_group", "surface_type", "road_condition", "speed_compliance", "traffic_flow")
# targets with a model in research-lab/prever.py (MODELOS); speed_compliance and traffic_flow stay rules
PREDICTED = ("road_group", "surface_type", "road_condition")


class Janela(Base):
    """One row of research-lab/datasets/previsoes/previsoes.csv."""

    __tablename__ = "janelas"

    # imei_firstTimestamp: stable across pipeline runs, unlike the row number janela_id
    janela_key: Mapped[str] = mapped_column(String, primary_key=True)
    session_id: Mapped[int] = mapped_column(index=True)
    vehicle_id: Mapped[str] = mapped_column(String(20), index=True)
    regime: Mapped[str] = mapped_column(String(20), index=True)
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    fim: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    pontos: Mapped[int]
    dist_m: Mapped[float] = mapped_column(Float)
    alvo_m: Mapped[int]
    duracao_s: Mapped[float] = mapped_column(Float)
    completa: Mapped[bool]

    # road context (OpenStreetMap match)
    road_ref: Mapped[str | None]
    osm_way: Mapped[int | None] = mapped_column(BigInteger)
    osm_highway: Mapped[str | None]
    osm_refs: Mapped[str | None]
    osm_name: Mapped[str | None]
    osm_surface: Mapped[str | None]
    osm_maxspeed: Mapped[str | None]
    osm_match_frac: Mapped[float] = mapped_column(Float)
    speed_limit_kmh: Mapped[int | None]
    speed_limit_source: Mapped[str | None]

    # derived metrics
    over_limit_frac: Mapped[float | None] = mapped_column(Float)
    far_over_frac: Mapped[float | None] = mapped_column(Float)
    avg_speed_kmh: Mapped[float | None] = mapped_column(Float)
    roughness_index: Mapped[float | None] = mapped_column(Float)
    crash_events: Mapped[int]
    harsh_events: Mapped[int]

    # labels from the rules / OSM, or the manual ones
    road_group_label: Mapped[str | None] = mapped_column(String(20), index=True)
    surface_type_label: Mapped[str | None] = mapped_column(String(20), index=True)
    road_condition_label: Mapped[str | None] = mapped_column(String(20), index=True)
    speed_compliance_label: Mapped[str | None] = mapped_column(String(20), index=True)
    traffic_flow_label: Mapped[str | None] = mapped_column(String(20), index=True)
    anomaly_label: Mapped[bool | None]
    labels_manuais: Mapped[int]  # how many targets have a manual label

    # model predictions: raw class and its 0-1 confidence (the front end shows "unknown" below conf_min)
    road_group_pred: Mapped[str] = mapped_column(String(20), index=True)
    road_group_conf: Mapped[float] = mapped_column(Float)
    road_group_modelo: Mapped[str]
    surface_type_pred: Mapped[str] = mapped_column(String(20), index=True)
    surface_type_conf: Mapped[float] = mapped_column(Float)
    surface_type_modelo: Mapped[str]
    road_condition_pred: Mapped[str] = mapped_column(String(20), index=True)
    road_condition_conf: Mapped[float] = mapped_column(Float)
    road_condition_modelo: Mapped[str]
    model_version: Mapped[str]
    processed_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # *_median telemetry columns (priority, lat/lon, speed, io_* ...), keyed by CSV column name
    features: Mapped[dict[str, float | None]] = mapped_column(JSONB)
    # GPS points of the window in order, [[lat, lon], ...]; ends on the next window's first point
    trajeto: Mapped[list[list[float]]] = mapped_column(JSONB)
