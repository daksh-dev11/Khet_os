from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

SCHEMA_VERSION = "1.0.0"
INDIA_LAT_RANGE = (6.5, 37.5)
INDIA_LNG_RANGE = (68.0, 97.5)


class KhetModel(BaseModel):
    model_config = ConfigDict(extra="forbid", use_enum_values=True, str_strip_whitespace=True)

    def dump(self, **kw: Any) -> dict[str, Any]:
        return self.model_dump(mode="json", **kw)


class Locale(StrEnum):
    EN = "en"
    HI = "hi"

class GateId(StrEnum):
    G1 = "G1"; G2 = "G2"; G3 = "G3"; G4 = "G4"; G5 = "G5"; G6 = "G6"
class GateStatus(StrEnum):
    LOCKED = "locked"; ACTIVE = "active"; AWAITING_HITL = "awaiting_hitl"; PASSED = "passed"; REJECTED = "rejected"; INVALIDATED = "invalidated"
class VerificationMode(StrEnum):
    ON_SITE = "on_site"; REMOTE_ATTESTED = "remote_attested"; PRESET_ATTESTED = "preset_attested"; ELECTRICIAN_SIGNED = "electrician_signed"
class CropId(StrEnum):
    ONION = "onion"; WHEAT = "wheat"; TOMATO = "tomato"; CHILLI = "chilli"; MAIZE = "maize"
class GrowthStage(StrEnum):
    INITIAL = "initial"; DEVELOPMENT = "development"; MID = "mid"; LATE = "late"
class IrrigationMethod(StrEnum):
    DRIP = "drip"; SPRINKLER = "sprinkler"
class WaterSource(StrEnum):
    BOREWELL = "borewell"; OPEN_WELL = "open_well"; CANAL = "canal"; FARM_POND = "farm_pond"; RIVER_STREAM = "river_stream"
class PowerSource(StrEnum):
    THREE_PHASE = "three_phase"; SINGLE_PHASE = "single_phase"; DIESEL = "diesel"; SOLAR_STANDALONE = "solar_standalone"
class PipeMaterial(StrEnum):
    PVC = "pvc"; HDPE = "hdpe"; GI = "gi"; UNKNOWN = "unknown"
class PumpType(StrEnum):
    ELECTRIC_3PHASE = "electric_3phase"; ELECTRIC_1PHASE = "electric_1phase"; DIESEL = "diesel"; SOLAR = "solar"; NONE = "none"
class StarterType(StrEnum):
    DOL = "dol"; STAR_DELTA = "star_delta"; VFD = "vfd"; NONE = "none"; UNKNOWN = "unknown"
class ReuseStatus(StrEnum):
    REUSE_AS_IS = "reuse_as_is"; REUSE_WITH_ADAPTER = "reuse_with_adapter"; REPLACE = "replace"; ABSENT = "absent"
class SoilMode(StrEnum):
    SHC_CARD = "shc_card"; DISTRICT_BASELINE = "district_baseline"
class SampleStatus(StrEnum):
    NOT_COLLECTED = "not_collected"; COLLECTED = "collected"; SUBMITTED_TO_KVK = "submitted_to_kvk"
class SoilConfidence(StrEnum):
    VERIFIED = "verified"; PROVISIONAL = "provisional"
class Rating3(StrEnum):
    LOW = "low"; MEDIUM = "medium"; HIGH = "high"
class PhClass(StrEnum):
    ACIDIC = "acidic"; ACCEPTABLE = "acceptable"; ALKALINE = "alkaline"
class EcClass(StrEnum):
    NORMAL = "normal"; MARGINAL = "marginal"; HIGH = "high"
class SoilAdvisoryFlag(StrEnum):
    HIGH_EC_FOR_CROP = "HIGH_EC_FOR_CROP"; ALKALINE_FLUSHING_ADVISED = "ALKALINE_FLUSHING_ADVISED"; STALE_SHC = "STALE_SHC"; LOW_OC_MULCH_ADVISED = "LOW_OC_MULCH_ADVISED"
