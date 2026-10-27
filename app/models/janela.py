from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base

# classification targets used in research-lab/training.ipynb
TARGETS = ("road_group", "surface_type", "road_condition", "speed_compliance", "traffic_flow")


class Janela(Base):
    __tablename__ = "janelas"

    janela_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    janela_key: Mapped[str] = mapped_column(String, unique=True)
    session_id: Mapped[int] = mapped_column(index=True)
    imei: Mapped[str] = mapped_column(String(20), index=True)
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

    # labels (targets)
    road_group: Mapped[str | None] = mapped_column(String(20), index=True)
    surface_type: Mapped[str | None] = mapped_column(String(20), index=True)
    road_condition: Mapped[str | None] = mapped_column(String(20), index=True)
    speed_compliance: Mapped[str | None] = mapped_column(String(20), index=True)
    traffic_flow: Mapped[str | None] = mapped_column(String(20), index=True)
    anomaly: Mapped[bool | None]
    labels_manuais: Mapped[bool]

    # *_median telemetry columns (priority, lat/lon, speed, io_* ...), keyed by CSV column name
    features: Mapped[dict[str, float | None]] = mapped_column(JSONB)
