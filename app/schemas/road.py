"""Response shapes of /roads. A road is a named road (road_ref, e.g. A13, IC2, EN103) and everything about it is
measured over its classified passes: windows on it whose 200 m segment has a road condition (not unknown, and at
least CONF_MIN confident). The road condition is decided per 200 m segment, so a road reports how its segments
split between the classes rather than one class.

Class names are plain strings, so a class the pipeline adds later reaches the front end without an API change:
road condition good / fair / poor; traffic flow stopped / stop_and_go / slow / urban_flow / road_flow /
highway_flow; unknown for a pass the model could not classify."""

from datetime import datetime

from pydantic import BaseModel, Field


class PageParams(BaseModel):
    """Which page of a road's sessions to return."""

    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class RoadSummary(BaseModel):
    """One road of the roads list."""

    road_ref: str = Field(description="e.g. A13, IC2, EN103")
    road_type: str | None = Field(description="The ref's prefix: A (autoestrada), IC, IP, EN, ER, EM, CM")
    segment_count: int = Field(description="Classified 200 m segments")
    session_count: int
    vehicle_count: int
    pass_count: int = Field(description="Windows (one vehicle passing one stretch) on classified segments")
    road_condition: dict[str, float] = Field(
        description="Share of the classified segments in each class; segments are ~200 m, so about the share of "
                    "the road's length")
    main_road_condition: str = Field(description="The class most of the road's segments have")
    median_speed_kmh: float | None
    last_seen: datetime = Field(description="End of the latest classified pass")


class Spread(BaseModel):
    """How one measure spreads over the road's passes: the median and the middle half (p25 to p75)."""

    p25: float | None
    median: float | None
    p75: float | None


class Speed(Spread):
    """Average speed of each pass over the road, against the posted limit."""

    p85: float | None = Field(description="Operating speed: 85% of the passes are slower, the usual measure in "
                                          "traffic engineering")
    limit_kmh: float | None = Field(description="Median posted speed limit")
    time_over_limit_share: float | None = Field(description="Share of the driving time above the limit")


class RoadConditionProfile(BaseModel):
    """How the road splits between road condition classes, and how far the sessions agree on it."""

    classes: dict[str, float] = Field(description="Share of the classified segments in each class")
    median_confidence: float
    pass_agreement: float | None = Field(
        description="Share of the passes whose own class (that pass alone) is the class of their segment: how much "
                    "the sessions agree before the road profile makes them equal")
    median_roughness_by_class: dict[str, float | None] = Field(
        description="Median roughness index of the passes on the segments of each class; poor above good means "
                    "the classes follow what the rules measure")


class TrafficHour(BaseModel):
    """The road's traffic classes at one hour of the day (Lisbon time)."""

    hour: int
    pass_count: int
    classes: dict[str, float] = Field(description="Share of the hour's passes in each traffic class")


class SegmentProfile(BaseModel):
    """One classified 200 m segment of the road: its road profile and where it is, to draw it on a map."""

    segment_id: str = Field(description="osm_way:index")
    osm_name: str | None
    road_condition: str
    road_condition_conf: float
    profile_sessions: int = Field(description="Sessions the segment's road profile was decided from")
    traffic_flow: str = Field(description="The segment's most common traffic class")
    latitude: float
    longitude: float


class RoadSession(BaseModel):
    """One session (drive) on the road: its passes over the road's classified segments."""

    session_id: int
    vehicle_id: str
    inicio: datetime = Field(description="Start of its first pass on the road")
    fim: datetime = Field(description="End of its last pass on the road")
    pass_count: int
    dist_m: float
    median_speed_kmh: float | None
    own_road_condition: str = Field(description="The most common class of its passes on their own, before the "
                                                "road profile; unknown when none could be classified alone")
    agreement: float | None = Field(description="Share of its passes whose own class is their segment's class")
    traffic_flow: str = Field(description="Its most common traffic class on the road")


class RoadSessionPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[RoadSession] = Field(description="Newest first")


class RoadDetail(RoadSummary):
    """The road's profile, its segments, and one page of the sessions that drove it."""

    street_names: list[str] = Field(description="OSM street names along the road, the most driven first")
    osm_highway: str | None = Field(description="The road's most common OSM highway class")
    first_seen: datetime
    model_version: str
    road_condition_profile: RoadConditionProfile
    traffic_flow: dict[str, float] = Field(description="Share of the passes in each traffic class")
    traffic_by_hour: list[TrafficHour] = Field(description="Only the hours with passes")
    speed_kmh: Speed
    roughness: Spread = Field(description="Roughness index of the passes (from the old rules; higher is rougher)")
    segments: list[SegmentProfile]
    sessions: RoadSessionPage
