from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Regime = Literal["urbano", "estrada", "autoestrada"]
RoadType = Literal["A", "IC", "IP", "EN", "ER", "EM", "CM"]
# classes of the unsupervised clusters (PISO_API / TRAFEGO_API in research-lab/unsupervised_training/prever.py);
# "fair" only exists with K = 3 road condition clusters
RoadCondition = Literal["good", "fair", "poor"]
TrafficFlow = Literal["stopped", "stop_and_go", "slow", "urban_flow", "road_flow", "highway_flow"]
Unknown = Literal["unknown"]  # window without a sequence for that target
# old rule labels (02_sessoes), kept to compare
TrafficFlowRule = Literal["free", "slow", "congested"]


class JanelaFilters(BaseModel):
    """Query filters for /janelas and /sessions. List fields accept repeated params, e.g. ?road_ref=A1&road_ref=A13."""

    session_id: int | None = None
    vehicle_id: str | None = Field(None, description="veh01, veh02, ...")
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

    # model predictions (raw, whatever the confidence)
    road_condition_pred: list[RoadCondition | Unknown] | None = None
    traffic_flow_pred: list[TrafficFlow | Unknown] | None = None

    # old rule labels (02_sessoes), to compare
    road_condition: list[RoadCondition] | None = None
    traffic_flow: list[TrafficFlowRule] | None = None
    anomaly: bool | None = None


class JanelaListParams(JanelaFilters):
    limit: int = Field(50, ge=1, le=1000)
    offset: int = Field(0, ge=0)


class JanelaLabels(BaseModel):
    road_condition_label: str | None
    traffic_flow_label: str | None
    anomaly_label: bool | None


class JanelaPredictions(BaseModel):
    road_condition_pred: str
    road_condition_conf: float
    traffic_flow_pred: str
    traffic_flow_conf: float


class JanelaSummary(JanelaLabels, JanelaPredictions):
    model_config = ConfigDict(from_attributes=True)

    janela_key: str
    session_id: int
    vehicle_id: str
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


class Segment(JanelaSummary):
    """A window as a piece of its session's drive: the summary plus the GPS path to draw it."""

    trajeto: list[list[float]] = Field(description="[[lat, lon], ...] in driving order")


class JanelaDetail(Segment):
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
    labels_manuais: int
    road_condition_modelo: str
    road_condition_cluster: int | None
    traffic_flow_modelo: str
    traffic_flow_cluster: int | None
    model_version: str
    processed_utc: datetime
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


class SessionSummary(BaseModel):
    session_id: int
    vehicle_id: str
    inicio: datetime
    fim: datetime
    janelas: int
    total_dist_m: float
    avg_speed_kmh: float | None


class SessionPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[SessionSummary]


class SessionDetail(SessionSummary):
    conf_min: float = Field(description="Below this confidence the front end shows a prediction as unknown (R5)")
    model_version: str
    segments: list[Segment]
