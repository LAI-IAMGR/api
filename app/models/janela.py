from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

# what the pipeline writes when it cannot classify a window (its segment was driven in too few sessions)
UNKNOWN_CLASS = "unknown"


class Janela(Base):
    """One window (one pass of a vehicle over a stretch of road), a row of
    research-lab/shared/datasets/previsoes/previsoes_nao_supervisionado.csv (`python pipeline.py predict`)."""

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

    # road context (OpenStreetMap match); /roads groups the windows by road_ref
    road_ref: Mapped[str | None] = mapped_column(index=True)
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

    # unsupervised predictions, decided per ROAD and not per trip: every pass over the same 200 m segment gets the
    # same road_condition (the segment's road profile, from all the sessions that drove it), and every pass over
    # the same segment at the same time slot gets the same traffic_flow (the road's usual traffic then).
    # "unknown" with conf 0 when the segment was driven in too few sessions; below CONF_MIN the API counts a
    # prediction as unknown too. _modelo names the model, _cluster is this pass's K-means cluster.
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

    # the 200 m segment (osm_way:index) most of the window's points are on: the unit of the road profile
    road_segment_id: Mapped[str | None] = mapped_column(index=True)
    # how many sessions the segment's road profile used, and what THIS pass alone was classified as; comparing the
    # two classes says how much the sessions on a road agree before the profile makes them equal
    road_condition_sessions: Mapped[int]
    road_condition_window_pred: Mapped[str] = mapped_column(String(20))
    # which time detail the traffic pattern used (segment_id+day_type+hour, segment_id+hour or segment_id), its
    # sessions, and this trip's own traffic class
    traffic_flow_pattern_level: Mapped[str | None]
    traffic_flow_sessions: Mapped[int]
    traffic_flow_window_pred: Mapped[str] = mapped_column(String(20))

    # *_median telemetry columns (priority, lat/lon, speed, io_* ...), keyed by CSV column name
    features: Mapped[dict[str, float | None]] = mapped_column(JSONB)
    # GPS points of the window in order, [[lat, lon], ...]; ends on the next window's first point
    trajeto: Mapped[list[list[float]]] = mapped_column(JSONB)