class WeatherSource(StrEnum):
    OPEN_METEO = "open_meteo"; CACHE = "cache"; CLIMATOLOGY_FALLBACK = "climatology_fallback"
class AreaSource(StrEnum):
    PYPROJ_GEOD = "pyproj_geod"; TURF_OFFLINE_PREVIEW = "turf_offline_preview"
class BighaBasis(StrEnum):
    STATE_STANDARD = "state_standard"; FALLBACK_STANDARD = "fallback_standard"; FARMER_OVERRIDE = "farmer_override"
class CoordPrecision(StrEnum):
    EXACT = "exact"; DISTRICT_HQ = "district_hq"
class SmartphoneComfort(StrEnum):
    LOW = "low"; MEDIUM = "medium"; HIGH = "high"
class NetworkType(StrEnum):
    NONE = "none"; G2 = "2g"; G3 = "3g"; G4 = "4g"
class BudgetBand(StrEnum):
    CONSTRAINED = "constrained"; STANDARD = "standard"; COMFORTABLE = "comfortable"
class UiMode(StrEnum):
    GUIDED = "guided"; STANDARD = "standard"
class VelocityClass(StrEnum):
    OK = "ok"; HIGH = "high"; EXCESSIVE = "excessive"
class FrictionClass(StrEnum):
    OK = "ok"; MARGINAL = "marginal"; HIGH = "high"
class WaterSufficiency(StrEnum):
    SUFFICIENT = "sufficient"; DEFICIT = "deficit"
class DeficitResolution(StrEnum):
    REDUCE_AREA = "reduce_area"; ADD_STORAGE = "add_storage"; ADD_SECOND_SOURCE = "add_second_source"; ACCEPT_DEFICIT_IRRIGATION = "accept_deficit_irrigation"
class PriceBasis(StrEnum):
    DEALER_QUOTE = "dealer_quote"; CATALOG_ESTIMATE = "catalog_estimate"
class SchemeMode(StrEnum):
    PMKSY = "pmksy"; INFORMATIONAL = "informational"
class KusumComponent(StrEnum):
    B = "B"; C = "C"
class PlanStatus(StrEnum):
    COMPILED = "compiled"; COMMISSIONED = "commissioned"
class PlanConfidence(StrEnum):
    NORMAL = "normal"; REDUCED = "reduced"
class BomUnit(StrEnum):
    M = "m"; PCS = "pcs"; SET = "set"; LOT = "lot"; L = "l"
class ScheduleOwner(StrEnum):
    FARMER = "farmer"; MANDI_AND_FARMER = "mandi_and_farmer"; ELECTRICIAN = "electrician"; FARMER_AND_ELECTRICIAN = "farmer_and_electrician"
class ProfileBasis(StrEnum):
    ELECTRIC = "electric"; EQUIVALENT_ELECTRIC_DEMO = "equivalent_electric_demo"
class CopilotSource(StrEnum):
    LLM = "llm"; FALLBACK = "fallback"

