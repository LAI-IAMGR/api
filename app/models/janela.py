from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

# targets of the unsupervised models (research-lab/unsupervised_training): each has a prediction (the cluster's
# class) and the old rule label from 02_sessoes, kept only to compare
TARGETS = ("road_condition", "traffic_flow")


class Janela(Base):
    """One row of research-lab/shared/datasets/previsoes/previsoes_nao_supervisionado.csv
    (written by research-lab/unsupervised_training/prever.py)."""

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

    # old labels from the 02_sessoes rules (or manual ones): only a reference, the predictions are the truth
    road_condition_label: Mapped[str | None] = mapped_column(String(20), index=True)
    traffic_flow_label: Mapped[str | None] = mapped_column(String(20), index=True)
    anomaly_label: Mapped[bool | None]
    labels_manuais: Mapped[int]  # how many targets have a manual label

    # unsupervised predictions (TS2Vec + K-means): the class of the window's cluster and its calibrated 0-1
    # confidence ("unknown" with conf 0 when the window has no sequence; the front end shows "unknown" below
    # conf_min), the model, and the K-means cluster number (several clusters can share one class)
    road_condition_pred: Mapped[str] = mapped_column(String(20), index=True)
    road_condition_conf: Mapped[float] = mapped_column(Float)
    road_condition_modelo: Mapped[str]
    road_condition_cluster: Mapped[int | None]
    traffic_flow_pred: Mapped[str] = mapped_column(String(20), index=True)
    traffic_flow_conf: Mapped[float] = mapped_column(Float)
    traffic_flow_modelo: Mapped[str]
    traffic_flow_cluster: Mapped[int | None]
    model_version: Mapped[str]
    processed_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    # *_median telemetry columns (priority, lat/lon, speed, io_* ...), keyed by CSV column name
    features: Mapped[dict[str, float | None]] = mapped_column(JSONB)
    # GPS points of the window in order, [[lat, lon], ...]; ends on the next window's first point
    trajeto: Mapped[list[list[float]]] = mapped_column(JSONB)
