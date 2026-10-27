from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Regime = Literal["urbano", "estrada", "autoestrada"]
RoadType = Literal["A", "IC", "IP", "EN", "ER", "EM", "CM"]


class JanelaFilters(BaseModel):
    """Query filters for /janelas. List fields accept repeated params, e.g. ?road_ref=A1&road_ref=A13."""

    session_id: int | None = None
    imei: str | None = None
    regime: list[Regime] | None = None

    # road
    road_ref: list[str] | None = Field(None, description="Exact road refs, e.g. A1, IC2, EN101")
    road_type: list[RoadType] | None = Field(None, description="Road ref prefix: A (autoestrada), IC, IP, EN, ER, EM, CM")
    has_road_ref: bool | None = None
    osm_highway: list[str] | None = Field(None, description="OSM highway class, e.g. motorway, trunk, primary")
    osm_name: str | None = Field(None, description="Case-insensitive substring of the street name")

    # time
    inicio_from: datetime | None = None
    inicio_to: datetime | None = None

    # metrics
    min_avg_speed_kmh: float | None = None
    max_avg_speed_kmh: float | None = None
    min_roughness: float | None = None
    max_roughness: float | None = None
    completa: bool | None = None

    # labels
    road_group: list[Literal["local", "arterial", "highway"]] | None = None
    surface_type: list[Literal["paved", "cobblestone", "unpaved"]] | None = None
    road_condition: list[Literal["good", "fair", "poor"]] | None = None
    speed_compliance: list[Literal["within", "over", "far_over"]] | None = None
    traffic_flow: list[Literal["free", "slow", "congested"]] | None = None
    anomaly: bool | None = None


class JanelaListParams(JanelaFilters):
    limit: int = Field(50, ge=1, le=1000)
    offset: int = Field(0, ge=0)


class JanelaLabels(BaseModel):
    road_group: str | None
    surface_type: str | None
    road_condition: str | None
    speed_compliance: str | None
    traffic_flow: str | None
    anomaly: bool | None


class JanelaSummary(JanelaLabels):
    model_config = ConfigDict(from_attributes=True)

    janela_id: int
    janela_key: str
    session_id: int
    imei: str
    regime: str
    inicio: datetime
    fim: datetime
    pontos: int
    dist_m: float
    duracao_s: float
    completa: bool
    road_ref: str | None
    osm_name: str | None
    osm_highway: str | None
    speed_limit_kmh: int | None
    avg_speed_kmh: float | None
    roughness_index: float | None


class JanelaDetail(JanelaSummary):
    alvo_m: int
    osm_way: int | None
    osm_refs: str | None
    osm_surface: str | None
    osm_maxspeed: str | None
    osm_match_frac: float
    speed_limit_source: str | None
    over_limit_frac: float | None
    far_over_frac: float | None
    crash_events: int
    harsh_events: int
    labels_manuais: bool
    features: dict[str, float | None]


class JanelaPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[JanelaSummary]


class RoadSummary(BaseModel):
    road_ref: str | None
    road_type: str | None
    janelas: int
    sessions: int
    total_dist_m: float
    avg_speed_kmh: float | None