StateCode = Annotated[str, StringConstraints(pattern=r"^[A-Z]{2}$")]
DistrictCode = Annotated[str, StringConstraints(pattern=r"^(?:[A-Z]{2}_[A-Z0-9_]+|STATE_[A-Z]{2})$")]
UtcTimestamp = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")]
LocalClock = Annotated[str, StringConstraints(pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")]
Sha256Str = Annotated[str, StringConstraints(pattern=r"^sha256:[0-9a-f]{64}$")]
ZoneId = Annotated[str, StringConstraints(pattern=r"^Z[1-9]\d?$")]
ValveId = Annotated[str, StringConstraints(pattern=r"^V[1-9]\d?$")]
Position = Annotated[list[float], Field(min_length=2, max_length=2)]
PipeDiameter = Literal[32, 40, 50, 63, 75, 90, 110]
ContainerLitres = Literal[10, 15, 20, 30, 40, 60, 100, 200]
PlannedPumpType = Literal["electric_3phase", "electric_1phase", "diesel", "solar"]
ZoneFlag = Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]+$")]


class BilingualText(KhetModel):
    en: str
    hi: str


class LatLng(KhetModel):
    lat: Annotated[float, Field(ge=-90, le=90)]
    lng: Annotated[float, Field(ge=-180, le=180)]


class IndiaPin(LatLng):
    accuracy_m: Annotated[float, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def _inside_india_bbox(self) -> "IndiaPin":
        if not (INDIA_LAT_RANGE[0] <= self.lat <= INDIA_LAT_RANGE[1] and INDIA_LNG_RANGE[0] <= self.lng <= INDIA_LNG_RANGE[1]):
            raise ValueError("PLOT_OUTSIDE_INDIA")
        return self


def _check_ring(ring: list[list[float]]) -> None:
    for lng, lat in ring:
        if not (-180 <= lng <= 180 and -90 <= lat <= 90):
            raise ValueError("PLOT_OUTSIDE_INDIA")
    if ring[0] != ring[-1]:
        raise ValueError("PLOT_POLYGON_NOT_CLOSED")


class GeoPolygon(KhetModel):
    type: Literal["Polygon"] = "Polygon"
    coordinates: Annotated[list[Annotated[list[Position], Field(min_length=4)]], Field(min_length=1)]

    @field_validator("coordinates")
    @classmethod
    def _rings_closed(cls, v: list[list[list[float]]]) -> list[list[list[float]]]:
        for ring in v:
            _check_ring(ring)
        return v


class PlotPolygon(GeoPolygon):
    coordinates: Annotated[list[list[Position]], Field(min_length=1, max_length=1)]

    @field_validator("coordinates")
    @classmethod
    def _ring_cap(cls, v: list[list[list[float]]]) -> list[list[list[float]]]:
        if len(v[0]) < 4:
            raise ValueError("PLOT_POLYGON_TOO_FEW_POINTS")
        if len(v[0]) > 51:
            raise ValueError("PLOT_POLYGON_TOO_MANY_POINTS")
        return v


class GeoMultiPolygon(KhetModel):
    type: Literal["MultiPolygon"] = "MultiPolygon"
    coordinates: list[list[list[Position]]]


ZonePolygon = Annotated[GeoPolygon | GeoMultiPolygon, Field(discriminator="type")]


class GateState(KhetModel):
    gate_id: GateId
    stage: Annotated[int, Field(ge=1, le=6)]
    status: GateStatus
    verification_mode: VerificationMode | None = None
    checks: dict[str, bool] = Field(default_factory=dict)
    evidence: dict[str, Any] = Field(default_factory=dict)
    input_hash: str | None = None
    verified_at: UtcTimestamp | None = None
    rejected_reason: str | None = None

    @model_validator(mode="after")
    def _stage_matches_gate(self) -> "GateState":
        if str(self.gate_id) != f"G{self.stage}":
            raise ValueError("GATE_ID_STAGE_MISMATCH")
        return self


class ErrorBody(KhetModel):
    code: str
    message_en: str
    message_hi: str
    field: str | None = None
    retryable: bool = False
    details: dict[str, Any] | None = None


class ErrorEnvelope(KhetModel):
    error: ErrorBody


class EmptyData(KhetModel):
    pass


DataT = TypeVar("DataT")


class ResponseEnvelope(KhetModel, Generic[DataT]):
    data: DataT
    gates: dict[str, GateState]
    stage_updated_at: dict[str, UtcTimestamp]
    server_time: UtcTimestamp


class HealthResponse(KhetModel):
    status: Literal["ok"] = "ok"
    data_version: str
    schema_version: str = SCHEMA_VERSION
    server_time: UtcTimestamp


class PresetFile(BaseModel):
    model_config = ConfigDict(extra="allow")
    preset_id: str
    label_en: str
    label_hi: str
    locale: Locale
    plot: dict[str, Any]
    crop: dict[str, Any]
    soil: dict[str, Any]
    resources: dict[str, Any]
    hydraulics: dict[str, Any]
    subsidy: dict[str, Any]
