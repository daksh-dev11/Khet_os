# 03_BACKEND_CONTRACT.md

| Field | Value |
| :--- | :--- |
| Product | Khet-OS, a retrofit-first irrigation planning OS for Indian smallholders |
| Document | 03, Backend Contract: Pydantic models, seed data, repo guardrails, Copilot execution order |
| Version / Date | 1.0.0 / 2026-12-03 |
| Depends on | 01_PRD_AND_DOMAIN_SPEC.md v1.0.0 and 02_SYSTEM_ARCHITECTURE.md v1.0.0. Their field names are binding. This file cites them only by section ID (§, or "02 §"). |
| Audience | One solo developer plus GitHub Copilot Agents |
| Status | Baseline. Files 04+ and all code MUST NOT rename anything defined in Files 01–03. |

## 0. Orientation

### 0.1 Reconciliations with Files 01 and 02 (binding, additive, no renames)

| ID | Resolution |
| :--- | :--- |
| R12 | `SessionTx` lives in `app/models/session.py`. `db.py` imports it at module top. The lazy imports inside `PgStore.locked` and `MemoryStore.locked` (02 §2.5.2) are replaced by that top-level import. Import graph: `errors` and `models.common` import nothing from `app`. `models.session` imports `errors` and `models.common`. `db` imports `models.session`. No cycles. |
| R13 | Design ET0 seed. The preset field `hydraulics.design_et0_mm_day_seed` is accepted by `HydraulicsRequest` and stored. When it is present and `session.preset_id` is set, `design_et0_mm_day` equals the seed. Otherwise the §6.4.2 formula applies. This keeps the §7 goldens reproducible while live weather varies. |
| R14 | Simulator profile storage. `POST /v1/plan/compile` also writes the full `plan.simulator_profile`, so the Co-Pilot summary (02 §4.3.1) works without a second call. The compile response omits the profile series (payload < 15 KB). The client fetches the series from `POST /v1/simulator/profile`. |
| R15 | Unit enum gains `l`. `TNK-STOR-1000L` is priced per litre (02 §2.4.2). `unit` ∈ `m`, `pcs`, `set`, `lot`, `l`. |
| R16 | 422 code mapping. Pydantic-level failures (R10 "malformed or out of range") return HTTP 422. The error code is taken from a `ValueError("<UPPER_SNAKE_CODE>")` raised inside a validator, else from `FIELD_CODES` in `errors.py` (last loc segment), else `REQUEST_VALIDATION_FAILED`. New additive codes: `PLOT_POLYGON_TOO_MANY_POINTS`, `AUDIT_FIELD_REQUIRED`, `HYD_PUMP_HP_INVALID`, `GATE_CHECKS_UNKNOWN`, `GATE_EVIDENCE_INVALID`, `REQUEST_VALIDATION_FAILED`. |
| R17 | Rejected stage responses. On a domain block (`EngineResult.validation_ok = False`), the engine returns `sections = {}` unless every section of that stage was fully computed. The response data is then `{}` (model `EmptyData`) and the reason is in `gates.Gn.rejected_reason`. The UI shows the text from i18n key `code.<CODE>` (§2.4). |
| R18 | `PLAN_NOT_COMPILED`. `POST /v1/simulator/profile` returns 409 `PLAN_NOT_COMPILED` if `session.plan.zones` is missing. |
| R19 | `server_time` in the R5 envelope equals `session.updated_at`, which `SessionTx.touch` sets from `Clock.now_iso()`. `build_envelope(tx, sections)` therefore keeps the two-argument signature used in 02 §2.3.4. |
| R20 | Seed KVK honesty. In the seed directory, `phone` and `host_institution` are `null` and every `coord_precision` is `district_hq`. They are filled by the data owner from the ICAR KVK portal before release. The UI already handles `KVK_PHONE_MISSING` and `KVK_COORD_APPROXIMATE`. |

### 0.2 Endpoint to model map (the 12 endpoints of 02 §2.2)

| # | Endpoint | Request model | Response data model (inside R5 envelope unless noted) |
| :--- | :--- | :--- | :--- |
| 1 | `GET /v1/health` | none | `HealthResponse` (no envelope) |
| 2 | `GET /v1/presets/{preset_id}` | none | `PresetFile` (no envelope) |
| 3 | `POST /v1/plot/analyze` | `PlotAnalyzeRequest` | `Stage1Data` |
| 4 | `POST /v1/kvk/nearest` | `KvkNearestRequest` | `KvkNearestData` |
| 5 | `POST /v1/soil/classify` | `SoilClassifyRequest` | `SoilClassifyData` |
| 6 | `POST /v1/audit/retrofit` | `AuditRetrofitRequest` | `AuditRetrofitData` |
| 7 | `POST /v1/hydraulics/check` | `HydraulicsRequest` | `HydraulicsData` |
| 8 | `POST /v1/subsidy/match` | `SubsidyMatchRequest` | `SubsidyMatchData` |
| 9 | `POST /v1/plan/compile` | `PlanCompileRequest` | `PlanCompileData` |
| 10 | `POST /v1/simulator/profile` | `SimulatorProfileRequest` | `SimulatorProfileData` |
| 11 | `POST /v1/copilot/ask` | `CopilotAsk` | `CopilotAnswer` (no envelope) |
| 12 | `POST /v1/gates/{gate_id}/submit` | `GateSubmitRequest` | `GateSubmitData` |

Every stage data model may also be `EmptyData` (R17). Aliases such as `Stage1Response = ResponseEnvelope[Stage1Data | EmptyData]` are defined in each stage file.

## 1. backend/app/ Python contracts

### 1.1 backend/app/errors.py

```python
from __future__ import annotations

import re
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_CODE_IN_MSG = re.compile(r"\b([A-Z][A-Z0-9]+(?:_[A-Z0-9]+)+)\b")

FIELD_CODES: dict[str, str] = {
    "n_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "p_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "k_kg_ha": "SOIL_VALUE_OUT_OF_RANGE",
    "ph": "SOIL_VALUE_OUT_OF_RANGE",
    "ec_ds_m": "SOIL_VALUE_OUT_OF_RANGE",
    "oc_pct": "SOIL_VALUE_OUT_OF_RANGE",
    "budget_inr": "AUDIT_BUDGET_ZERO",
    "diameter_mm": "AUDIT_PIPE_DIAMETER_NONSTANDARD",
    "pipe_diameter_mm": "AUDIT_PIPE_DIAMETER_NONSTANDARD",
    "power_hours_per_day": "HYD_POWER_HOURS_INVALID",
}


class KhetError(Exception):
    """Raised anywhere; rendered as the 01 §4 error envelope (plus optional `details`, 02 R5)."""

    def __init__(
        self,
        status: int,
        code: str,
        message_en: str,
        message_hi: str,
        field: str | None = None,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.message_en = message_en
        self.message_hi = message_hi
        self.field = field
        self.retryable = retryable
        self.details = details

    def body(self) -> dict[str, Any]:
        err: dict[str, Any] = {
            "code": self.code,
            "message_en": self.message_en,
            "message_hi": self.message_hi,
            "field": self.field,
            "retryable": self.retryable,
        }
        if self.details is not None:
            err["details"] = self.details
        return {"error": err}


def error_response(
    status: int,
    code: str,
    message_en: str,
    message_hi: str,
    field: str | None = None,
    retryable: bool = False,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=KhetError(status, code, message_en, message_hi, field, retryable, details).body(),
    )


async def khet_error_handler(_: Request, exc: KhetError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content=exc.body())


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    errs = exc.errors()
    first = errs[0] if errs else {"loc": (), "msg": ""}
    loc = [str(p) for p in first["loc"] if p not in ("body", "query", "path", "header")]
    field = ".".join(loc) or None
    match = _CODE_IN_MSG.search(str(first.get("msg", "")))
    code = match.group(1) if match else FIELD_CODES.get(loc[-1] if loc else "", "REQUEST_VALIDATION_FAILED")
    return error_response(
        422,
        code,
        "One or more fields are invalid. Check the highlighted value.",
        "एक या अधिक जानकारी गलत है। चिह्नित मान जाँचें।",
        field=field,
        retryable=False,
        details={"error_count": len(errs)},
    )
```

Registration in `main.py`: `app.add_exception_handler(KhetError, khet_error_handler)` and `app.add_exception_handler(RequestValidationError, validation_error_handler)`.

### 1.2 backend/app/models/common.py

```python
from __future__ import annotations

import datetime as dt
from enum import StrEnum
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

SCHEMA_VERSION = "1.0.0"
INDIA_LAT_RANGE = (6.5, 37.5)
INDIA_LNG_RANGE = (68.0, 97.5)


class KhetModel(BaseModel):
    """Base for every request and section model. Enums serialise as plain snake_case strings."""

    model_config = ConfigDict(extra="forbid", use_enum_values=True, str_strip_whitespace=True)

    def dump(self, **kw: Any) -> dict[str, Any]:
        return self.model_dump(mode="json", **kw)


# ---------------------------------------------------------------- enums (File 01 §0 naming rules)
class Locale(StrEnum): EN = "en"; HI = "hi"
class GateId(StrEnum): G1 = "G1"; G2 = "G2"; G3 = "G3"; G4 = "G4"; G5 = "G5"; G6 = "G6"
class GateStatus(StrEnum): LOCKED = "locked"; ACTIVE = "active"; AWAITING_HITL = "awaiting_hitl"; PASSED = "passed"; REJECTED = "rejected"; INVALIDATED = "invalidated"
class VerificationMode(StrEnum): ON_SITE = "on_site"; REMOTE_ATTESTED = "remote_attested"; PRESET_ATTESTED = "preset_attested"; ELECTRICIAN_SIGNED = "electrician_signed"
class CropId(StrEnum): ONION = "onion"; WHEAT = "wheat"; TOMATO = "tomato"; CHILLI = "chilli"; MAIZE = "maize"
class GrowthStage(StrEnum): INITIAL = "initial"; DEVELOPMENT = "development"; MID = "mid"; LATE = "late"
class IrrigationMethod(StrEnum): DRIP = "drip"; SPRINKLER = "sprinkler"
class WaterSource(StrEnum): BOREWELL = "borewell"; OPEN_WELL = "open_well"; CANAL = "canal"; FARM_POND = "farm_pond"; RIVER_STREAM = "river_stream"
class PowerSource(StrEnum): THREE_PHASE = "three_phase"; SINGLE_PHASE = "single_phase"; DIESEL = "diesel"; SOLAR_STANDALONE = "solar_standalone"
class PipeMaterial(StrEnum): PVC = "pvc"; HDPE = "hdpe"; GI = "gi"; UNKNOWN = "unknown"
class PumpType(StrEnum): ELECTRIC_3PHASE = "electric_3phase"; ELECTRIC_1PHASE = "electric_1phase"; DIESEL = "diesel"; SOLAR = "solar"; NONE = "none"
class StarterType(StrEnum): DOL = "dol"; STAR_DELTA = "star_delta"; VFD = "vfd"; NONE = "none"; UNKNOWN = "unknown"
class ReuseStatus(StrEnum): REUSE_AS_IS = "reuse_as_is"; REUSE_WITH_ADAPTER = "reuse_with_adapter"; REPLACE = "replace"; ABSENT = "absent"
class SoilMode(StrEnum): SHC_CARD = "shc_card"; DISTRICT_BASELINE = "district_baseline"
class SampleStatus(StrEnum): NOT_COLLECTED = "not_collected"; COLLECTED = "collected"; SUBMITTED_TO_KVK = "submitted_to_kvk"
class SoilConfidence(StrEnum): VERIFIED = "verified"; PROVISIONAL = "provisional"
class Rating3(StrEnum): LOW = "low"; MEDIUM = "medium"; HIGH = "high"
class PhClass(StrEnum): ACIDIC = "acidic"; ACCEPTABLE = "acceptable"; ALKALINE = "alkaline"
class EcClass(StrEnum): NORMAL = "normal"; MARGINAL = "marginal"; HIGH = "high"
class SoilAdvisoryFlag(StrEnum): HIGH_EC_FOR_CROP = "HIGH_EC_FOR_CROP"; ALKALINE_FLUSHING_ADVISED = "ALKALINE_FLUSHING_ADVISED"; STALE_SHC = "STALE_SHC"; LOW_OC_MULCH_ADVISED = "LOW_OC_MULCH_ADVISED"
class WeatherSource(StrEnum): OPEN_METEO = "open_meteo"; CACHE = "cache"; CLIMATOLOGY_FALLBACK = "climatology_fallback"
class AreaSource(StrEnum): PYPROJ_GEOD = "pyproj_geod"; TURF_OFFLINE_PREVIEW = "turf_offline_preview"
class BighaBasis(StrEnum): STATE_STANDARD = "state_standard"; FALLBACK_STANDARD = "fallback_standard"; FARMER_OVERRIDE = "farmer_override"
class CoordPrecision(StrEnum): EXACT = "exact"; DISTRICT_HQ = "district_hq"
class SmartphoneComfort(StrEnum): LOW = "low"; MEDIUM = "medium"; HIGH = "high"
class NetworkType(StrEnum): NONE = "none"; G2 = "2g"; G3 = "3g"; G4 = "4g"
class BudgetBand(StrEnum): CONSTRAINED = "constrained"; STANDARD = "standard"; COMFORTABLE = "comfortable"
class UiMode(StrEnum): GUIDED = "guided"; STANDARD = "standard"
class VelocityClass(StrEnum): OK = "ok"; HIGH = "high"; EXCESSIVE = "excessive"
class FrictionClass(StrEnum): OK = "ok"; MARGINAL = "marginal"; HIGH = "high"
class WaterSufficiency(StrEnum): SUFFICIENT = "sufficient"; DEFICIT = "deficit"
class DeficitResolution(StrEnum): REDUCE_AREA = "reduce_area"; ADD_STORAGE = "add_storage"; ADD_SECOND_SOURCE = "add_second_source"; ACCEPT_DEFICIT_IRRIGATION = "accept_deficit_irrigation"
class PriceBasis(StrEnum): DEALER_QUOTE = "dealer_quote"; CATALOG_ESTIMATE = "catalog_estimate"
class SchemeMode(StrEnum): PMKSY = "pmksy"; INFORMATIONAL = "informational"
class KusumComponent(StrEnum): B = "B"; C = "C"
class PlanStatus(StrEnum): COMPILED = "compiled"; COMMISSIONED = "commissioned"
class PlanConfidence(StrEnum): NORMAL = "normal"; REDUCED = "reduced"
class BomUnit(StrEnum): M = "m"; PCS = "pcs"; SET = "set"; LOT = "lot"; L = "l"
class ScheduleOwner(StrEnum): FARMER = "farmer"; MANDI_AND_FARMER = "mandi_and_farmer"; ELECTRICIAN = "electrician"; FARMER_AND_ELECTRICIAN = "farmer_and_electrician"
class ProfileBasis(StrEnum): ELECTRIC = "electric"; EQUIVALENT_ELECTRIC_DEMO = "equivalent_electric_demo"
class CopilotSource(StrEnum): LLM = "llm"; FALLBACK = "fallback"

# ---------------------------------------------------------------- aliases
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


# ---------------------------------------------------------------- coordinates and GeoJSON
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
    """GeoJSON Polygon, [lng, lat] order. Holes allowed (zone output); vertex caps live in PlotPolygon."""

    type: Literal["Polygon"] = "Polygon"
    coordinates: Annotated[list[Annotated[list[Position], Field(min_length=4)]], Field(min_length=1)]

    @field_validator("coordinates")
    @classmethod
    def _rings_closed(cls, v: list[list[list[float]]]) -> list[list[list[float]]]:
        for ring in v:
            _check_ring(ring)
        return v


class PlotPolygon(GeoPolygon):
    """Farmer plot: exactly one ring, 3 to 50 distinct vertices (51 positions including the closing one)."""

    coordinates: Annotated[list[Annotated[list[Position], Field(min_length=4)]], Field(min_length=1, max_length=1)]

    @field_validator("coordinates")
    @classmethod
    def _vertex_cap(cls, v: list[list[list[float]]]) -> list[list[list[float]]]:
        if len(v[0]) > 51:
            raise ValueError("PLOT_POLYGON_TOO_MANY_POINTS")
        return v


class GeoMultiPolygon(KhetModel):
    type: Literal["MultiPolygon"] = "MultiPolygon"
    coordinates: list[list[list[Position]]]


ZonePolygon = Annotated[GeoPolygon | GeoMultiPolygon, Field(discriminator="type")]


# ---------------------------------------------------------------- gate object (File 01 §2.2)
class GateState(KhetModel):
    gate_id: GateId
    stage: Annotated[int, Field(ge=1, le=6)]
    status: GateStatus
    verification_mode: VerificationMode | None = None  # null until first successful submit (02 R9)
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


# ---------------------------------------------------------------- envelopes (File 01 §4, 02 R5)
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
    """`data` of a rejected stage response (R17). Validates only `{}`."""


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
    """Preset JSON (File 01 §7). Loosely typed on purpose: it is replayed through the real endpoints."""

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
```

### 1.3 backend/app/models/session.py

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from pydantic import Field

from app.errors import KhetError
from app.models.common import SCHEMA_VERSION, GateState, KhetModel, Locale, UtcTimestamp

STAGE_SECTIONS: dict[int, tuple[str, ...]] = {
    1: ("plot", "crop", "weather"),
    2: ("kvk", "soil"),
    3: ("resources",),
    4: ("hydraulics",),
    5: ("subsidy",),
    6: ("plan",),
}


class KhetSession(KhetModel):
    """Canonical object (File 01 §4). Sections are plain dicts in storage; typed section models live in stage1..stage6."""

    schema_version: str = SCHEMA_VERSION
    session_id: str
    device_id: str
    locale: Locale = Locale.EN
    preset_id: str | None = None
    created_at: UtcTimestamp
    updated_at: UtcTimestamp
    plot: dict[str, Any] = Field(default_factory=dict)
    crop: dict[str, Any] = Field(default_factory=dict)
    weather: dict[str, Any] = Field(default_factory=dict)
    soil: dict[str, Any] = Field(default_factory=dict)
    kvk: dict[str, Any] = Field(default_factory=dict)
    resources: dict[str, Any] = Field(default_factory=dict)
    hydraulics: dict[str, Any] = Field(default_factory=dict)
    subsidy: dict[str, Any] = Field(default_factory=dict)
    plan: dict[str, Any] = Field(default_factory=dict)
    gates: dict[str, GateState]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _blank_gate(k: int) -> dict[str, Any]:
    return {
        "gate_id": f"G{k}",
        "stage": k,
        "status": "active" if k == 1 else "locked",
        "verification_mode": None,  # 02 R9
        "checks": {},
        "evidence": {},
        "input_hash": None,
        "verified_at": None,
        "rejected_reason": None,
    }


def new_session(
    device_id: str,
    session_id: str,
    locale: str = "en",
    preset_id: str | None = None,
    now_iso: str | None = None,
) -> dict[str, Any]:
    """Builds the 01 §4 skeleton as a plain dict: empty sections, G1 active, G2..G6 locked."""
    now = now_iso or _utc_now_iso()
    return {
        "schema_version": SCHEMA_VERSION,
        "session_id": session_id,
        "device_id": device_id,
        "locale": locale,
        "preset_id": preset_id,
        "created_at": now,
        "updated_at": now,
        "plot": {},
        "crop": {},
        "weather": {},
        "soil": {},
        "kvk": {},
        "resources": {},
        "hydraulics": {},
        "subsidy": {},
        "plan": {},
        "gates": {f"G{k}": _blank_gate(k) for k in range(1, 7)},
    }


@dataclass
class SessionTx:
    """Row-locked working copy of one session (R12). Used by PgStore, MemoryStore and stage_factory."""

    session: dict[str, Any]
    stage_updated_at: dict[str, str]

    def assert_unlocked(self, stage: int) -> None:
        for k in range(1, stage):
            if self.session["gates"][f"G{k}"]["status"] != "passed":
                raise KhetError(
                    409,
                    "PLAN_UPSTREAM_INVALIDATED" if stage == 6 else "GATE_UPSTREAM_LOCKED",
                    f"Gate G{k} must be passed first.",
                    f"पहले G{k} की पुष्टि करें।",
                    field=f"gates.G{k}",
                )

    def assert_not_stale(self, stage: int, client_updated_at: str | None) -> None:
        server = self.stage_updated_at.get(str(stage))
        if client_updated_at and server and client_updated_at < server:  # ISO-UTC strings sort lexically
            raise KhetError(
                409,
                "SYNC_STALE_WRITE",
                "A newer version of this stage exists on the server.",
                "इस चरण का नया संस्करण सर्वर पर मौजूद है।",
                details={
                    "server_updated_at": server,
                    "sections": {n: self.session.get(n, {}) for n in STAGE_SECTIONS[stage]},
                },
            )

    def merge(self, patch: dict[str, dict[str, Any]]) -> None:
        for name, part in patch.items():
            self.session.setdefault(name, {}).update(part)

    def touch(self, stage: int, now_iso: str) -> None:
        self.stage_updated_at[str(stage)] = now_iso
        self.session["updated_at"] = now_iso
```

### 1.4 backend/app/models/envelope.py

```python
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # no runtime import: keeps the graph acyclic (R12)
    from app.models.session import SessionTx


def build_envelope(tx: "SessionTx", sections: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """R5 stage response. `sections` is {} for a rejected stage (R17). server_time follows R19."""
    return {
        "data": sections,
        "gates": {gid: dict(g) for gid, g in tx.session["gates"].items()},
        "stage_updated_at": dict(tx.stage_updated_at),
        "server_time": tx.session["updated_at"],
    }
```

### 1.5 backend/app/models/stage1.py (Geo-Plot & Crop Anchor, §6.1)

```python
from __future__ import annotations

import datetime as dt
from typing import Annotated, Any

from pydantic import Field

from app.models.common import (
    AreaSource, BighaBasis, CropId, DistrictCode, EmptyData, GrowthStage, IndiaPin, IrrigationMethod, KhetModel,
    LatLng, Locale, PlotPolygon, ResponseEnvelope, StateCode, UtcTimestamp, WeatherSource,
)


class PlotAnalyzeRequest(KhetModel):
    locale: Locale = Locale.EN
    preset_id: Annotated[str, Field(pattern=r"^[a-z0-9_]{1,64}$")] | None = None
    pin: IndiaPin
    polygon: PlotPolygon
    state_code: StateCode | None = None          # null: engine infers from state_centroids (nearest, Haversine)
    bigha_state_code: StateCode | None = None    # defaults to state_code
    district_code: DistrictCode | None = None    # 02 R3: presets pass it; otherwise engine resolves it
    ha_per_bigha_override: Annotated[float, Field(ge=0.01, le=1.0)] | None = None
    crop_id: CropId
    sowing_date: dt.date                         # window rule is a domain block (CROP_* codes), not a 422

    def session_patch(self) -> dict[str, dict[str, Any]]:
        d = self.model_dump(mode="json")
        return {
            "plot": {k: d[k] for k in ("pin", "polygon", "state_code", "bigha_state_code", "district_code", "ha_per_bigha_override")},
            "crop": {"crop_id": d["crop_id"], "sowing_date": d["sowing_date"]},
        }


class PlotSection(KhetModel):
    pin: IndiaPin
    polygon: PlotPolygon
    area_m2: float
    area_ha: float
    area_acres: float
    area_bigha: float
    ha_per_bigha_used: float
    bigha_basis: BighaBasis
    area_source: AreaSource
    centroid: LatLng
    state_code: StateCode
    bigha_state_code: StateCode
    district_code: DistrictCode
    ha_per_bigha_override: float | None = None
    validation_flags: list[str] = Field(default_factory=list)


class CropSection(KhetModel):
    crop_id: CropId
    sowing_date: dt.date
    days_after_sowing: int
    growth_stage: GrowthStage
    kc_today: float
    total_cycle_days: int
    recommended_method: IrrigationMethod


class DailyWeather(KhetModel):
    date: dt.date
    precip_mm: Annotated[float, Field(ge=0)]
    et0_mm: Annotated[float, Field(ge=0)]


class WeatherSection(KhetModel):
    source: WeatherSource
    fetched_at: UtcTimestamp | None = None
    daily: Annotated[list[DailyWeather], Field(min_length=7, max_length=7)]
    rain_7d_mm: float
    effective_rain_7d_mm: float
    et0_7d_mm: float
    net_irrigation_need_7d_mm: float


class Stage1Data(KhetModel):
    plot: PlotSection
    crop: CropSection
    weather: WeatherSection


Stage1Response = ResponseEnvelope[Stage1Data | EmptyData]
```

### 1.6 backend/app/models/stage2.py (KVK Soil Protocol, §6.2)

```python
from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, Literal

from pydantic import Field

from app.models.common import (
    CoordPrecision, DistrictCode, EcClass, EmptyData, KhetModel, PhClass, Position, Rating3, ResponseEnvelope,
    SampleStatus, SoilAdvisoryFlag, SoilConfidence, SoilMode,
)

KvkId = Annotated[str, Field(pattern=r"^[A-Z]{2}-[A-Z]{3}-\d{2}$")]


# ---------- /v1/kvk/nearest
class KvkNearestRequest(KhetModel):
    kvk_selected_id: KvkId | None = None

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {"kvk": {"kvk_selected_id": self.kvk_selected_id}} if self.kvk_selected_id else {}


class KvkItem(KhetModel):
    kvk_id: KvkId
    name: str
    host_institution: str | None = None
    district: str
    distance_km: Annotated[float, Field(ge=0)]
    phone: str | None = None
    soil_testing_lab: bool
    coord_precision: CoordPrecision
    tel_uri: str | None = None
    geo_uri: str


class KvkSection(KhetModel):
    nearest: Annotated[list[KvkItem], Field(max_length=3)]
    kvk_selected_id: KvkId | None = None
    flags: list[str] = Field(default_factory=list)   # KVK_ALL_FAR, KVK_NONE_IN_STATE_SHARD, ...


class PointGeometry(KhetModel):
    type: Literal["Point"] = "Point"
    coordinates: Position


class SamplingProperties(KhetModel):
    composite_id: str
    sequence: Annotated[int, Field(ge=1)]


class SamplingFeature(KhetModel):
    type: Literal["Feature"] = "Feature"
    geometry: PointGeometry
    properties: SamplingProperties


class SamplingFeatureCollection(KhetModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[SamplingFeature]


class SamplingPlan(KhetModel):
    composite_samples: Annotated[int, Field(ge=1)]
    points_per_composite: Literal[8, 10]
    depth_cm: int = 15
    points: SamplingFeatureCollection


class SoilSamplingPart(KhetModel):
    sampling_plan: SamplingPlan


class KvkNearestData(KhetModel):
    kvk: KvkSection
    soil: SoilSamplingPart  # engine.kvk writes ONLY soil.sampling_plan (shallow merge keeps other soil keys)


# ---------- /v1/soil/classify
class SoilClassifyRequest(KhetModel):
    mode: SoilMode
    sample_status: SampleStatus = SampleStatus.NOT_COLLECTED
    n_kg_ha: Annotated[float, Field(ge=50, le=1000)] | None = None
    p_kg_ha: Annotated[float, Field(ge=1, le=200)] | None = None
    k_kg_ha: Annotated[float, Field(ge=20, le=1200)] | None = None
    ph: Annotated[float, Field(ge=3.5, le=10.0)] | None = None
    ec_ds_m: Annotated[float, Field(ge=0.0, le=10.0)] | None = None
    oc_pct: Annotated[float, Field(ge=0.0, le=3.0)] | None = None
    shc_issue_date: dt.date | None = None      # future date is a domain reject (SOIL_SHC_FUTURE_DATE)
    district_code: DistrictCode | None = None  # null: engine uses plot.district_code
    kvk_selected_id: KvkId | None = None

    def session_patch(self) -> dict[str, dict[str, Any]]:
        d = self.model_dump(mode="json")
        patch: dict[str, dict[str, Any]] = {
            "soil": {k: d[k] for k in ("mode", "sample_status", "n_kg_ha", "p_kg_ha", "k_kg_ha", "ph", "ec_ds_m", "oc_pct", "shc_issue_date", "district_code")}
        }
        if self.kvk_selected_id:
            patch["kvk"] = {"kvk_selected_id": self.kvk_selected_id}
        return patch


class SoilClassification(KhetModel):
    """What engine.soil returns. It never contains sampling_plan (that would overwrite it on merge)."""

    mode: SoilMode
    confidence: SoilConfidence
    sample_status: SampleStatus
    district_code: DistrictCode | None = None
    baseline_source: Literal["district", "state"] | None = None
    shc_issue_date: dt.date | None = None
    n_kg_ha: float
    p_kg_ha: float
    k_kg_ha: float
    ph: float
    ec_ds_m: float
    oc_pct: float
    n_class: Rating3
    p_class: Rating3
    k_class: Rating3
    ph_class: PhClass
    ec_class: EcClass
    oc_class: Rating3
    advisory_flags: list[SoilAdvisoryFlag] = Field(default_factory=list)


class SoilSection(SoilClassification):
    """Full stored section = classification + sampling plan from /kvk/nearest."""

    sampling_plan: SamplingPlan | None = None


class SoilClassifyData(KhetModel):
    soil: SoilClassification


KvkNearestResponse = ResponseEnvelope[KvkNearestData | EmptyData]
SoilClassifyResponse = ResponseEnvelope[SoilClassifyData | EmptyData]
```

### 1.7 backend/app/models/stage3.py (Resource & Retrofit Audit, §6.3)

```python
from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, field_validator, model_validator

from app.models.common import (
    BudgetBand, EmptyData, KhetModel, NetworkType, PipeDiameter, PipeMaterial, PumpType, ResponseEnvelope,
    ReuseStatus, SmartphoneComfort, StarterType, UiMode,
)


class SpareAndroid(KhetModel):
    android_version: Annotated[int, Field(ge=4, le=15)]
    ram_gb: Annotated[float, Field(ge=0.5, le=16)]


class PumpInput(KhetModel):
    present: bool
    pump_type: PumpType | None = None
    hp: float | None = None
    starter_type: StarterType | None = None
    age_years: Annotated[int, Field(ge=0, le=40)] = 0

    @field_validator("hp")
    @classmethod
    def _hp_step(cls, v: float | None) -> float | None:
        if v is None:
            return v
        if not (0.5 <= v <= 15) or round(v * 2) != v * 2:
            raise ValueError("AUDIT_PUMP_HP_INVALID")
        return v

    @model_validator(mode="after")
    def _required_when_present(self) -> "PumpInput":
        if self.present:
            if self.pump_type == PumpType.NONE:
                raise ValueError("AUDIT_PUMP_TYPE_NONE_WITH_PRESENT")
            if self.pump_type is None or self.starter_type is None:
                raise ValueError("AUDIT_FIELD_REQUIRED")
            if self.hp is None:
                raise ValueError("AUDIT_PUMP_HP_INVALID")
        return self


class MainlineInput(KhetModel):
    present: bool
    diameter_mm: PipeDiameter | None = None
    length_m: Annotated[float, Field(ge=1, le=2000)] | None = None
    material: PipeMaterial | None = None

    @model_validator(mode="after")
    def _required_when_present(self) -> "MainlineInput":
        if self.present and (self.diameter_mm is None or self.length_m is None or self.material is None):
            raise ValueError("AUDIT_FIELD_REQUIRED")
        return self


class FilterInput(KhetModel):
    present: bool = False


class InventoryInput(KhetModel):
    pump: PumpInput = PumpInput(present=False)
    mainline: MainlineInput = MainlineInput(present=False)
    filter: FilterInput = FilterInput()
    sump_tank_l: Annotated[int, Field(ge=0, le=500000)] = 0
    existing_drip_ha: Annotated[float, Field(ge=0, le=10)] = 0
    existing_sprinkler_ha: Annotated[float, Field(ge=0, le=10)] = 0


class AuditRetrofitRequest(KhetModel):
    budget_inr: Annotated[int, Field(ge=1000, le=5_000_000)]
    smartphone_comfort: SmartphoneComfort
    network_type: NetworkType
    has_spare_android: bool = False
    spare_android: SpareAndroid | None = None
    inventory: InventoryInput = InventoryInput()

    @model_validator(mode="after")
    def _spare_phone_fields(self) -> "AuditRetrofitRequest":
        if self.has_spare_android and self.spare_android is None:
            raise ValueError("AUDIT_FIELD_REQUIRED")
        return self

    def session_patch(self) -> dict[str, dict[str, Any]]:
        d = self.model_dump(mode="json")
        keys = ("budget_inr", "smartphone_comfort", "network_type", "has_spare_android", "spare_android", "inventory")
        return {"resources": {k: d[k] for k in keys}}


# ---------- output sections
class PumpAsset(PumpInput):
    reuse_status: ReuseStatus = ReuseStatus.ABSENT


class MainlineAsset(MainlineInput):
    reuse_status: ReuseStatus = ReuseStatus.ABSENT


class FilterAsset(FilterInput):
    reuse_status: ReuseStatus = ReuseStatus.ABSENT


class InventorySection(KhetModel):
    pump: PumpAsset
    mainline: MainlineAsset
    filter: FilterAsset
    sump_tank_l: int = 0
    existing_drip_ha: float = 0     # capped at plot area (AUDIT_EXISTING_SYSTEM_CONFLICT)
    existing_sprinkler_ha: float = 0


class ResourcesSection(KhetModel):
    budget_inr: int
    budget_inr_per_ha: int
    budget_band: BudgetBand
    smartphone_comfort: SmartphoneComfort
    ui_mode: UiMode
    network_type: NetworkType
    has_spare_android: bool
    spare_android: SpareAndroid | None = None
    gateway_qualified: bool
    inventory: InventorySection
    retrofit_flags: list[str] = Field(default_factory=list)  # PUMP_AGE_HIGH, AUDIT_STARTER_UNKNOWN, AUDIT_BUDGET_VERY_LOW, ...


class AuditRetrofitData(KhetModel):
    resources: ResourcesSection


AuditRetrofitResponse = ResponseEnvelope[AuditRetrofitData | EmptyData]
```

### 1.8 backend/app/models/stage4.py (Water & Hydraulic Check, §6.4)

```python
from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, field_validator

from app.models.common import (
    ContainerLitres, DeficitResolution, EmptyData, FrictionClass, IrrigationMethod, KhetModel, PipeDiameter,
    PipeMaterial, PlannedPumpType, PowerSource, ResponseEnvelope, VelocityClass, WaterSource, WaterSufficiency,
)

BucketReading = Annotated[float, Field(ge=0.5)]


def _hp_ok(v: float | None) -> float | None:
    if v is None:
        return v
    if not (0.5 <= v <= 15) or round(v * 2) != v * 2:
        raise ValueError("HYD_PUMP_HP_INVALID")
    return v


class HydraulicsRequest(KhetModel):
    water_source: WaterSource
    pump_hp: float | None = None            # prefilled from Stage 3
    planned_pump_hp: float | None = None    # required by engine when no pump (HYD_PUMP_ABSENT_NO_PLAN)
    planned_pump_type: PlannedPumpType | None = None
    pipe_diameter_mm: PipeDiameter
    pipe_material: PipeMaterial
    distance_m: Annotated[float, Field(ge=1, le=2000)]
    power_source: PowerSource
    power_hours_per_day: Annotated[float, Field(ge=0.5, le=24)] | None = None  # null: diesel/solar default 8 h (HYD_DIESEL_HOURS_MISSING)
    container_capacity_l: ContainerLitres
    bucket_runs_l: Annotated[list[BucketReading], Field(max_length=3)] = Field(default_factory=list)  # <2 runs is a domain block
    irrigation_method: IrrigationMethod | None = None   # null: crop.recommended_method
    planned_area_ha: Annotated[float, Field(gt=0, le=10)] | None = None  # null: plot.area_ha
    deficit_resolution: DeficitResolution | None = None
    design_et0_mm_day_seed: Annotated[float, Field(ge=1, le=12)] | None = None  # R13, preset only

    _v_pump_hp = field_validator("pump_hp", "planned_pump_hp")(_hp_ok)

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {"hydraulics": self.model_dump(mode="json")}


class HydraulicsSection(KhetModel):
    # inputs echoed (02 bom.py and electrics read these)
    water_source: WaterSource
    pump_hp: float | None = None
    planned_pump_hp: float | None = None
    planned_pump_type: PlannedPumpType | None = None
    pipe_diameter_mm: PipeDiameter
    pipe_material: PipeMaterial
    distance_m: float
    power_source: PowerSource
    power_hours_per_day: float
    power_hours_defaulted: bool = False
    container_capacity_l: ContainerLitres
    bucket_runs_l: list[float]
    irrigation_method: IrrigationMethod
    design_et0_mm_day_seed: float | None = None
    # computed (§6.4.2)
    q_lph: float
    run_spread_pct: float
    inner_diameter_mm: float
    velocity_m_s: float
    velocity_class: VelocityClass
    friction_loss_m: float
    hf_per_100m: float
    friction_class: FrictionClass
    recommended_pipe_diameter_mm: PipeDiameter
    design_et0_mm_day: float
    etc_peak_mm_day: float
    gross_demand_l_ha_day: float
    total_demand_l_day: float
    effective_run_hours: float
    daily_deliverable_l: float
    irrigable_area_ha_per_day: float
    water_sufficiency: WaterSufficiency
    deficit_pct: float
    zone_count: Annotated[int, Field(ge=1)]
    zone_area_ha: float
    zone_run_minutes: float
    total_run_minutes: float
    schedule_fits: bool
    planned_area_ha: float
    deficit_resolution: DeficitResolution | None = None
    required_storage_l: int | None = None
    flags: list[str] = Field(default_factory=list)  # HYD_VELOCITY_EXCESSIVE, HYD_FRICTION_MARGINAL, HYD_ZONES_EXCESSIVE, ...


class HydraulicsData(KhetModel):
    hydraulics: HydraulicsSection


HydraulicsResponse = ResponseEnvelope[HydraulicsData | EmptyData]
```

### 1.9 backend/app/models/stage5.py (Subsidy & Scheme Matcher, §6.5)

```python
from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from app.models.common import EmptyData, KhetModel, KusumComponent, PriceBasis, ResponseEnvelope, SchemeMode


class DocsReady(KhetModel):
    land_record: bool = False
    id_proof: bool = False
    bank_passbook: bool = False
    dealer_quote: bool = False


class SubsidyMatchRequest(KhetModel):
    total_landholding_ha: Annotated[float, Field(ge=0.05, le=50)] | None = None  # null: plot.area_ha (SUB_LANDHOLDING_MISSING)
    dealer_quote_inr: Annotated[int, Field(gt=0, le=100_000_000)] | None = None  # null: catalog estimate
    subsidy_pursued: bool = True
    docs_ready: DocsReady = DocsReady()
    bis_marks_verified: bool = False

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {"subsidy": self.model_dump(mode="json")}


class KusumSection(KhetModel):
    component: KusumComponent | None = None
    eligible: bool
    eligible_hp_for_cfa: float | None = None
    indicative_cfa_inr: int | None = None
    reason: str | None = None   # SUB_KUSUM_NOT_ELIGIBLE / SUB_KUSUM_STATE_CLOSED
    note: str
    note_hi: str


class SubsidySection(KhetModel):
    price_basis: PriceBasis
    scheme_mode: SchemeMode
    subsidy_pursued: bool
    total_landholding_ha: float
    dealer_quote_inr: int | None = None
    docs_ready: DocsReady
    bis_marks_verified: bool
    subsidy_rate_pct: float
    subsidy_area_ha: float
    normative_cap_inr: int
    eligible_actual_inr: int
    eligible_cost_inr: int
    not_subsidised_inr: int
    gross_inr: int
    pmksy_subsidy_inr: int
    net_payable_inr: Annotated[int, Field(ge=0)]
    affordable: bool
    kusum: KusumSection
    flags: list[str] = Field(default_factory=list)  # SUB_AREA_OVER_CAP, SUB_QUOTE_ABOVE_CAP, SUB_NOT_AFFORDABLE, ...


class SubsidyMatchData(KhetModel):
    subsidy: SubsidySection


SubsidyMatchResponse = ResponseEnvelope[SubsidyMatchData | EmptyData]
```

### 1.10 backend/app/models/stage6.py (Unified Execution OS, §6.6)

```python
from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, Literal

from pydantic import Field

from app.models.common import (
    BilingualText, BomUnit, CropId, EmptyData, KhetModel, LocalClock, PlanConfidence, PlanStatus, PriceBasis,
    ProfileBasis, ReuseStatus, ResponseEnvelope, ScheduleOwner, StarterType, UtcTimestamp, ValveId, ZoneId,
    ZonePolygon, PumpType,
)

ZoneIdList = Annotated[list[ZoneId], Field(max_length=6)]


# ---------- /v1/plan/compile
class PlanCompileRequest(KhetModel):
    phase_zone_ids: ZoneIdList = Field(default_factory=list)  # [] = all zones; else PLAN_PHASE_ONE_ONLY
    upsize_mainline: bool = False                              # HYD_FRICTION_MARGINAL opt-in (02 §2.4.1)

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {"plan": {"phase_zone_ids": sorted(set(self.phase_zone_ids)), "upsize_mainline": self.upsize_mainline}}


class Zone(KhetModel):
    zone_id: ZoneId
    area_ha: float
    polygon: ZonePolygon        # Polygon, or MultiPolygon for concave plots (02 §4.1)
    valve_id: ValveId
    run_minutes: Annotated[float, Field(gt=0)]
    start_time_local: LocalClock


class BomLine(KhetModel):
    sku_id: str
    name_en: str
    name_hi: str
    unit: BomUnit
    required_qty: float
    reused_qty: float
    delta_qty: Annotated[float, Field(gt=0)]   # zero-quantity lines never appear in the Delta BOM
    reuse_status: ReuseStatus
    unit_price_inr: int
    line_total_inr: int
    pmksy_eligible: bool
    bis_required: bool
    bis_standard_ref: str | None = None
    zone_ids: list[ZoneId] = Field(default_factory=list)  # empty = shared


class ReusedItem(KhetModel):
    sku_id: str
    name_en: str
    name_hi: str
    reused_qty: float
    reuse_status: ReuseStatus


class OptionalLine(KhetModel):
    """02 R1: e.g. GW-ANDROID-KIT when gateway_qualified is false. Never counted in gross_inr."""

    sku_id: str
    name_en: str
    name_hi: str
    unit_price_inr: int
    counted_in_gross: Literal[False] = False


class MandiCard(KhetModel):
    issued_on: dt.date
    crop_id: CropId
    crop_name_en: str
    crop_name_hi: str
    area_ha: float
    area_acres: float
    zone_count: int
    zone_area_ha: float
    delta_line_count: int
    gross_inr: int
    price_basis: PriceBasis
    reused_do_not_sell: list[BilingualText]
    docs_required: list[BilingualText]
    bis_note: BilingualText
    disclaimer: BilingualText


class WiringStep(KhetModel):
    step: Annotated[int, Field(ge=1)]
    text: BilingualText


class ElectricianCard(KhetModel):
    pump_type: PumpType | None = None
    starter_type: StarterType
    electrician_check_flag: bool = False   # AUDIT_STARTER_UNKNOWN
    rated_current_a: float
    dry_run_threshold_a: float
    overcurrent_threshold_a: float
    wiring_steps: list[WiringStep]
    safety_line: BilingualText


class ScheduleDay(KhetModel):
    day: Annotated[int, Field(ge=1, le=7)]
    date: dt.date
    owner: ScheduleOwner
    title_en: str
    title_hi: str
    tasks: list[BilingualText]


class IrrigationSlot(KhetModel):
    zone_id: ZoneId
    start_time_local: LocalClock
    run_minutes: Annotated[float, Field(gt=0)]


# ---------- simulator (§6.6.5, 02 §4.2)
SimSeries = Annotated[list[float], Field(min_length=60, max_length=60)]


class SimZone(KhetModel):
    zone_id: ZoneId
    valve_id: ValveId
    run_minutes: float


class SimulatorProfile(KhetModel):
    profile_basis: ProfileBasis
    rated_current_a: float
    dry_run_threshold_a: float
    overcurrent_threshold_a: float
    dry_run_confirm_s: int
    dry_run_sim_current_a: float
    expected_flow_lph: float
    dry_flow_threshold_lph: float
    cooldown_s: int
    series_len: Literal[60] = 60
    current_a_series: SimSeries
    flow_lph_series: SimSeries
    voltage_v_series: SimSeries
    soil_moisture_pct_series: SimSeries
    dry_current_a_series: SimSeries
    dry_flow_lph_series: SimSeries
    zones: list[SimZone]


class SimulatorProfileRequest(KhetModel):
    """Empty body `{}`. All inputs come from the session."""

    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {}


class SimulatorPlanPart(KhetModel):
    simulator_profile: SimulatorProfile


class SimulatorProfileData(KhetModel):
    plan: SimulatorPlanPart


# ---------- plan section
class PlanCompiled(KhetModel):
    """Compile response (R14: no simulator_profile)."""

    status: PlanStatus
    confidence: PlanConfidence = PlanConfidence.NORMAL
    design_area_ha: float
    zone_count: int
    zones: list[Zone]
    delta_bom: list[BomLine]
    reused_items: list[ReusedItem]
    optional_lines: list[OptionalLine] = Field(default_factory=list)
    gross_inr: int
    price_basis: PriceBasis
    phased: bool = False
    phase_zone_ids: ZoneIdList = Field(default_factory=list)
    upsize_mainline: bool = False
    bom_empty: bool = False
    flags: list[str] = Field(default_factory=list)  # PLAN_BUDGET_EXCEEDED, PLAN_PHASE_ONE_ONLY, PLAN_BOM_EMPTY
    mandi_card: MandiCard
    electrician_card: ElectricianCard
    schedule_7d: Annotated[list[ScheduleDay], Field(min_length=7, max_length=7)]
    irrigation_schedule: list[IrrigationSlot]
    compiled_at: UtcTimestamp


class PlanSection(PlanCompiled):
    """Stored section = compile output + full simulator profile."""

    simulator_profile: SimulatorProfile | None = None


class PlanCompileData(KhetModel):
    plan: PlanCompiled


PlanCompileResponse = ResponseEnvelope[PlanCompileData | EmptyData]
SimulatorProfileResponse = ResponseEnvelope[SimulatorProfileData | EmptyData]
```

### 1.11 backend/app/models/gates.py (gate submit, 02 §2.3.5)

```python
from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from pydantic import Field, field_validator

from app.errors import KhetError
from app.models.common import (
    EmptyData, GateId, GateState, KhetModel, PlanStatus, ResponseEnvelope, SchemeMode, Sha256Str, VerificationMode,
)

ALL_CHECK_KEYS: dict[str, frozenset[str]] = {
    "G1": frozenset({"boundary_matches_field", "crop_and_sowing_confirmed", "area_reasonable_confirmed"}),
    "G2": frozenset({"kvk_reviewed", "sampling_guide_understood", "soil_values_copied_from_card", "provisional_acknowledged"}),
    "G3": frozenset({"inventory_physically_seen", "pump_nameplate_read", "pipe_measured", "spare_phone_tested"}),
    "G4": frozenset({"bucket_test_physically_done", "pipe_measurements_confirmed", "power_hours_confirmed"}),
    "G5": frozenset({"dealer_quote_obtained", "bis_marks_verified", "net_payable_accepted"}),
    "G6": frozenset({"handover_cards_shared", "earthing_verified", "ct_sensor_and_relay_installed", "live_cutoff_test_done"}),
}
FORBIDDEN_EVIDENCE_KEYS = frozenset({"photo", "photos", "image", "images", "blob", "base64", "data_url", "dataurl"})
MAX_EVIDENCE_BYTES = 1024


class DeviceFix(KhetModel):
    lat: Annotated[float, Field(ge=-90, le=90)]
    lng: Annotated[float, Field(ge=-180, le=180)]
    accuracy_m: Annotated[float, Field(ge=0)]


class G1Evidence(KhetModel):
    device_fix: DeviceFix | None = None


class G2Evidence(KhetModel):
    kvk_selected_id: str | None = None


class G3Evidence(KhetModel):
    pass


class G4Evidence(KhetModel):
    bucket_runs_l: Annotated[list[float], Field(min_length=2, max_length=3)]


class G5Evidence(KhetModel):
    scheme_mode: SchemeMode | None = None


class G6Evidence(KhetModel):
    dry_run_fault_test_passed: bool = False


EVIDENCE_MODELS: dict[str, type[KhetModel]] = {
    "G1": G1Evidence, "G2": G2Evidence, "G3": G3Evidence, "G4": G4Evidence, "G5": G5Evidence, "G6": G6Evidence,
}


def _scan(x: Any) -> None:
    if isinstance(x, dict):
        for k, v in x.items():
            if str(k).lower() in FORBIDDEN_EVIDENCE_KEYS:
                raise ValueError("GATE_EVIDENCE_INVALID")
            _scan(v)
    elif isinstance(x, list):
        for i in x:
            _scan(i)
    elif isinstance(x, str) and (x.startswith("data:") or len(x) > 256):
        raise ValueError("GATE_EVIDENCE_INVALID")


class GateSubmitRequest(KhetModel):
    input_hash: Sha256Str                                # echoed from the server, never computed by the client
    checks: dict[str, bool] = Field(default_factory=dict)
    evidence: dict[str, Any] = Field(default_factory=dict)
    verification_mode: VerificationMode | None = None
    reconfirm: bool = False                              # one-tap "still correct" on an invalidated gate

    @field_validator("evidence")
    @classmethod
    def _evidence_small_and_photo_free(cls, v: dict[str, Any]) -> dict[str, Any]:
        if len(json.dumps(v, separators=(",", ":"), ensure_ascii=False).encode("utf-8")) > MAX_EVIDENCE_BYTES:
            raise ValueError("GATE_EVIDENCE_INVALID")
        _scan(v)
        return v


def validate_gate_payload(gate_id: str, body: GateSubmitRequest) -> dict[str, Any]:
    """Used by gates/submit.py after the path gate_id is known. Returns the parsed evidence dict."""
    unknown = set(body.checks) - ALL_CHECK_KEYS[gate_id]
    if unknown:
        raise KhetError(422, "GATE_CHECKS_UNKNOWN", "Unknown check keys for this gate.", "इस गेट के लिए अज्ञात जाँच कुंजी।",
                        field="checks", details={"unknown": sorted(unknown)})
    try:
        return EVIDENCE_MODELS[gate_id].model_validate(body.evidence).dump()
    except ValueError as exc:  # pydantic.ValidationError subclasses ValueError
        raise KhetError(422, "GATE_EVIDENCE_INVALID", "Evidence is malformed.", "प्रमाण की जानकारी गलत है।",
                        field="evidence", details={"reason": str(exc)[:200]}) from exc


class GateSubmitData(KhetModel):
    gate: GateState
    plan_status: PlanStatus | None = None   # "commissioned" after G6 passes


GateSubmitResponse = ResponseEnvelope[GateSubmitData | EmptyData]
```

### 1.12 backend/app/models/copilot.py (isolated Co-Pilot, §6.6.6, 02 §4.3)

```python
from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import Field

from app.models.common import CopilotSource, KhetModel, Locale, Sha256Str

CopilotErrorCode = Literal["COPILOT_TIMEOUT", "COPILOT_NUMERIC_LEAK_BLOCKED", "COPILOT_OFFLINE_FAQ"]


class CopilotAsk(KhetModel):
    question: Annotated[str, Field(min_length=1, max_length=400)]
    locale: Locale = Locale.EN


class CopilotAnswer(KhetModel):
    """Returned as-is (no R5 envelope), exactly as in 02 §4.3.3."""

    answer: str
    source: CopilotSource
    error: CopilotErrorCode | None = None
    summary_hash: Sha256Str | str


class SummaryPlot(KhetModel):
    area_ha: float
    area_acres: float
    state_code: str


class SummaryCrop(KhetModel):
    crop_id: str
    growth_stage: str


class SummaryHydraulics(KhetModel):
    q_lph: int
    zone_count: int
    zone_area_ha: float
    zone_run_minutes: int
    total_run_minutes: int
    friction_class: str
    velocity_class: str
    water_sufficiency: str


class SummaryBomLine(KhetModel):
    sku_id: str | None = None   # dropped first when the 4 KB cap is hit
    name: str
    delta_qty: float
    unit: str


class SummarySubsidy(KhetModel):
    gross_inr: int
    pmksy_subsidy_inr: int
    net_payable_inr: int
    subsidy_rate_pct: float
    affordable: bool


class SummarySimulator(KhetModel):
    rated_current_a: float
    dry_run_threshold_a: float
    dry_run_confirm_s: int


class VerifiedSummary(KhetModel):
    """Typing aid for copilot/summary.py. The LLM sees only this JSON (<= 4 KB)."""

    locale: Locale
    plot: SummaryPlot
    crop: SummaryCrop
    hydraulics: SummaryHydraulics
    bom: list[SummaryBomLine]
    reused: list[str]
    subsidy: SummarySubsidy
    gates: dict[str, str]
    simulator: SummarySimulator
    schedule_days: Literal[7] = 7
    summary_hash: str


class FaqItem(KhetModel):
    id: str
    keywords: list[str]
    q: str
    a: str   # may contain {placeholders}; filled by plain string substitution, never arithmetic
```

### 1.13 backend/app/models/__init__.py

```python
from __future__ import annotations

from app.models import common, copilot, envelope, gates, session, stage1, stage2, stage3, stage4, stage5, stage6

# Consumed by scripts/gen_types.py (Pydantic -> JSON Schema -> khet.generated.ts).
EXPORTED_MODELS = [
    common.ErrorEnvelope, common.GateState, common.HealthResponse, common.PresetFile, session.KhetSession,
    stage1.PlotAnalyzeRequest, stage1.Stage1Data, stage1.PlotSection, stage1.CropSection, stage1.WeatherSection,
    stage2.KvkNearestRequest, stage2.KvkNearestData, stage2.SoilClassifyRequest, stage2.SoilClassifyData, stage2.SoilSection,
    stage3.AuditRetrofitRequest, stage3.AuditRetrofitData, stage3.ResourcesSection,
    stage4.HydraulicsRequest, stage4.HydraulicsData, stage4.HydraulicsSection,
    stage5.SubsidyMatchRequest, stage5.SubsidyMatchData, stage5.SubsidySection,
    stage6.PlanCompileRequest, stage6.PlanCompileData, stage6.PlanSection, stage6.SimulatorProfileRequest,
    stage6.SimulatorProfileData, stage6.SimulatorProfile,
    gates.GateSubmitRequest, gates.GateSubmitData,
    copilot.CopilotAsk, copilot.CopilotAnswer, copilot.VerifiedSummary,
]

__all__ = ["EXPORTED_MODELS", "common", "copilot", "envelope", "gates", "session",
           "stage1", "stage2", "stage3", "stage4", "stage5", "stage6"]
```

### 1.14 Engine obligations that follow from these models

| Rule | Applies to |
| :--- | :--- |
| Engines return `EngineResult.sections` built with `Model(...).dump()` (`mode="json"`). | all `engine/*` |
| `engine.soil` dumps `SoilClassification` (never `SoilSection`). `engine.kvk` writes only `{"kvk": ..., "soil": {"sampling_plan": ...}}`. | 02 §2.3.4 shallow merge |
| `engine.plan` stores `PlanSection` (with `simulator_profile`). Its response is the same dict with `simulator_profile` removed (R14). | Stage 6 |
| Every engine unit test asserts `Stage<N>Data.model_validate(sections)` succeeds on golden output. | `backend/tests/` |
| On a domain block: `validation_ok=False`, `reject_code=<code>`, `sections={}` (R17). | all gated engines |
| `design_et0_mm_day` follows R13. `PLAN_NOT_COMPILED` follows R18. | hydraulics, simulator |

## 2. Seed data in public/data/

All four files are the source of truth. Each carries `meta.as_of` and `meta.source_note` (File 01 §8). Prices, normative costs, KUSUM benchmarks, ET0 climatology and soil baselines are seed values for demonstration. The UI says "indicative; confirm with your state agriculture or horticulture department and dealer". `scripts/check_data.py` fails on any missing key, any `sku_id` referenced by `required_bom_rules` but absent from `catalog_prices`, or any gzip size above 15 KB.

### 2.1 public/data/crops.json

```json
{
  "meta": {
    "version": "1.0.0",
    "as_of": "2026-12-02",
    "source_note": "Seed values for demonstration. Kc and stage lengths follow FAO-56 style tables; ET0 climatology and soil baselines are illustrative district and state means. Confirm with the state agriculture department."
  },
  "crop_catalog": [
    {"crop_id": "onion", "name_en": "Onion", "name_hi": "प्याज", "stage_days": [15, 25, 70, 40], "kc_ini": 0.50, "kc_mid": 1.05, "kc_end": 0.75, "recommended_method": "drip", "ec_threshold_ds_m": 1.2, "row_spacing_m": 0.8, "sprinkler_grid_m": 12},
    {"crop_id": "wheat", "name_en": "Wheat", "name_hi": "गेहूँ", "stage_days": [20, 25, 60, 30], "kc_ini": 0.30, "kc_mid": 1.15, "kc_end": 0.30, "recommended_method": "sprinkler", "ec_threshold_ds_m": 2.0, "row_spacing_m": 0.6, "sprinkler_grid_m": 12},
    {"crop_id": "tomato", "name_en": "Tomato", "name_hi": "टमाटर", "stage_days": [30, 40, 40, 25], "kc_ini": 0.60, "kc_mid": 1.15, "kc_end": 0.80, "recommended_method": "drip", "ec_threshold_ds_m": 2.0, "row_spacing_m": 1.2, "sprinkler_grid_m": 12},
    {"crop_id": "chilli", "name_en": "Chilli", "name_hi": "मिर्च", "stage_days": [30, 40, 110, 30], "kc_ini": 0.60, "kc_mid": 1.05, "kc_end": 0.90, "recommended_method": "drip", "ec_threshold_ds_m": 2.0, "row_spacing_m": 1.0, "sprinkler_grid_m": 12},
    {"crop_id": "maize", "name_en": "Maize", "name_hi": "मक्का", "stage_days": [20, 35, 40, 30], "kc_ini": 0.30, "kc_mid": 1.20, "kc_end": 0.60, "recommended_method": "sprinkler", "ec_threshold_ds_m": 2.0, "row_spacing_m": 0.75, "sprinkler_grid_m": 12}
  ],
  "et0_climatology": {
    "districts": {
      "MH_NASHIK": {"monthly_et0_mm_day": [4.2, 5.0, 5.4, 6.6, 7.0, 5.4, 3.8, 3.6, 4.2, 4.6, 4.0, 3.7]},
      "HR_KARNAL": {"monthly_et0_mm_day": [1.9, 2.8, 4.1, 6.1, 7.6, 7.8, 6.6, 5.6, 5.1, 3.9, 2.5, 1.8]},
      "MH_JALNA":  {"monthly_et0_mm_day": [4.3, 5.1, 5.9, 6.8, 7.2, 5.8, 4.3, 4.1, 4.4, 4.5, 4.0, 3.8]}
    },
    "states": {
      "STATE_MH": {"monthly_et0_mm_day": [4.1, 4.9, 5.7, 6.6, 7.0, 5.6, 4.0, 3.8, 4.3, 4.5, 3.9, 3.6]},
      "STATE_HR": {"monthly_et0_mm_day": [2.0, 2.9, 4.2, 6.2, 7.7, 7.9, 6.7, 5.7, 5.2, 4.0, 2.6, 1.9]},
      "STATE_PB": {"monthly_et0_mm_day": [1.9, 2.7, 4.0, 5.9, 7.4, 7.7, 6.5, 5.5, 5.0, 3.8, 2.4, 1.8]},
      "STATE_RJ": {"monthly_et0_mm_day": [2.6, 3.6, 5.2, 7.0, 8.4, 8.6, 6.9, 5.9, 5.6, 4.6, 3.2, 2.5]},
      "STATE_GJ": {"monthly_et0_mm_day": [3.4, 4.2, 5.6, 7.0, 7.9, 7.0, 5.3, 4.7, 5.1, 5.0, 4.0, 3.3]},
      "STATE_UP": {"monthly_et0_mm_day": [2.1, 3.0, 4.4, 6.2, 7.7, 7.6, 5.8, 5.0, 4.8, 3.9, 2.7, 2.0]},
      "STATE_MP": {"monthly_et0_mm_day": [3.0, 3.9, 5.3, 6.9, 7.8, 6.6, 4.6, 4.1, 4.7, 4.6, 3.5, 2.9]},
      "STATE_KA": {"monthly_et0_mm_day": [4.3, 5.0, 5.8, 6.1, 5.8, 4.5, 3.8, 3.8, 4.1, 4.0, 3.7, 3.7]}
    }
  },
  "district_soil_baseline": {
    "districts": {
      "HR_KARNAL": {"n_kg_ha": 250, "p_kg_ha": 20, "k_kg_ha": 190, "ph": 8.1, "ec_ds_m": 0.6, "oc_pct": 0.55, "confidence": "provisional"},
      "MH_NASHIK": {"n_kg_ha": 240, "p_kg_ha": 15, "k_kg_ha": 300, "ph": 7.5, "ec_ds_m": 0.4, "oc_pct": 0.60, "confidence": "provisional"},
      "MH_JALNA":  {"n_kg_ha": 220, "p_kg_ha": 11, "k_kg_ha": 280, "ph": 8.4, "ec_ds_m": 0.7, "oc_pct": 0.45, "confidence": "provisional"}
    },
    "states": {
      "STATE_MH": {"n_kg_ha": 230, "p_kg_ha": 14, "k_kg_ha": 290, "ph": 7.9, "ec_ds_m": 0.5, "oc_pct": 0.55, "confidence": "provisional"},
      "STATE_HR": {"n_kg_ha": 245, "p_kg_ha": 19, "k_kg_ha": 185, "ph": 8.0, "ec_ds_m": 0.7, "oc_pct": 0.52, "confidence": "provisional"},
      "STATE_PB": {"n_kg_ha": 260, "p_kg_ha": 22, "k_kg_ha": 175, "ph": 8.0, "ec_ds_m": 0.5, "oc_pct": 0.50, "confidence": "provisional"},
      "STATE_RJ": {"n_kg_ha": 200, "p_kg_ha": 12, "k_kg_ha": 270, "ph": 8.3, "ec_ds_m": 0.8, "oc_pct": 0.35, "confidence": "provisional"},
      "STATE_GJ": {"n_kg_ha": 215, "p_kg_ha": 18, "k_kg_ha": 260, "ph": 8.1, "ec_ds_m": 0.8, "oc_pct": 0.48, "confidence": "provisional"},
      "STATE_UP": {"n_kg_ha": 235, "p_kg_ha": 16, "k_kg_ha": 200, "ph": 7.9, "ec_ds_m": 0.6, "oc_pct": 0.45, "confidence": "provisional"},
      "STATE_MP": {"n_kg_ha": 225, "p_kg_ha": 15, "k_kg_ha": 310, "ph": 7.6, "ec_ds_m": 0.4, "oc_pct": 0.52, "confidence": "provisional"},
      "STATE_KA": {"n_kg_ha": 240, "p_kg_ha": 20, "k_kg_ha": 230, "ph": 6.9, "ec_ds_m": 0.4, "oc_pct": 0.58, "confidence": "provisional"}
    }
  },
  "soil_rating_thresholds": {
    "n_kg_ha": {"low_below": 280, "high_above": 560},
    "p_kg_ha": {"low_below": 10, "high_above": 25},
    "k_kg_ha": {"low_below": 108, "high_above": 280},
    "oc_pct": {"low_below": 0.50, "high_above": 0.75},
    "ph": {"acidic_below": 6.0, "alkaline_above": 8.5},
    "ec_ds_m": {"normal_max": 1.0, "marginal_max": 2.0},
    "stale_shc_years": 3
  }
}
```

### 2.2 public/data/kvk_directory.json

Coverage is eight states (MH, HR, PB, RJ, GJ, UP, MP, KA). A `district_code` with no entry in `crops.json` falls back to `STATE_<state_code>` (R3). Coordinates are approximate district headquarters (R20).

```json
{
  "meta": {
    "version": "1.0.0",
    "as_of": "2026-12-02",
    "source_note": "Seed directory. Coordinates are approximate district headquarters (coord_precision district_hq). phone and host_institution are null until filled from the ICAR KVK portal; soil_testing_lab is a seed assumption. Coverage: MH, HR, PB, RJ, GJ, UP, MP, KA."
  },
  "kvk": {
    "MH": [
      {"kvk_id": "MH-NSK-01", "name": "KVK Nashik", "host_institution": null, "state_code": "MH", "district_code": "MH_NASHIK", "district": "Nashik", "lat": 19.9975, "lng": 73.7898, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "MH-AHM-01", "name": "KVK Ahmednagar", "host_institution": null, "state_code": "MH", "district_code": "MH_AHMEDNAGAR", "district": "Ahmednagar", "lat": 19.0948, "lng": 74.7480, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "MH-JLN-01", "name": "KVK Jalna", "host_institution": null, "state_code": "MH", "district_code": "MH_JALNA", "district": "Jalna", "lat": 19.8347, "lng": 75.8816, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "MH-AUR-01", "name": "KVK Aurangabad", "host_institution": null, "state_code": "MH", "district_code": "MH_AURANGABAD", "district": "Aurangabad", "lat": 19.8762, "lng": 75.3433, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "MH-DHU-01", "name": "KVK Dhule", "host_institution": null, "state_code": "MH", "district_code": "MH_DHULE", "district": "Dhule", "lat": 20.9042, "lng": 74.7749, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "HR": [
      {"kvk_id": "HR-KNL-01", "name": "KVK Karnal", "host_institution": null, "state_code": "HR", "district_code": "HR_KARNAL", "district": "Karnal", "lat": 29.6857, "lng": 76.9905, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "HR-KKR-01", "name": "KVK Kurukshetra", "host_institution": null, "state_code": "HR", "district_code": "HR_KURUKSHETRA", "district": "Kurukshetra", "lat": 29.9695, "lng": 76.8783, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "HR-PNP-01", "name": "KVK Panipat", "host_institution": null, "state_code": "HR", "district_code": "HR_PANIPAT", "district": "Panipat", "lat": 29.3909, "lng": 76.9635, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "HR-KTL-01", "name": "KVK Kaithal", "host_institution": null, "state_code": "HR", "district_code": "HR_KAITHAL", "district": "Kaithal", "lat": 29.8010, "lng": 76.3994, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "HR-YMN-01", "name": "KVK Yamunanagar", "host_institution": null, "state_code": "HR", "district_code": "HR_YAMUNANAGAR", "district": "Yamunanagar", "lat": 30.1290, "lng": 77.2674, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "PB": [
      {"kvk_id": "PB-LDH-01", "name": "KVK Ludhiana", "host_institution": null, "state_code": "PB", "district_code": "PB_LUDHIANA", "district": "Ludhiana", "lat": 30.9010, "lng": 75.8573, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "PB-PTL-01", "name": "KVK Patiala", "host_institution": null, "state_code": "PB", "district_code": "PB_PATIALA", "district": "Patiala", "lat": 30.3398, "lng": 76.3869, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "PB-ASR-01", "name": "KVK Amritsar", "host_institution": null, "state_code": "PB", "district_code": "PB_AMRITSAR", "district": "Amritsar", "lat": 31.6340, "lng": 74.8723, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "RJ": [
      {"kvk_id": "RJ-JPR-01", "name": "KVK Jaipur", "host_institution": null, "state_code": "RJ", "district_code": "RJ_JAIPUR", "district": "Jaipur", "lat": 26.9124, "lng": 75.7873, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "RJ-JDH-01", "name": "KVK Jodhpur", "host_institution": null, "state_code": "RJ", "district_code": "RJ_JODHPUR", "district": "Jodhpur", "lat": 26.2389, "lng": 73.0243, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "RJ-KOT-01", "name": "KVK Kota", "host_institution": null, "state_code": "RJ", "district_code": "RJ_KOTA", "district": "Kota", "lat": 25.2138, "lng": 75.8648, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "GJ": [
      {"kvk_id": "GJ-RJK-01", "name": "KVK Rajkot", "host_institution": null, "state_code": "GJ", "district_code": "GJ_RAJKOT", "district": "Rajkot", "lat": 22.3039, "lng": 70.8022, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "GJ-JND-01", "name": "KVK Junagadh", "host_institution": null, "state_code": "GJ", "district_code": "GJ_JUNAGADH", "district": "Junagadh", "lat": 21.5222, "lng": 70.4579, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "GJ-AND-01", "name": "KVK Anand", "host_institution": null, "state_code": "GJ", "district_code": "GJ_ANAND", "district": "Anand", "lat": 22.5645, "lng": 72.9289, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "UP": [
      {"kvk_id": "UP-LKO-01", "name": "KVK Lucknow", "host_institution": null, "state_code": "UP", "district_code": "UP_LUCKNOW", "district": "Lucknow", "lat": 26.8467, "lng": 80.9462, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "UP-MRT-01", "name": "KVK Meerut", "host_institution": null, "state_code": "UP", "district_code": "UP_MEERUT", "district": "Meerut", "lat": 28.9845, "lng": 77.7064, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "UP-VNS-01", "name": "KVK Varanasi", "host_institution": null, "state_code": "UP", "district_code": "UP_VARANASI", "district": "Varanasi", "lat": 25.3176, "lng": 82.9739, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "MP": [
      {"kvk_id": "MP-BPL-01", "name": "KVK Bhopal", "host_institution": null, "state_code": "MP", "district_code": "MP_BHOPAL", "district": "Bhopal", "lat": 23.2599, "lng": 77.4126, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "MP-IDR-01", "name": "KVK Indore", "host_institution": null, "state_code": "MP", "district_code": "MP_INDORE", "district": "Indore", "lat": 22.7196, "lng": 75.8577, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "MP-JBP-01", "name": "KVK Jabalpur", "host_institution": null, "state_code": "MP", "district_code": "MP_JABALPUR", "district": "Jabalpur", "lat": 23.1815, "lng": 79.9864, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ],
    "KA": [
      {"kvk_id": "KA-DWD-01", "name": "KVK Dharwad", "host_institution": null, "state_code": "KA", "district_code": "KA_DHARWAD", "district": "Dharwad", "lat": 15.4589, "lng": 75.0078, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "KA-BLR-01", "name": "KVK Bengaluru", "host_institution": null, "state_code": "KA", "district_code": "KA_BENGALURU", "district": "Bengaluru", "lat": 12.9716, "lng": 77.5946, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"},
      {"kvk_id": "KA-MYS-01", "name": "KVK Mysuru", "host_institution": null, "state_code": "KA", "district_code": "KA_MYSURU", "district": "Mysuru", "lat": 12.2958, "lng": 76.6394, "phone": null, "soil_testing_lab": true, "coord_precision": "district_hq"}
    ]
  },
  "neighbours": {
    "MH": ["GJ", "MP", "KA"],
    "HR": ["PB", "RJ", "UP"],
    "PB": ["HR", "RJ"],
    "RJ": ["HR", "PB", "UP", "MP", "GJ"],
    "GJ": ["RJ", "MP", "MH"],
    "UP": ["HR", "RJ", "MP"],
    "MP": ["RJ", "UP", "GJ", "MH"],
    "KA": ["MH"]
  },
  "state_centroids": [
    {"state_code": "MH", "name_en": "Maharashtra", "name_hi": "महाराष्ट्र", "lat": 19.75, "lng": 75.71},
    {"state_code": "HR", "name_en": "Haryana", "name_hi": "हरियाणा", "lat": 29.06, "lng": 76.09},
    {"state_code": "PB", "name_en": "Punjab", "name_hi": "पंजाब", "lat": 31.15, "lng": 75.34},
    {"state_code": "RJ", "name_en": "Rajasthan", "name_hi": "राजस्थान", "lat": 27.02, "lng": 74.22},
    {"state_code": "GJ", "name_en": "Gujarat", "name_hi": "गुजरात", "lat": 22.26, "lng": 71.19},
    {"state_code": "UP", "name_en": "Uttar Pradesh", "name_hi": "उत्तर प्रदेश", "lat": 26.85, "lng": 80.91},
    {"state_code": "MP", "name_en": "Madhya Pradesh", "name_hi": "मध्य प्रदेश", "lat": 23.47, "lng": 77.95},
    {"state_code": "KA", "name_en": "Karnataka", "name_hi": "कर्नाटक", "lat": 15.32, "lng": 75.71}
  ],
  "bigha_conversion": {
    "HR": {"ha_per_bigha": 0.1012, "basis": "state_standard"},
    "PB": {"ha_per_bigha": 0.1012, "basis": "state_standard"},
    "RJ": {"ha_per_bigha": 0.2529, "basis": "state_standard"},
    "GJ": {"ha_per_bigha": 0.1618, "basis": "state_standard"},
    "DEFAULT": {"ha_per_bigha": 0.2529, "basis": "fallback_standard"}
  }
}
```

### 2.3 public/data/catalog_and_rules.json

Golden checks hold with these rows (02 §2.4.2): Preset A gross ₹1,26,800, Preset B gross ₹1,00,400, subsidy ₹61,875 and ₹38,160, KUSUM CFA ₹1,35,000 for 5 HP.

```json
{
  "meta": {
    "version": "1.0.0",
    "as_of": "2026-12-02",
    "source_note": "Seed prices, normative costs and KUSUM benchmark for demonstration. BIS references are indicative and must be verified against current BIS publications before release. States top up or vary scheme rates."
  },
  "hydraulic_constants": {
    "hw_c_by_material": {"pvc": 150, "hdpe": 150, "gi": 120, "unknown": 120},
    "pipe_inner_mm": {"32": 29.0, "40": 36.6, "50": 46.0, "63": 58.0, "75": 69.0, "90": 83.0, "110": 101.4},
    "efficiency_by_method": {"drip": 0.90, "sprinkler": 0.75},
    "system_flow_lph_per_ha": {"drip": 20000, "sprinkler": 14000},
    "availability_factor": 0.85,
    "fittings_allowance": 1.10,
    "velocity_limits_m_s": {"ok_max": 1.5, "high_max": 2.0},
    "friction_limits_m_per_100m": {"ok_max": 3.0, "marginal_max": 6.0},
    "run_spread_max_pct": 15,
    "min_q_lph": 500,
    "bucket_seconds": 15,
    "diesel_default_hours": 8,
    "zone_count_warn_above": 6,
    "reduce_area_step_ha": 0.05
  },
  "reuse_rules": {
    "starter_reuse": {"dol": "reuse_as_is", "star_delta": "reuse_as_is", "vfd": "reuse_as_is", "none": "replace", "unknown": "replace"},
    "mainline_material_reuse": {"pvc": "reuse_as_is", "hdpe": "reuse_as_is", "gi": "reuse_with_adapter", "unknown": "reuse_as_is"},
    "pump_reuse": "reuse_as_is",
    "pump_age_flag_years": 15,
    "pump_age_flag": "PUMP_AGE_HIGH",
    "starter_unknown_flag": "AUDIT_STARTER_UNKNOWN",
    "budget_very_low_flag": "AUDIT_BUDGET_VERY_LOW",
    "diesel_flag": "KUSUM_COMPONENT_B_CANDIDATE",
    "gateway": {"min_android_version": 8, "min_ram_gb": 1},
    "budget_bands_inr_per_ha": {"constrained_below": 40000, "comfortable_above": 100000}
  },
  "required_bom_rules": {
    "version": "1.0.0",
    "design_area_decimals": 2,
    "submain_step_m": 5,
    "submain_velocity_limit_m_s": 1.5,
    "submain_family": "PVC-SUB",
    "mainline_family": "PVC-MAIN",
    "valve_by_flow": [{"max_q_lph": 20000, "sku_id": "VLV-SOL-2"}, {"max_q_lph": null, "sku_id": "VLV-SOL-3"}],
    "filter_by_flow": [{"max_q_lph": 20000, "sku_id": "FLT-DISC-2"}, {"max_q_lph": null, "sku_id": "FLT-DISC-3"}],
    "methods": {
      "drip": {
        "lateral": {"sku_id": "DRP-LAT-16-1P6", "spacing_field": "row_spacing_m"},
        "head": null,
        "filter": true,
        "fittings": {"sku_id": "FIT-DRIP-LOT", "coverage_ha": 1.5}
      },
      "sprinkler": {
        "lateral": {"sku_id": "SPR-LAT-HDPE-40", "spacing_field": "sprinkler_grid_m"},
        "head": {"sku_id": "SPR-HEAD-12", "spacing_field": "sprinkler_grid_m"},
        "filter": false,
        "fittings": {"sku_id": "FIT-SPR-LOT", "coverage_ha": 5.0}
      }
    },
    "shared": ["CTL-ESP32-KIT", "ENC-CABLE-LOT"],
    "optional": [{"sku_id": "GW-ANDROID-KIT", "when": "not_gateway_qualified"}],
    "adapter_sku_gi": "ADP-GI-ADAPTER",
    "starter_sku_by_pump_type": {"electric_3phase": "STR-DOL-3PH", "electric_1phase": "STR-1PH"},
    "pump_price_inr_per_hp": {"electric_3phase": 9000, "electric_1phase": 8000, "diesel": 12000, "solar": 25000},
    "storage_sku": "TNK-STOR-1000L"
  },
  "catalog_prices": [
    {"sku_id": "DRP-LAT-16-1P6", "name_en": "Inline drip lateral 16 mm, 1.6 LPH @ 0.30 m", "name_hi": "इनलाइन ड्रिप लेटरल 16 मिमी, 1.6 LPH @ 0.30 मी", "unit": "m", "unit_price_inr": 4, "pack_size": 50, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 13488"},
    {"sku_id": "SPR-LAT-HDPE-40", "name_en": "HDPE sprinkler lateral 40 mm", "name_hi": "HDPE स्प्रिंकलर लेटरल 40 मिमी", "unit": "m", "unit_price_inr": 8, "pack_size": 10, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 14151"},
    {"sku_id": "SPR-HEAD-12", "name_en": "Sprinkler head (12 m grid)", "name_hi": "स्प्रिंकलर हेड (12 मी ग्रिड)", "unit": "pcs", "unit_price_inr": 100, "pack_size": 1, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 12232"},
    {"sku_id": "PVC-SUB-32", "name_en": "PVC submain 32 mm", "name_hi": "PVC सबमेन 32 मिमी", "unit": "m", "unit_price_inr": 55, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-SUB-40", "name_en": "PVC submain 40 mm", "name_hi": "PVC सबमेन 40 मिमी", "unit": "m", "unit_price_inr": 70, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-SUB-50", "name_en": "PVC submain 50 mm", "name_hi": "PVC सबमेन 50 मिमी", "unit": "m", "unit_price_inr": 95, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-SUB-63", "name_en": "PVC submain 63 mm", "name_hi": "PVC सबमेन 63 मिमी", "unit": "m", "unit_price_inr": 120, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-SUB-75", "name_en": "PVC submain 75 mm", "name_hi": "PVC सबमेन 75 मिमी", "unit": "m", "unit_price_inr": 140, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-SUB-90", "name_en": "PVC submain 90 mm", "name_hi": "PVC सबमेन 90 मिमी", "unit": "m", "unit_price_inr": 185, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-SUB-110", "name_en": "PVC submain 110 mm", "name_hi": "PVC सबमेन 110 मिमी", "unit": "m", "unit_price_inr": 260, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-32", "name_en": "PVC mainline 32 mm", "name_hi": "PVC मेनलाइन 32 मिमी", "unit": "m", "unit_price_inr": 55, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-40", "name_en": "PVC mainline 40 mm", "name_hi": "PVC मेनलाइन 40 मिमी", "unit": "m", "unit_price_inr": 70, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-50", "name_en": "PVC mainline 50 mm", "name_hi": "PVC मेनलाइन 50 मिमी", "unit": "m", "unit_price_inr": 95, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-63", "name_en": "PVC mainline 63 mm", "name_hi": "PVC मेनलाइन 63 मिमी", "unit": "m", "unit_price_inr": 120, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-75", "name_en": "PVC mainline 75 mm", "name_hi": "PVC मेनलाइन 75 मिमी", "unit": "m", "unit_price_inr": 140, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-90", "name_en": "PVC mainline 90 mm", "name_hi": "PVC मेनलाइन 90 मिमी", "unit": "m", "unit_price_inr": 185, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "PVC-MAIN-110", "name_en": "PVC mainline 110 mm", "name_hi": "PVC मेनलाइन 110 मिमी", "unit": "m", "unit_price_inr": 260, "pack_size": 6, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 4985"},
    {"sku_id": "FLT-DISC-2", "name_en": "Disc filter 2 inch, 120 mesh", "name_hi": "डिस्क फ़िल्टर 2 इंच, 120 मेश", "unit": "pcs", "unit_price_inr": 6500, "pack_size": 1, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 14743"},
    {"sku_id": "FLT-DISC-3", "name_en": "Disc filter 3 inch, 120 mesh", "name_hi": "डिस्क फ़िल्टर 3 इंच, 120 मेश", "unit": "pcs", "unit_price_inr": 9800, "pack_size": 1, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 14743"},
    {"sku_id": "FIT-DRIP-LOT", "name_en": "Take-offs, grommets, tees, end caps", "name_hi": "टेक-ऑफ़, ग्रोमेट, टी, एंड कैप", "unit": "lot", "unit_price_inr": 16750, "pack_size": 1, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 13488"},
    {"sku_id": "FIT-SPR-LOT", "name_en": "Sprinkler fittings lot (risers, couplers, tees)", "name_hi": "स्प्रिंकलर फिटिंग लॉट (राइज़र, कप्लर, टी)", "unit": "lot", "unit_price_inr": 12480, "pack_size": 1, "pmksy_eligible": true, "bis_required": true, "bis_standard_ref": "IS 14151"},
    {"sku_id": "VLV-SOL-2", "name_en": "Solenoid valve 2 inch", "name_hi": "सोलेनॉइड वाल्व 2 इंच", "unit": "pcs", "unit_price_inr": 2100, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "VLV-SOL-3", "name_en": "Solenoid valve 3 inch", "name_hi": "सोलेनॉइड वाल्व 3 इंच", "unit": "pcs", "unit_price_inr": 3800, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "CTL-ESP32-KIT", "name_en": "ESP32 node, CT current sensor, relay", "name_hi": "ESP32 नोड, CT करंट सेंसर, रिले", "unit": "pcs", "unit_price_inr": 4800, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "ENC-CABLE-LOT", "name_en": "Weatherproof enclosure and cabling", "name_hi": "मौसमरोधी बॉक्स और केबल", "unit": "lot", "unit_price_inr": 3200, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "GW-ANDROID-KIT", "name_en": "Gateway kit (phone mount, charger, cable)", "name_hi": "गेटवे किट (फ़ोन माउंट, चार्जर, केबल)", "unit": "pcs", "unit_price_inr": 2500, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "ADP-GI-ADAPTER", "name_en": "GI to PVC adapter", "name_hi": "GI से PVC अडैप्टर", "unit": "pcs", "unit_price_inr": 450, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "STR-DOL-3PH", "name_en": "DOL starter, 3-phase", "name_hi": "DOL स्टार्टर, 3-फेज़", "unit": "pcs", "unit_price_inr": 3200, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "STR-1PH", "name_en": "Starter, single-phase", "name_hi": "स्टार्टर, सिंगल-फेज़", "unit": "pcs", "unit_price_inr": 2800, "pack_size": 1, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null},
    {"sku_id": "TNK-STOR-1000L", "name_en": "Storage tank (per litre)", "name_hi": "भंडारण टैंक (प्रति लीटर)", "unit": "l", "unit_price_inr": 9, "pack_size": 1000, "pmksy_eligible": false, "bis_required": false, "bis_standard_ref": null}
  ],
  "pmksy_rates": {
    "small_marginal_max_ha": 2,
    "rate_small_marginal_pct": 55,
    "rate_other_pct": 45,
    "area_cap_ha": 5
  },
  "pmksy_normative_costs": [
    {"method": "drip", "key": "drip_row_crop", "normative_cost_inr_per_ha": 80000, "source_note": "Seed; indicative"},
    {"method": "sprinkler", "key": "sprinkler_portable", "normative_cost_inr_per_ha": 28000, "source_note": "Seed; indicative"}
  ],
  "kusum_rules": {
    "component_c": {"requires_pump_types": ["electric_3phase", "electric_1phase"], "title_en": "Solarisation of an existing grid pump", "title_hi": "मौजूदा ग्रिड पंप का सोलरीकरण"},
    "component_b": {"matches_pump_types": ["diesel"], "matches_power_sources": ["diesel", "solar_standalone"], "title_en": "Standalone solar pump", "title_hi": "स्टैंडअलोन सोलर पंप"},
    "cfa_hp_cap": 7.5,
    "cfa_central_pct": 30,
    "benchmark_inr_per_hp": 90000,
    "note_en": "State share and farmer share vary by state; check your state nodal agency and its open windows.",
    "note_hi": "राज्य और किसान का हिस्सा राज्य अनुसार बदलता है; अपने राज्य की नोडल एजेंसी और खुली खिड़कियाँ जाँचें।",
    "state_windows": {}
  }
}
```

### 2.4 public/data/i18n.json

Rules:

- Keys are dotted flat strings.
- `code.<CODE>` strings carry every domain-reject code and the main warnings (R17).
- Numbers inside UI strings come only from `{placeholders}` filled by plain substitution.
- `sim.dry_run_banner` is the bilingual red banner (02 §4.2).
- `copilot_faq` placeholders are limited to: `area_ha`, `zone_count`, `zone_area_ha`, `zone_run_minutes`, `total_run_minutes`, `q_lph`, `gross_inr`, `pmksy_subsidy_inr`, `net_payable_inr`, `subsidy_rate_pct`, `rated_current_a`, `dry_run_threshold_a`, `dry_run_confirm_s`.

```json
{
  "en": {
    "app.title": "Khet-OS",
    "app.tagline": "Plan your irrigation. Buy only what is missing.",
    "lang.toggle": "हिन्दी",
    "help.open": "Help",
    "common.back": "Back",
    "common.next": "Next",
    "common.save": "Save",
    "common.retry": "Try again",
    "common.reset": "Reset",
    "common.preview": "preview",
    "common.estimated_weather": "Estimated weather",
    "common.offline_banner": "You are offline. Showing your last verified result.",
    "common.indicative": "Indicative; confirm with your state agriculture or horticulture department and dealer.",
    "common.ha": "ha",
    "common.acres": "acres",
    "common.bigha": "bigha",
    "stage.1.title": "Plot and crop",
    "stage.2.title": "Soil and KVK",
    "stage.3.title": "What you already have",
    "stage.4.title": "Water and pipes",
    "stage.5.title": "Subsidy and cost",
    "stage.6.title": "Execution plan",
    "stage.jump": "Jump to stage",
    "gate.title": "Confirm on the ground",
    "gate.confirm": "Confirm and continue",
    "gate.still_correct": "Still correct",
    "gate.locked_hint": "Finish the previous step first.",
    "gate.status.locked": "Locked",
    "gate.status.active": "In progress",
    "gate.status.awaiting_hitl": "Needs your confirmation",
    "gate.status.passed": "Verified",
    "gate.status.rejected": "Needs a fix",
    "gate.status.invalidated": "Please re-confirm",
    "gate.mode.on_site": "Verified on site",
    "gate.mode.remote_attested": "Confirmed remotely (reduced confidence)",
    "gate.mode.preset_attested": "Demo preset",
    "gate.mode.electrician_signed": "Signed by electrician",
    "check.boundary_matches_field": "I looked at the satellite outline and it matches my field bunds.",
    "check.crop_and_sowing_confirmed": "The crop and sowing date are correct.",
    "check.area_reasonable_confirmed": "The area in hectares, acres and bigha looks right.",
    "check.kvk_reviewed": "I have seen the three KVKs with phone and distance.",
    "check.sampling_guide_understood": "I have read the zig-zag soil sampling guide.",
    "check.soil_values_copied_from_card": "The numbers match my printed Soil Health Card.",
    "check.provisional_acknowledged": "I understand this is a district average, not my soil.",
    "check.inventory_physically_seen": "I walked to each item and checked it myself.",
    "check.pump_nameplate_read": "I read the HP from the pump nameplate.",
    "check.pipe_measured": "I read the pipe size from its marking and measured the length.",
    "check.spare_phone_tested": "The spare phone switches on and opens the browser.",
    "check.bucket_test_physically_done": "I did the bucket test with the pump running.",
    "check.pipe_measurements_confirmed": "I walked or measured the distance and read the pipe marking.",
    "check.power_hours_confirmed": "The power hours match the real supply at my farm.",
    "check.dealer_quote_obtained": "I have seen a real dealer quote, or I accept the catalog estimate.",
    "check.bis_marks_verified": "I saw the ISI/BIS mark on the pipes and emitters.",
    "check.net_payable_accepted": "I have seen Gross, Subsidy and Net side by side.",
    "check.handover_cards_shared": "I printed or shared both cards.",
    "check.earthing_verified": "The electrician confirmed earthing.",
    "check.ct_sensor_and_relay_installed": "The current sensor and relay are installed as per the card.",
    "check.live_cutoff_test_done": "The real controller cut the pump in a safe, supervised test.",
    "preset.bar_title": "Demo presets",
    "preset.a": "Preset A: Nashik 1.5 ha onion",
    "preset.b": "Preset B: Karnal 3.2 ha wheat",
    "preset.c": "Preset C: Jalna 0.8 ha tomato, diesel",
    "preset.banner": "DEMO PRESET",
    "plot.use_location": "Use my location",
    "plot.undo": "Undo",
    "plot.clear": "Clear",
    "plot.draw_hint": "Tap the map to drop a pin, then tap each corner of your field.",
    "plot.factor_used": "Bigha factor used: {factor} ha per bigha",
    "plot.crop": "Crop",
    "plot.sowing_date": "Sowing or transplanting date",
    "soil.mode.shc_card": "I have a Soil Health Card",
    "soil.mode.district_baseline": "Use district average for now",
    "soil.provisional_banner": "Provisional: this is a district average, not your soil.",
    "soil.protocol.1": "Take samples from 0 to 15 cm depth.",
    "soil.protocol.2": "Dig a V-shaped cut and take a thin slice from the side.",
    "soil.protocol.3": "Avoid bunds, manure heaps, trees and wet patches.",
    "soil.protocol.4": "Mix all points on a clean plastic sheet.",
    "soil.protocol.5": "Quarter the heap down to about 500 g.",
    "soil.protocol.6": "Label with name, plot and date, then give it to the KVK.",
    "kvk.call": "Call",
    "kvk.directions": "Directions",
    "kvk.phone_missing": "Phone not listed",
    "kvk.approximate": "Approximate location",
    "kvk.distance": "{km} km away",
    "audit.budget": "Your budget (INR)",
    "audit.comfort": "How comfortable are you with smartphones?",
    "audit.has_pump": "I have a pump",
    "audit.has_mainline": "I have a main pipe",
    "audit.has_filter": "I have a filter",
    "audit.has_spare_phone": "I have a spare Android phone",
    "hyd.bucket_start": "Start 15-second test",
    "hyd.bucket_save": "Save run",
    "hyd.bucket_hint": "Open the flow into your container with the pump running. Read the litres collected.",
    "hyd.flow": "Measured flow: {q_lph} litres per hour",
    "sub.gross": "Gross cost",
    "sub.subsidy": "Subsidy",
    "sub.net": "You pay",
    "sub.kusum": "Solar pump support (PM-KUSUM)",
    "plan.zones": "Zones",
    "plan.delta_bom": "What to buy",
    "plan.reused": "You keep these (do not buy)",
    "plan.optional": "Optional extras",
    "plan.schedule": "7-day plan",
    "plan.print": "Print",
    "plan.share": "Share on WhatsApp",
    "plan.commissioned": "Commissioned",
    "card.mandi": "Mandi card",
    "card.electrician": "Electrician card",
    "card.safety": "Only a licensed electrician should work on the pump panel.",
    "card.bis": "ISI/BIS mark is compulsory on all pipes and emitters.",
    "sim.title": "ESP32 simulator",
    "sim.start": "Start",
    "sim.stop": "Stop",
    "sim.next_zone": "Next zone",
    "sim.speed": "Speed",
    "sim.inject_dry_run": "Dry-run pump fault",
    "sim.reset": "Reset",
    "sim.cooldown": "Reset available in {s} s",
    "sim.dry_run_banner": "DRY RUN detected: pump switched OFF. सूखा चलना पकड़ा गया: पंप बंद किया गया।",
    "copilot.title": "Field Co-Pilot",
    "copilot.placeholder": "Ask about your plan",
    "copilot.ask": "Ask",
    "copilot.read_only": "Available after your plan is compiled.",
    "copilot.fallback_note": "Showing a standard summary of your plan.",
    "copilot.faq_offline": "Offline answers from your saved plan.",
    "code.PLOT_POLYGON_SELF_INTERSECT": "Your outline crosses itself. Undo and redraw the corner.",
    "code.PLOT_POLYGON_TOO_FEW_POINTS": "Add more corners to outline the field.",
    "code.PLOT_POLYGON_TOO_MANY_POINTS": "Too many corners. Use at most 50.",
    "code.PLOT_AREA_TOO_SMALL": "Draw the full field.",
    "code.PLOT_AREA_TOO_LARGE": "This version supports plots up to 10 ha.",
    "code.PLOT_PIN_OUTSIDE_POLYGON": "The pin is outside your field. Move pin to centre.",
    "code.PLOT_OUTSIDE_INDIA": "This location is outside India.",
    "code.CROP_CYCLE_COMPLETED": "This crop cycle has ended. Correct the sowing date.",
    "code.CROP_SOWING_TOO_FAR_FUTURE": "Sowing date is more than 90 days away.",
    "code.WEATHER_FETCH_FAILED": "Weather service unavailable. Using estimated weather.",
    "code.GPS_LOW_ACCURACY": "GPS is not accurate enough. You can confirm remotely.",
    "code.OFFLINE_AREA_PREVIEW": "Offline: area shown is a preview until the server confirms.",
    "code.BORDER_STATE_AMBIGUOUS": "You are near a state border. Please check the state.",
    "code.KVK_ALL_FAR": "The nearest KVK is over 100 km away. Try a district soil lab or Krishi office.",
    "code.SOIL_VALUE_OUT_OF_RANGE": "A soil value looks wrong. Check the units on your card.",
    "code.SOIL_SHC_INCOMPLETE": "All six soil values are needed, or use the district average.",
    "code.SOIL_BASELINE_NOT_FOUND": "No district average found. Enter your Soil Health Card values.",
    "code.SOIL_SHC_FUTURE_DATE": "The card date is in the future.",
    "code.HIGH_EC_FOR_CROP": "Soil salinity is high for this crop. Flush the drip lines regularly.",
    "code.ALKALINE_FLUSHING_ADVISED": "Soil is alkaline. Flushing is advised.",
    "code.STALE_SHC": "Your Soil Health Card is more than 3 years old.",
    "code.LOW_OC_MULCH_ADVISED": "Organic carbon is low. Mulching is advised.",
    "code.AUDIT_PUMP_HP_INVALID": "Pump HP must be between 0.5 and 15 in steps of 0.5.",
    "code.AUDIT_PIPE_DIAMETER_NONSTANDARD": "Choose a standard pipe size.",
    "code.AUDIT_PUMP_TYPE_NONE_WITH_PRESENT": "You marked a pump as present, so choose its type.",
    "code.AUDIT_FIELD_REQUIRED": "Please fill in all details for the items you have.",
    "code.AUDIT_STARTER_UNKNOWN": "Starter unknown. An electrician must check it.",
    "code.AUDIT_BUDGET_ZERO": "Enter a budget of at least 1,000.",
    "code.AUDIT_BUDGET_VERY_LOW": "Phased installation is likely.",
    "code.AUDIT_SPARE_PHONE_TOO_OLD": "The spare phone is too old to act as a gateway. The controller still works alone.",
    "code.PUMP_AGE_HIGH": "The pump is old. Efficiency may be low.",
    "code.HYD_BUCKET_OVERFLOW_SUSPECTED": "The reading is as large as the container. Use a bigger container.",
    "code.HYD_BUCKET_INCONSISTENT": "The runs differ too much. Repeat the test.",
    "code.HYD_BUCKET_TOO_FEW_RUNS": "Do at least 2 runs.",
    "code.HYD_FLOW_TOO_LOW": "Flow is too low. Check pump priming, foot valve and suction lift.",
    "code.HYD_VELOCITY_EXCESSIVE": "Water speed in the pipe is too high. A larger pipe is advised.",
    "code.HYD_FRICTION_HIGH": "Pipe loses too much pressure. A larger pipe is required.",
    "code.HYD_FRICTION_MARGINAL": "Pipe loses some pressure. A larger pipe is optional.",
    "code.HYD_WATER_DEFICIT": "Your pump cannot meet peak demand. Choose how to handle the deficit.",
    "code.HYD_ZONES_EXCESSIVE": "Plot is too large for this pump. Consider a second source.",
    "code.HYD_POWER_HOURS_INVALID": "Power hours must be between 0.5 and 24.",
    "code.HYD_DIESEL_HOURS_MISSING": "Run hours were blank. 8 hours assumed, please confirm.",
    "code.HYD_PUMP_ABSENT_NO_PLAN": "You have no pump. Enter the planned pump HP.",
    "code.HYD_PUMP_HP_INVALID": "Pump HP must be between 0.5 and 15 in steps of 0.5.",
    "code.HYD_OFFLINE_NO_RECOMPUTE": "Offline: showing the last verified result.",
    "code.SUB_AREA_OVER_CAP": "Subsidy applies to the first 5 ha only.",
    "code.SUB_QUOTE_ABOVE_CAP": "Part of the quote is above the subsidy cap and is not subsidised.",
    "code.SUB_BIS_NOT_VERIFIED": "PMKSY needs BIS-certified parts. Verify the BIS mark first.",
    "code.SUB_DOCS_INCOMPLETE": "Some subsidy documents are missing.",
    "code.SUB_NOT_AFFORDABLE": "The net amount is above your budget. Zone-by-zone phasing is offered.",
    "code.SUB_KUSUM_NOT_ELIGIBLE": "Not eligible for PM-KUSUM support with these details.",
    "code.SUB_KUSUM_STATE_CLOSED": "Check your state portal for open windows.",
    "code.PLAN_UPSTREAM_INVALIDATED": "An earlier step changed. Re-confirm it to continue.",
    "code.PLAN_SPLITTER_UNEVEN": "Could not split the plot into equal zones. Redraw the outline.",
    "code.PLAN_ZONE_COUNT_MISMATCH": "Zone count mismatch. Please report this.",
    "code.PLAN_NOT_COMPILED": "Compile your plan first.",
    "code.PLAN_BUDGET_EXCEEDED": "Net cost is above your budget. Install zone by zone.",
    "code.PLAN_PHASE_ONE_ONLY": "This plan covers the chosen zones only.",
    "code.PLAN_BOM_EMPTY": "Nothing to buy: you already have everything.",
    "code.SIM_PROFILE_UNAVAILABLE": "The simulator needs one online visit to load its profile.",
    "code.CARD_PRINT_UNSUPPORTED": "Printing is not supported here. Share as text instead.",
    "code.PAYLOAD_TOO_LARGE": "The plan is large. Some details are paged.",
    "code.GATE_UPSTREAM_LOCKED": "Finish the earlier step first.",
    "code.GATE_NOT_AWAITING": "This step is not waiting for confirmation.",
    "code.GATE_STALE_INPUT": "Your inputs changed. Reload and confirm again.",
    "code.GATE_CHECKS_INCOMPLETE": "Tick every physical check to continue.",
    "code.SYNC_STALE_WRITE": "A newer version exists on the server. Showing the newer one.",
    "code.OFFLINE_NO_RECOMPUTE": "You are offline. Showing your last verified result.",
    "code.COPILOT_TIMEOUT": "The assistant is slow. Showing a standard summary.",
    "code.COPILOT_NUMERIC_LEAK_BLOCKED": "Showing a verified summary of your plan.",
    "code.COPILOT_RATE_LIMITED": "10 questions per hour reached. Try later.",
    "code.COPILOT_NO_VERIFIED_SUMMARY": "Compile your plan first.",
    "code.REQUEST_VALIDATION_FAILED": "One or more values are invalid.",
    "code.SESSION_HEADERS_MISSING": "Session information is missing. Reload the app."
  },
  "hi": {
    "app.title": "खेत-OS",
    "app.tagline": "अपनी सिंचाई की योजना बनाएँ। केवल वही खरीदें जो कम है।",
    "lang.toggle": "English",
    "help.open": "मदद",
    "common.back": "पीछे",
    "common.next": "आगे",
    "common.save": "सहेजें",
    "common.retry": "फिर कोशिश करें",
    "common.reset": "रीसेट",
    "common.preview": "पूर्वावलोकन",
    "common.estimated_weather": "अनुमानित मौसम",
    "common.offline_banner": "आप ऑफ़लाइन हैं। आखिरी सत्यापित नतीजा दिखाया जा रहा है।",
    "common.indicative": "अनुमानित; अपने राज्य के कृषि या बागवानी विभाग और डीलर से पुष्टि करें।",
    "common.ha": "हे.",
    "common.acres": "एकड़",
    "common.bigha": "बीघा",
    "stage.1.title": "खेत और फसल",
    "stage.2.title": "मिट्टी और KVK",
    "stage.3.title": "आपके पास पहले से क्या है",
    "stage.4.title": "पानी और पाइप",
    "stage.5.title": "सब्सिडी और लागत",
    "stage.6.title": "अमल की योजना",
    "stage.jump": "चरण पर जाएँ",
    "gate.title": "खेत पर जाकर पुष्टि करें",
    "gate.confirm": "पुष्टि करें और आगे बढ़ें",
    "gate.still_correct": "अब भी सही है",
    "gate.locked_hint": "पहले पिछला चरण पूरा करें।",
    "gate.status.locked": "बंद",
    "gate.status.active": "जारी",
    "gate.status.awaiting_hitl": "आपकी पुष्टि चाहिए",
    "gate.status.passed": "सत्यापित",
    "gate.status.rejected": "सुधार चाहिए",
    "gate.status.invalidated": "कृपया दोबारा पुष्टि करें",
    "gate.mode.on_site": "मौके पर सत्यापित",
    "gate.mode.remote_attested": "दूर से पुष्टि (कम भरोसा)",
    "gate.mode.preset_attested": "डेमो प्रीसेट",
    "gate.mode.electrician_signed": "इलेक्ट्रीशियन द्वारा हस्ताक्षरित",
    "check.boundary_matches_field": "मैंने सैटेलाइट घेरा देखा और वह मेरे खेत की मेड़ से मिलता है।",
    "check.crop_and_sowing_confirmed": "फसल और बुवाई की तारीख सही है।",
    "check.area_reasonable_confirmed": "हेक्टेयर, एकड़ और बीघा में क्षेत्रफल सही लग रहा है।",
    "check.kvk_reviewed": "मैंने तीनों KVK फ़ोन और दूरी के साथ देखे हैं।",
    "check.sampling_guide_understood": "मैंने ज़िग-ज़ैग मिट्टी नमूना गाइड पढ़ ली है।",
    "check.soil_values_copied_from_card": "संख्याएँ मेरे छपे हुए मृदा स्वास्थ्य कार्ड से मिलती हैं।",
    "check.provisional_acknowledged": "मैं समझता हूँ कि यह ज़िले का औसत है, मेरी मिट्टी नहीं।",
    "check.inventory_physically_seen": "मैं हर चीज़ तक गया और खुद जाँची।",
    "check.pump_nameplate_read": "मैंने पंप की नेमप्लेट से HP पढ़ा।",
    "check.pipe_measured": "मैंने पाइप पर छपा आकार पढ़ा और लंबाई नापी।",
    "check.spare_phone_tested": "अतिरिक्त फ़ोन चालू होता है और ब्राउज़र खुलता है।",
    "check.bucket_test_physically_done": "मैंने पंप चलाकर बाल्टी टेस्ट किया।",
    "check.pipe_measurements_confirmed": "मैंने दूरी नापी या पैदल मापी और पाइप का निशान पढ़ा।",
    "check.power_hours_confirmed": "बिजली के घंटे मेरे खेत की असली आपूर्ति से मिलते हैं।",
    "check.dealer_quote_obtained": "मैंने असली डीलर कोटेशन देखा है, या मैं कैटलॉग अनुमान मानता हूँ।",
    "check.bis_marks_verified": "मैंने पाइप और एमिटर पर ISI/BIS मार्क देखा।",
    "check.net_payable_accepted": "मैंने कुल, सब्सिडी और शुद्ध राशि साथ-साथ देखी।",
    "check.handover_cards_shared": "मैंने दोनों कार्ड प्रिंट या शेयर किए।",
    "check.earthing_verified": "इलेक्ट्रीशियन ने अर्थिंग की पुष्टि की।",
    "check.ct_sensor_and_relay_installed": "करंट सेंसर और रिले कार्ड के अनुसार लगाए गए हैं।",
    "check.live_cutoff_test_done": "असली कंट्रोलर ने सुरक्षित निगरानी में पंप बंद किया।",
    "preset.bar_title": "डेमो प्रीसेट",
    "preset.a": "प्रीसेट A: नाशिक 1.5 हे. प्याज",
    "preset.b": "प्रीसेट B: करनाल 3.2 हे. गेहूँ",
    "preset.c": "प्रीसेट C: जालना 0.8 हे. टमाटर, डीज़ल",
    "preset.banner": "डेमो प्रीसेट",
    "plot.use_location": "मेरी लोकेशन इस्तेमाल करें",
    "plot.undo": "पूर्ववत",
    "plot.clear": "मिटाएँ",
    "plot.draw_hint": "पिन लगाने के लिए नक्शे को छुएँ, फिर खेत का हर कोना छुएँ।",
    "plot.factor_used": "इस्तेमाल हुआ बीघा गुणक: {factor} हे. प्रति बीघा",
    "plot.crop": "फसल",
    "plot.sowing_date": "बुवाई या रोपाई की तारीख",
    "soil.mode.shc_card": "मेरे पास मृदा स्वास्थ्य कार्ड है",
    "soil.mode.district_baseline": "अभी ज़िले का औसत इस्तेमाल करें",
    "soil.provisional_banner": "अस्थायी: यह ज़िले का औसत है, आपकी मिट्टी नहीं।",
    "soil.protocol.1": "0 से 15 सेमी गहराई से नमूना लें।",
    "soil.protocol.2": "V आकार का गड्ढा खोदें और किनारे से पतली परत लें।",
    "soil.protocol.3": "मेड़, खाद के ढेर, पेड़ और गीली जगह से बचें।",
    "soil.protocol.4": "सभी बिंदुओं की मिट्टी साफ़ प्लास्टिक पर मिलाएँ।",
    "soil.protocol.5": "ढेर को चौथाई करते हुए लगभग 500 ग्राम तक घटाएँ।",
    "soil.protocol.6": "नाम, खेत और तारीख लिखकर KVK को दें।",
    "kvk.call": "कॉल करें",
    "kvk.directions": "रास्ता",
    "kvk.phone_missing": "फ़ोन सूचीबद्ध नहीं",
    "kvk.approximate": "अनुमानित स्थान",
    "kvk.distance": "{km} किमी दूर",
    "audit.budget": "आपका बजट (रुपये)",
    "audit.comfort": "आप स्मार्टफ़ोन में कितने सहज हैं?",
    "audit.has_pump": "मेरे पास पंप है",
    "audit.has_mainline": "मेरे पास मुख्य पाइप है",
    "audit.has_filter": "मेरे पास फ़िल्टर है",
    "audit.has_spare_phone": "मेरे पास अतिरिक्त एंड्रॉइड फ़ोन है",
    "hyd.bucket_start": "15 सेकंड का टेस्ट शुरू करें",
    "hyd.bucket_save": "रन सहेजें",
    "hyd.bucket_hint": "पंप चलाकर पानी अपने बर्तन में लें। भरे हुए लीटर पढ़ें।",
    "hyd.flow": "मापा गया बहाव: {q_lph} लीटर प्रति घंटा",
    "sub.gross": "कुल लागत",
    "sub.subsidy": "सब्सिडी",
    "sub.net": "आपका भुगतान",
    "sub.kusum": "सोलर पंप सहायता (PM-KUSUM)",
    "plan.zones": "ज़ोन",
    "plan.delta_bom": "क्या खरीदें",
    "plan.reused": "ये आपके पास हैं (न खरीदें)",
    "plan.optional": "वैकल्पिक सामान",
    "plan.schedule": "7 दिन की योजना",
    "plan.print": "प्रिंट",
    "plan.share": "WhatsApp पर भेजें",
    "plan.commissioned": "चालू किया गया",
    "card.mandi": "मंडी कार्ड",
    "card.electrician": "इलेक्ट्रीशियन कार्ड",
    "card.safety": "केवल लाइसेंसधारी इलेक्ट्रीशियन ही पंप पैनल पर काम करे।",
    "card.bis": "सभी पाइप और एमिटर पर ISI/BIS मार्क अनिवार्य है।",
    "sim.title": "ESP32 सिमुलेटर",
    "sim.start": "शुरू",
    "sim.stop": "रोकें",
    "sim.next_zone": "अगला ज़ोन",
    "sim.speed": "गति",
    "sim.inject_dry_run": "पंप सूखा चलने की खराबी",
    "sim.reset": "रीसेट",
    "sim.cooldown": "{s} सेकंड में रीसेट होगा",
    "sim.dry_run_banner": "DRY RUN detected: pump switched OFF. सूखा चलना पकड़ा गया: पंप बंद किया गया।",
    "copilot.title": "खेत सहायक",
    "copilot.placeholder": "अपनी योजना के बारे में पूछें",
    "copilot.ask": "पूछें",
    "copilot.read_only": "योजना तैयार होने के बाद उपलब्ध।",
    "copilot.fallback_note": "आपकी योजना का मानक सारांश दिखाया जा रहा है।",
    "copilot.faq_offline": "आपकी सहेजी योजना से ऑफ़लाइन जवाब।",
    "code.PLOT_POLYGON_SELF_INTERSECT": "आपका घेरा खुद को काट रहा है। पूर्ववत करके कोना दोबारा बनाएँ।",
    "code.PLOT_POLYGON_TOO_FEW_POINTS": "खेत का घेरा बनाने के लिए और कोने जोड़ें।",
    "code.PLOT_POLYGON_TOO_MANY_POINTS": "कोने बहुत ज़्यादा हैं। अधिकतम 50 रखें।",
    "code.PLOT_AREA_TOO_SMALL": "पूरा खेत बनाएँ।",
    "code.PLOT_AREA_TOO_LARGE": "यह संस्करण 10 हे. तक के खेत के लिए है।",
    "code.PLOT_PIN_OUTSIDE_POLYGON": "पिन आपके खेत के बाहर है। पिन को केंद्र में लाएँ।",
    "code.PLOT_OUTSIDE_INDIA": "यह स्थान भारत के बाहर है।",
    "code.CROP_CYCLE_COMPLETED": "यह फसल चक्र खत्म हो चुका है। बुवाई की तारीख सुधारें।",
    "code.CROP_SOWING_TOO_FAR_FUTURE": "बुवाई की तारीख 90 दिन से ज़्यादा दूर है।",
    "code.WEATHER_FETCH_FAILED": "मौसम सेवा उपलब्ध नहीं। अनुमानित मौसम इस्तेमाल हो रहा है।",
    "code.GPS_LOW_ACCURACY": "GPS पर्याप्त सटीक नहीं है। आप दूर से पुष्टि कर सकते हैं।",
    "code.OFFLINE_AREA_PREVIEW": "ऑफ़लाइन: दिखाया गया क्षेत्रफल सर्वर की पुष्टि तक पूर्वावलोकन है।",
    "code.BORDER_STATE_AMBIGUOUS": "आप राज्य की सीमा के पास हैं। कृपया राज्य जाँचें।",
    "code.KVK_ALL_FAR": "सबसे नज़दीकी KVK 100 किमी से दूर है। ज़िला मृदा प्रयोगशाला या कृषि कार्यालय आज़माएँ।",
    "code.SOIL_VALUE_OUT_OF_RANGE": "मिट्टी का कोई मान गलत लगता है। कार्ड की इकाइयाँ जाँचें।",
    "code.SOIL_SHC_INCOMPLETE": "छहों मिट्टी मान चाहिए, या ज़िले का औसत इस्तेमाल करें।",
    "code.SOIL_BASELINE_NOT_FOUND": "ज़िले का औसत नहीं मिला। मृदा स्वास्थ्य कार्ड के मान भरें।",
    "code.SOIL_SHC_FUTURE_DATE": "कार्ड की तारीख भविष्य की है।",
    "code.HIGH_EC_FOR_CROP": "इस फसल के लिए मिट्टी की लवणता अधिक है। ड्रिप लाइनों को नियमित धोएँ।",
    "code.ALKALINE_FLUSHING_ADVISED": "मिट्टी क्षारीय है। धुलाई की सलाह है।",
    "code.STALE_SHC": "आपका मृदा स्वास्थ्य कार्ड 3 साल से पुराना है।",
    "code.LOW_OC_MULCH_ADVISED": "जैविक कार्बन कम है। मल्चिंग की सलाह है।",
    "code.AUDIT_PUMP_HP_INVALID": "पंप HP 0.5 से 15 के बीच, 0.5 के चरण में होना चाहिए।",
    "code.AUDIT_PIPE_DIAMETER_NONSTANDARD": "पाइप का मानक आकार चुनें।",
    "code.AUDIT_PUMP_TYPE_NONE_WITH_PRESENT": "आपने पंप मौजूद बताया है, इसलिए उसका प्रकार चुनें।",
    "code.AUDIT_FIELD_REQUIRED": "जो चीज़ें आपके पास हैं उनकी पूरी जानकारी भरें।",
    "code.AUDIT_STARTER_UNKNOWN": "स्टार्टर अज्ञात है। इलेक्ट्रीशियन को जाँचना होगा।",
    "code.AUDIT_BUDGET_ZERO": "कम से कम 1,000 का बजट भरें।",
    "code.AUDIT_BUDGET_VERY_LOW": "चरणबद्ध स्थापना की संभावना है।",
    "code.AUDIT_SPARE_PHONE_TOO_OLD": "अतिरिक्त फ़ोन गेटवे के लिए बहुत पुराना है। कंट्रोलर अकेले भी काम करता है।",
    "code.PUMP_AGE_HIGH": "पंप पुराना है। दक्षता कम हो सकती है।",
    "code.HYD_BUCKET_OVERFLOW_SUSPECTED": "रीडिंग बर्तन जितनी बड़ी है। बड़ा बर्तन इस्तेमाल करें।",
    "code.HYD_BUCKET_INCONSISTENT": "रन आपस में बहुत अलग हैं। टेस्ट दोहराएँ।",
    "code.HYD_BUCKET_TOO_FEW_RUNS": "कम से कम 2 रन करें।",
    "code.HYD_FLOW_TOO_LOW": "बहाव बहुत कम है। पंप प्राइमिंग, फुट वाल्व और सक्शन लिफ़्ट जाँचें।",
    "code.HYD_VELOCITY_EXCESSIVE": "पाइप में पानी की गति बहुत ज़्यादा है। बड़ा पाइप सुझाया जाता है।",
    "code.HYD_FRICTION_HIGH": "पाइप में दबाव बहुत घटता है। बड़ा पाइप ज़रूरी है।",
    "code.HYD_FRICTION_MARGINAL": "पाइप में कुछ दबाव घटता है। बड़ा पाइप वैकल्पिक है।",
    "code.HYD_WATER_DEFICIT": "आपका पंप अधिकतम माँग पूरी नहीं कर सकता। कमी से निपटने का तरीका चुनें।",
    "code.HYD_ZONES_EXCESSIVE": "इस पंप के लिए खेत बहुत बड़ा है। दूसरा स्रोत सोचें।",
    "code.HYD_POWER_HOURS_INVALID": "बिजली के घंटे 0.5 से 24 के बीच होने चाहिए।",
    "code.HYD_DIESEL_HOURS_MISSING": "चलने के घंटे खाली थे। 8 घंटे माने गए हैं, कृपया पुष्टि करें।",
    "code.HYD_PUMP_ABSENT_NO_PLAN": "आपके पास पंप नहीं है। प्रस्तावित पंप का HP भरें।",
    "code.HYD_PUMP_HP_INVALID": "पंप HP 0.5 से 15 के बीच, 0.5 के चरण में होना चाहिए।",
    "code.HYD_OFFLINE_NO_RECOMPUTE": "ऑफ़लाइन: आखिरी सत्यापित नतीजा दिखाया जा रहा है।",
    "code.SUB_AREA_OVER_CAP": "सब्सिडी केवल पहले 5 हे. पर लागू है।",
    "code.SUB_QUOTE_ABOVE_CAP": "कोटेशन का एक हिस्सा सब्सिडी सीमा से ऊपर है और सब्सिडी के बिना रहेगा।",
    "code.SUB_BIS_NOT_VERIFIED": "PMKSY को BIS प्रमाणित सामान चाहिए। पहले BIS मार्क जाँचें।",
    "code.SUB_DOCS_INCOMPLETE": "कुछ सब्सिडी दस्तावेज़ कम हैं।",
    "code.SUB_NOT_AFFORDABLE": "शुद्ध राशि आपके बजट से ज़्यादा है। ज़ोन-दर-ज़ोन चरणबद्ध स्थापना सुझाई गई है।",
    "code.SUB_KUSUM_NOT_ELIGIBLE": "इन जानकारियों के साथ PM-KUSUM सहायता के पात्र नहीं।",
    "code.SUB_KUSUM_STATE_CLOSED": "खुली खिड़कियों के लिए अपने राज्य का पोर्टल देखें।",
    "code.PLAN_UPSTREAM_INVALIDATED": "पिछला चरण बदला है। आगे बढ़ने के लिए उसे दोबारा पुष्ट करें।",
    "code.PLAN_SPLITTER_UNEVEN": "खेत को बराबर ज़ोन में नहीं बाँट सके। घेरा दोबारा बनाएँ।",
    "code.PLAN_ZONE_COUNT_MISMATCH": "ज़ोन की संख्या मेल नहीं खाती। कृपया इसकी सूचना दें।",
    "code.PLAN_NOT_COMPILED": "पहले अपनी योजना तैयार करें।",
    "code.PLAN_BUDGET_EXCEEDED": "शुद्ध लागत आपके बजट से ज़्यादा है। ज़ोन-दर-ज़ोन लगाएँ।",
    "code.PLAN_PHASE_ONE_ONLY": "यह योजना केवल चुने हुए ज़ोन के लिए है।",
    "code.PLAN_BOM_EMPTY": "खरीदने को कुछ नहीं: सब कुछ आपके पास है।",
    "code.SIM_PROFILE_UNAVAILABLE": "सिमुलेटर की प्रोफ़ाइल लोड करने के लिए एक बार ऑनलाइन आना होगा।",
    "code.CARD_PRINT_UNSUPPORTED": "यहाँ प्रिंट समर्थित नहीं है। टेक्स्ट के रूप में शेयर करें।",
    "code.PAYLOAD_TOO_LARGE": "योजना बड़ी है। कुछ जानकारी पन्नों में दिखाई गई है।",
    "code.GATE_UPSTREAM_LOCKED": "पहले पिछला चरण पूरा करें।",
    "code.GATE_NOT_AWAITING": "यह चरण पुष्टि की प्रतीक्षा में नहीं है।",
    "code.GATE_STALE_INPUT": "आपकी जानकारी बदल गई है। दोबारा लोड करके पुष्टि करें।",
    "code.GATE_CHECKS_INCOMPLETE": "आगे बढ़ने के लिए हर भौतिक जाँच पर निशान लगाएँ।",
    "code.SYNC_STALE_WRITE": "सर्वर पर नया संस्करण है। नया संस्करण दिखाया जा रहा है।",
    "code.OFFLINE_NO_RECOMPUTE": "आप ऑफ़लाइन हैं। आखिरी सत्यापित नतीजा दिखाया जा रहा है।",
    "code.COPILOT_TIMEOUT": "सहायक धीमा है। मानक सारांश दिखाया जा रहा है।",
    "code.COPILOT_NUMERIC_LEAK_BLOCKED": "आपकी योजना का सत्यापित सारांश दिखाया जा रहा है।",
    "code.COPILOT_RATE_LIMITED": "प्रति घंटा 10 प्रश्न की सीमा पूरी हुई। बाद में कोशिश करें।",
    "code.COPILOT_NO_VERIFIED_SUMMARY": "पहले अपनी योजना तैयार करें।",
    "code.REQUEST_VALIDATION_FAILED": "एक या अधिक मान गलत हैं।",
    "code.SESSION_HEADERS_MISSING": "सत्र की जानकारी नहीं मिली। ऐप दोबारा खोलें।"
  },
  "copilot_faq": {
    "en": [
      {"id": "why_zones", "keywords": ["zone", "zones", "why", "split", "divide"], "q": "Why does my plan have several zones?", "a": "Your measured pump flow is {q_lph} litres per hour. That is enough to water only part of the field at once, so the plan splits {area_ha} ha into {zone_count} zones of {zone_area_ha} ha. Each zone runs about {zone_run_minutes} minutes, {total_run_minutes} minutes in total."},
      {"id": "dry_run", "keywords": ["dry", "cutoff", "cut-off", "relay", "pump off"], "q": "What is the dry-run cut-off?", "a": "The ESP32 controller watches the pump current. If it stays below {dry_run_threshold_a} A and water flow is almost zero for {dry_run_confirm_s} seconds, the relay opens and the pump stops. Normal running current is about {rated_current_a} A. An electrician must test this on the real pump."},
      {"id": "what_to_buy", "keywords": ["buy", "dealer", "mandi", "list", "bom"], "q": "What should I tell the dealer?", "a": "Show the Mandi card. It lists only what you still need to buy, with an estimated total of ₹{gross_inr}. Do not buy the items listed under 'You keep these'."},
      {"id": "subsidy", "keywords": ["subsidy", "pmksy", "pay", "net", "cost"], "q": "How much will I pay?", "a": "Estimated gross cost is ₹{gross_inr}. At a rate of {subsidy_rate_pct} percent, the indicative PMKSY subsidy is ₹{pmksy_subsidy_inr}, so you pay about ₹{net_payable_inr}. Rates vary by state; confirm with your department and dealer."},
      {"id": "bis", "keywords": ["bis", "isi", "mark", "certified"], "q": "Why do I need the BIS mark?", "a": "PMKSY subsidy needs BIS-certified pipes and emitters. Check the ISI mark on dealer samples before you pay."},
      {"id": "reused", "keywords": ["reuse", "already", "keep", "own", "existing"], "q": "Why is my pump not on the buy list?", "a": "You already own it, and it passed the compatibility check. The plan keeps your existing items and prices only what is missing."},
      {"id": "electrician", "keywords": ["electrician", "wiring", "safety", "panel", "earthing"], "q": "Who installs the controller?", "a": "A licensed electrician must install the sensor and relay and verify earthing, following the Electrician card. Never work on the pump panel yourself."},
      {"id": "flow", "keywords": ["flow", "bucket", "litres", "discharge"], "q": "What does my bucket test show?", "a": "Your pump delivers about {q_lph} litres per hour, measured by your bucket test."}
    ],
    "hi": [
      {"id": "why_zones", "keywords": ["ज़ोन", "जोन", "क्यों", "बाँट", "हिस्से"], "q": "मेरी योजना में कई ज़ोन क्यों हैं?", "a": "आपके पंप का मापा गया बहाव {q_lph} लीटर प्रति घंटा है। इससे एक बार में खेत का केवल हिस्सा सींचा जा सकता है, इसलिए योजना {area_ha} हे. को {zone_count} ज़ोन में बाँटती है, हर ज़ोन {zone_area_ha} हे. का। हर ज़ोन लगभग {zone_run_minutes} मिनट चलेगा, कुल {total_run_minutes} मिनट।"},
      {"id": "dry_run", "keywords": ["सूखा", "कटऑफ", "रिले", "पंप बंद", "ड्राई"], "q": "ड्राई-रन कट-ऑफ क्या है?", "a": "ESP32 कंट्रोलर पंप का करंट देखता है। अगर करंट {dry_run_threshold_a} A से नीचे रहे और पानी का बहाव लगभग शून्य हो, {dry_run_confirm_s} सेकंड तक, तो रिले खुलता है और पंप रुक जाता है। सामान्य करंट लगभग {rated_current_a} A है। इलेक्ट्रीशियन को असली पंप पर इसका परीक्षण करना होगा।"},
      {"id": "what_to_buy", "keywords": ["खरीद", "डीलर", "मंडी", "सूची", "सामान"], "q": "डीलर को क्या बताऊँ?", "a": "मंडी कार्ड दिखाएँ। उसमें केवल वही सामान है जो आपको अभी खरीदना है, अनुमानित कुल ₹{gross_inr}। 'ये आपके पास हैं' में लिखी चीज़ें न खरीदें।"},
      {"id": "subsidy", "keywords": ["सब्सिडी", "पीएमकेएसवाई", "भुगतान", "शुद्ध", "लागत"], "q": "मुझे कितना देना होगा?", "a": "अनुमानित कुल लागत ₹{gross_inr} है। {subsidy_rate_pct} प्रतिशत की दर से अनुमानित PMKSY सब्सिडी ₹{pmksy_subsidy_inr} है, इसलिए आपका भुगतान लगभग ₹{net_payable_inr} होगा। दरें राज्य अनुसार बदलती हैं; अपने विभाग और डीलर से पुष्टि करें।"},
      {"id": "bis", "keywords": ["बीआईएस", "आईएसआई", "मार्क", "प्रमाणित"], "q": "BIS मार्क क्यों चाहिए?", "a": "PMKSY सब्सिडी के लिए BIS प्रमाणित पाइप और एमिटर चाहिए। भुगतान से पहले डीलर के नमूनों पर ISI मार्क देखें।"},
      {"id": "reused", "keywords": ["पुराना", "पहले से", "मौजूद", "अपना", "पंप"], "q": "मेरा पंप खरीद सूची में क्यों नहीं है?", "a": "वह आपके पास पहले से है और अनुकूलता जाँच में सही निकला। योजना आपकी मौजूदा चीज़ें रखती है और केवल जो कम है उसकी कीमत जोड़ती है।"},
      {"id": "electrician", "keywords": ["इलेक्ट्रीशियन", "वायरिंग", "सुरक्षा", "पैनल", "अर्थिंग"], "q": "कंट्रोलर कौन लगाएगा?", "a": "लाइसेंसधारी इलेक्ट्रीशियन इलेक्ट्रीशियन कार्ड के अनुसार सेंसर और रिले लगाएगा और अर्थिंग जाँचेगा। पंप पैनल पर खुद काम न करें।"},
      {"id": "flow", "keywords": ["बहाव", "बाल्टी", "लीटर", "डिस्चार्ज"], "q": "मेरा बाल्टी टेस्ट क्या दिखाता है?", "a": "आपके बाल्टी टेस्ट के अनुसार पंप लगभग {q_lph} लीटर प्रति घंटा पानी देता है।"}
    ]
  }
}
```

## 3. Repo guardrail and agent instruction files (ready to commit)

### 3.1 .github/copilot-instructions.md

```markdown
# Khet-OS: repository rules for Copilot

1. Read `docs/01_PRD_AND_DOMAIN_SPEC.md`, `docs/02_SYSTEM_ARCHITECTURE.md` and `docs/03_BACKEND_CONTRACT.md` before changing code. Field names, enum values, endpoint paths and error codes are binding. Never rename one. If a rename seems necessary, stop and write an ADR in `docs/adr/` instead.
2. Zero-LLM-Math: every number a farmer can act on is produced in `backend/app/engine/*`. No arithmetic in `frontend/` beyond layout, string formatting (Indian digit grouping) and labelled previews (`preview`). The Co-Pilot only translates and explains the verified summary.
3. Zero cloud billing: no Google Maps, Places or Mapbox and no paid API. Directions use `geo:` and `tel:` URIs. The ESRI World Imagery attribution is always visible on maps.
4. Low-end Android first (₹6,000 phone, 2 GB RAM, 3G): initial JS < 120 KB gzip, every JSON payload < 15 KB, touch targets >= 48 px, no WebGL, no Framer Motion, system fonts only, CSS transitions only.
5. The server is the only writer of `khet_sessions`. The browser never talks to Supabase. Gate state changes only through `gates/cascade.py` and `gates/submit.py`. The client never computes `input_hash`.
6. Static data lives only in `public/data/` (four files) and `public/presets/`. Do not add a data file without an ADR. Keep `meta.as_of` and `meta.source_note` on every file.
7. Pydantic models in `backend/app/models/` are the single source of truth. `frontend/src/types/khet.generated.ts` is generated by `python scripts/gen_types.py` and never edited by hand.
8. Import graph for the backend: `errors` and `models.common` import nothing from `app`. `models.session` may import `errors` and `models.common` only. `engine/*` never imports `copilot/*`. `copilot/*` never receives a raw session outside `build_verified_summary`.
9. Every change ships with its golden test (02 §2.6). Never loosen a tolerance. Never edit a golden fixture to make a test pass without a written reason in the PR.
10. Output complete files. No `TODO`, no ellipsis, no placeholder values, no commented-out code.
11. Error handling: raise `KhetError` with both `message_en` and `message_hi`. Domain blocks set `validation_ok=False` and return `sections={}`; malformed input is a Pydantic 422.
12. Before finishing a task run: `python scripts/check_data.py && python scripts/build_data.py --check && python scripts/gen_types.py --check && pytest backend/tests -q`. For frontend work also run `npm run lint --prefix frontend && npm test --prefix frontend && npm run build --prefix frontend && node frontend/scripts/check-budget.mjs`.
```

### 3.2 .github/instructions/backend.instructions.md

```markdown
---
applyTo: "backend/**"
---

# Backend rules (Python 3.11, FastAPI, Pydantic v2)

## Structure
- Models live in `backend/app/models/` exactly as specified in `docs/03_BACKEND_CONTRACT.md` §1. Stage models expose `session_patch()` returning `{section: partial_dict}`; `stage_factory.py` calls it and nothing else.
- `SessionTx` is defined in `app/models/session.py` and imported at module top by `app/db.py`. Never add a lazy import to dodge a cycle; fix the layering instead.
- Engines are pure functions with the signature `(request, session, data, clock) -> EngineResult`. Only `engine/weather.py` performs I/O (Open-Meteo, 3 s timeout, 3 h cache).
- Read static data only through the immutable `DataBundle` from `app/data/loader.py`. Never open a JSON file from an engine.

## Determinism
- No `random` without a fixed seed (the simulator uses `0x4B484554`). No `datetime.now()` outside `clock.py`; `KHET_TODAY` freezes the date in tests.
- Use `Decimal` for pack rounding and half-up rounding (`bom.py`). Floats are stored at full precision; display rounding is a frontend concern.
- Engines build every returned section with the matching Pydantic model and `.dump()` (`mode="json"`). `engine.soil` returns `SoilClassification`, never `SoilSection`. `engine.kvk` writes only `soil.sampling_plan`. Plan compile stores `PlanSection` but returns `PlanCompiled` (no `simulator_profile`).

## API behaviour
- Malformed or out-of-range input: Pydantic 422 with a code from `FIELD_CODES` or a `ValueError("<UPPER_SNAKE_CODE>")`. Domain blocks (codes marked Block or Reject in File 01 §6.x.5): HTTP 200, gate `rejected`, `data = {}`, result persisted.
- Locks: `GateLockMiddleware` first, then `SessionTx.assert_unlocked` inside the row lock. Stale client writes return 409 `SYNC_STALE_WRITE` with `details.sections`.
- Every response payload < 15 KB. If the compiled plan exceeds it, reduce polygon precision to 5 decimals, then paginate BOM lines (`PAYLOAD_TOO_LARGE`).
- The Co-Pilot reply passes through `firewall.find_leaks`. A leak, timeout or LLM error returns the templated fallback. No tools, no memory, temperature <= 0.3.

## Tests
- `pytest backend/tests -q` must pass offline: `MemoryStore`, frozen clock (`KHET_TODAY=2026-12-02`) and a `respx` Open-Meteo stub. No network in tests.
- Each engine test validates its output with `Stage<N>Data.model_validate(...)`.
- Golden tolerances come from File 01 §7 and §11 verbatim.

## Style
- Type hints everywhere, `from __future__ import annotations`, `ruff` and `black` clean, no wildcard imports, no mutable default arguments.
- Error messages are bilingual (English and Hindi), short, and never expose stack traces or SQL.
```

### 3.3 .github/instructions/frontend.instructions.md

```markdown
---
applyTo: "frontend/**"
---

# Frontend rules (Next.js App Router, TypeScript, Tailwind, Serwist)

## Performance and device budget
- Initial JS < 120 KB gzip. Leaflet and `@turf/area` load only through `next/dynamic` with `ssr: false` in map routes. `node frontend/scripts/check-budget.mjs` must pass.
- System fonts only (Devanagari via the platform font). No WebGL, no Framer Motion, no icon fonts. CSS transitions only; honour `prefers-reduced-motion`.
- Every interactive target is at least 48x48 CSS px with at least 8 px spacing. Text must scale to 200% without horizontal scroll. Colour is never the only status signal.

## Data and math
- Types come from `src/types/khet.generated.ts` (generated, never hand-edited). Field names are exactly the snake_case names in File 01 and File 03.
- No engineering math in the browser. Allowed: layout, Indian digit grouping (`1,26,800`), string substitution for FAQ templates, `@turf/area` previews labelled `preview`, and replaying the server-computed simulator profile via `lib/sim/engine.ts`.
- Show server messages by key: `t("code." + error.code)`. Never invent error text. Latin digits everywhere.
- The client never computes `input_hash`; it echoes the value in the last response. Gate submits go to `POST /v1/gates/{gate_id}/submit`.

## Offline-first
- Serwist policy exactly as in File 02 §3.1. ESRI tiles are requested with `crossOrigin: true` (R11), LRU 60 tiles. `POST /v1/*` is network-only; on failure return the synthetic 503 `OFFLINE_NO_RECOMPUTE` and fall back to the last session result.
- IndexedDB schema as in File 02 §3.2. Photos never leave the device. The sync queue replays idempotent stage calls to FastAPI only (never Supabase) and follows the reconciliation table in File 02 §3.3.
- A gate passed while offline is provisional locally; the server decides on replay.

## UX
- Every stage screen has: progress rail (1 to 6), inputs, a Computed result card, a Gate card and a Back button. Presets (A, B, C) and Stage 1 to 6 jump buttons are in the header. A persistent DEMO PRESET banner shows while a preset is active.
- `ui_mode = guided` means Hindi-first, one field per screen, and a read-aloud button using `speechSynthesis`.
- The Co-Pilot drawer is read-only until Stage 6 has a verified summary. Offline it answers from `copilot_faq` with plain placeholder substitution.

## Tests
- Vitest for `lib/**` (simulator reducer vs `golden/sim_dry_run.json`, turf preview vs Python area fixture). Playwright for budgets (T-NFR1) and offline Stage 6 (T-OFF1).
```

### 3.4 .github/instructions/data.instructions.md

```markdown
---
applyTo: "public/**"
---

# Static data rules

- Only four data files exist: `crops.json`, `kvk_directory.json`, `catalog_and_rules.json`, `i18n.json`, plus presets in `public/presets/`. Edit only here; `frontend/public/data` and `frontend/public/presets` are generated copies and are gitignored.
- Every data file keeps `meta.as_of` (ISO date) and `meta.source_note`. Each served file must stay under 15 KB gzip; if one grows past that, `scripts/build_data.py` emits shards for that file only.
- Keys are snake_case. Units are suffixed in field names (`_ha`, `_m`, `_inr`). Percentages are 0 to 100 and named `*_pct`.
- Every `sku_id` used in `required_bom_rules` must exist in `catalog_prices`. Every `en` key must exist in `hi`, and every `code.<CODE>` key must correspond to a code used in File 01 or File 03.
- Seed values are indicative. Never present a seed price, subsidy rate or KUSUM benchmark as official. Do not invent phone numbers or institutions: leave `null` until verified.
```

## 4. Copilot Agent execution order (Prompts 1 to 6)

The solo-developer protocol is as follows:

- Run the prompts strictly in order.
- Open one Copilot agent session per prompt, using the agent named in each block.
- Do not start prompt N+1 until the Verify command of prompt N is green.
- Commit after each green verify, with the message `prompt-N: <title>`.
- If a verify fails, paste the full failing output back into the same agent session and re-run the Verify command. Never relax a test.
- Repo guardrails (§3) are auto-loaded; every prompt also tells the agent to read Files 01 to 03.

### Prompt 1: Scaffold, models, seed data, generators (agent: engine, then pwa for the Next.js shell)

```text
Read docs/01_PRD_AND_DOMAIN_SPEC.md, docs/02_SYSTEM_ARCHITECTURE.md and docs/03_BACKEND_CONTRACT.md fully. Do not change any field name.

Create the monorepo exactly as in 02 §1.1. Then:
1. backend/app/errors.py and backend/app/models/{__init__,common,session,envelope,stage1,stage2,stage3,stage4,stage5,stage6,gates,copilot}.py: copy the code from 03 §1 verbatim. Add backend/app/{config,clock,deps,db,main}.py and backend/app/data/loader.py per 02 §2.1, §2.5.2 and 03 R12 (db.py imports SessionTx from app.models.session at module top). main.py registers KhetError and RequestValidationError handlers. clock.py honours KHET_TODAY.
2. public/data/{crops,kvk_directory,catalog_and_rules,i18n}.json: copy from 03 §2 verbatim. Write the three presets in public/presets/ from 01 §7 (Preset C per the 01 §7.3 table, using the same schema as A and B).
3. scripts/check_data.py (key parity with 01 §8, every sku_id in required_bom_rules exists in catalog_prices, en/hi key parity, every i18n code.* key is non-empty), scripts/build_data.py (--check enforces <15 KB gzip per file and computes data_version), scripts/gen_types.py (--check; Pydantic EXPORTED_MODELS -> JSON Schema -> frontend/src/types/khet.generated.ts).
4. Tests: backend/tests/conftest.py (MemoryStore, frozen clock 2026-12-02, respx Open-Meteo stub), test_models_contract.py (every model imports; `python -c "import app.main"` works with no import cycle; new_session() shape matches 01 §4 and 02 §2.5.2; session_patch() keys per stage; validators raise the codes listed in 03 R16; ResponseEnvelope round-trips), test_data_files.py (runs the checks above).
5. frontend/: minimal Next.js App Router + TypeScript + Tailwind + Serwist shell (layout, landing page, /offline, sw.ts and next.config.ts from 02 §3.1, scripts/sync-public.mjs, scripts/check-budget.mjs). It must build.
6. .github files from 03 §3, plus render.yaml, backend/Dockerfile, backend/.env.example, README.md, docs/adr/0001..0003.
No TODOs or placeholders.
```

Verify

```bash
python scripts/check_data.py && python scripts/build_data.py --check && python scripts/gen_types.py --check
pytest backend/tests -q -k "models or data"
npm ci --prefix frontend && npm run build --prefix frontend && node frontend/scripts/check-budget.mjs
```

### Prompt 2: Gate engine, persistence, Stage 1 and Stage 2 engines (agent: engine)

```text
Read docs 01, 02 and 03. Implement, with the exact code from 02 where given:
1. backend/app/gates/{hashing,cascade,guard,submit}.py (02 §2.3). submit.py uses validate_gate_payload from app.models.gates and required_checks from 02 §2.3.5.
2. backend/app/routers/stage_factory.py, health.py, presets.py, gates.py, and the middleware wiring in main.py. PgStore and MemoryStore are in db.py (02 §2.5.2). Add backend/migrations/0001_init.sql (02 §2.5.1).
3. backend/app/engine/{geo,crop,weather,kvk,soil,zones}.py implementing 01 §6.1.2 and §6.2.2 with the zone splitter from 02 §4.1 (also used for the Stage 2 sampling strips) and the weather pipeline from 02 §3.4. Resolve district_code per 02 R3 and state_code via nearest state centroid. Honour R10 (domain blocks return validation_ok=False and sections={}) and R17.
4. Tests per 02 §2.6: T-A1, T-K1, T-K2, T-S1 and T-G1 (cascade plus 409 lock), plus gate submit tests (stale hash, incomplete checks, preset_attested only with a known preset, evidence size and photo-key rejection, G1 on_site versus remote_attested).
Every engine test validates output with the matching Stage<N>Data model. Do not touch tolerances.
```

Verify

```bash
pytest backend/tests -q -k "geo or kvk or soil or gate or zones"
python scripts/gen_types.py --check
```

### Prompt 3: Stage 3 to Stage 5 engines (agent: engine)

```text
Read docs 01, 02 and 03. Implement:
1. backend/app/engine/audit.py (01 §6.3.2 with reuse_rules.json), hydraulics.py (01 §6.4.2, hydraulic_constants.json, R13 design ET0 seed rule), bom.py (the code in 02 §2.4.3, wired to required_bom_rules and catalog_prices), electrics.py (01 §6.6.5 formulas, exact), subsidy.py (01 §6.5.2; it calls bom.compile_delta_bom in preview mode using strips from engine.zones).
2. Routes already come from stage_factory; register the engines in STAGE_SPECS. Fill EngineResult sections via the models in 03 §1.7 to §1.9.
3. Tests per 02 §2.6: T-H1, T-H2, T-H3, T-H4 (A, B and C), T-B1 (A = 1,26,800 and B = 1,00,400; no reused SKU in the Delta; no duplicate sku_id; Stage 5 preview gross equals Stage 6 gross), T-P1, T-P2, T-P3. Add tests for HYD_FRICTION_HIGH forcing the upsized mainline line, GI adapter line, no-pump pump line, add_storage storage line, and AUDIT_STARTER_UNKNOWN adding a starter line.
Do not change catalog seed rows to make a golden pass; if one fails, the code is wrong.
```

Verify

```bash
pytest backend/tests -q -k "audit or hydraulics or bom or subsidy"
python scripts/gen_types.py --check
```

### Prompt 4: Stage 6 backend (agent: engine)

```text
Read docs 01, 02 and 03. Implement:
1. backend/app/engine/{schedule,cards,simulator}.py and backend/app/routers/{plan,simulator,copilot}.py. plan.py follows the stage lifecycle in 02 §2.3.4 (assert_unlocked(6), assert_not_stale, merge, engine, apply_stage_result, touch). It stores PlanSection (with simulator_profile, R14) but returns PlanCompiled; PLAN_ZONE_COUNT_MISMATCH and PLAN_SPLITTER_UNEVEN are enforced; phasing (PLAN_BUDGET_EXCEEDED, PLAN_PHASE_ONE_ONLY), PLAN_BOM_EMPTY and PAYLOAD_TOO_LARGE are handled. optional_lines are never counted in gross_inr (R1). simulator.py returns 409 PLAN_NOT_COMPILED when plan.zones is missing (R18).
2. backend/app/copilot/{summary,firewall,llm,fallback}.py exactly as 02 §4.3, with the route in 02 §4.3.3.
3. Write the Python oracle output to backend/tests/golden/sim_dry_run.json (trip tick 5) and area_nashik.json for the frontend tests.
4. Tests: T-C1 (leak triggers fallback; hour rate limit; scrub of 10-digit sequences), T-SIM1 (Python half), plan compile on Presets A, B, C (7 BOM lines for A, rated current 7.63 A and dry-run threshold 4.96 A for A, 15.26 A and 9.92 A for B), payload < 15 KB for every compile response, G6 submit needs evidence.dry_run_fault_test_passed = true and verification_mode electrician_signed or preset_attested.
Also add a full-flow test that replays Preset A through all 12 endpoints with MemoryStore and ends with plan.status = "commissioned".
```

Verify

```bash
pytest backend/tests -q
python scripts/gen_types.py --check
```

The whole backend suite, including all 18 golden tests, must be green before continuing.

### Prompt 5: PWA stages, offline sync, simulator UI (agent: pwa)

```text
Read docs 01, 02 and 03 plus frontend/src/types/khet.generated.ts. Build, with no engineering math in the browser:
1. lib/{api,db,sync,session,i18n,faq,weather-fallback}.ts and lib/preview/{turf,haversine}.ts per 02 §3.2, §3.3 and §1.1. api.ts sends X-Device-Id, X-Session-Id and X-Client-Updated-At, parses the 03 error envelope, and shows t("code."+code). Pings GET /v1/health on landing.
2. Components and routes: ProgressRail, GateCard, ComputedCard, PresetBar (A, B, C and Stage 1 to 6 jump; /demo?preset=...&stage=...; DEMO PRESET banner and Reset), LangToggle, MapPlot and ZoneMap (Leaflet + ESRI, crossOrigin true, attribution always on, lazy chunks), BucketTest (15 s countdown, beep and vibration, 2 to 3 runs), stage screens 1 to 5, and the Stage 6 screen with zone map, Delta BOM, optional lines, 7-day schedule, HandoverCards (window.print and Web Share), SimulatorPanel using lib/sim/{engine,useSimulator}.ts from 02 §4.2, and CopilotDrawer (read-only before Stage 6; offline FAQ).
3. ui_mode guided (Hindi-first, one field per screen, speechSynthesis read-aloud).
4. Vitest: simulator reducer trips on the tick in golden/sim_dry_run.json (T-SIM1); turf preview vs golden/area_nashik.json within 0.5% (T-A2).
Targets are >= 48 px. Keep initial JS < 120 KB gzip.
```

Verify

```bash
npm run lint --prefix frontend && npm test --prefix frontend
npm run build --prefix frontend && node frontend/scripts/check-budget.mjs
python scripts/gen_types.py --check
```

### Prompt 6: QA, budgets, offline run, deploy (agent: qa-golden)

```text
Read docs 01, 02 and 03. Do not weaken any assertion.
1. Add frontend/playwright tests: budgets.spec.ts (T-NFR1: initial JS gzip < 120 KB, every served JSON < 15 KB, every interactive element >= 48x48 CSS px) and offline.spec.ts (T-OFF1: warm load with Preset A at Stage 6, context.setOffline(true), then the Mandi and Electrician cards, schedule and simulator dry-run all work and the Co-Pilot answers from the FAQ).
2. Add a Playwright demo-path test: /demo?preset=nashik_onion_1_5ha&stage=6 reaches Stage 6 in <= 10 s against a local backend.
3. Verify .github/workflows/ci.yml from 02 §5.2 runs both jobs green locally via act or a script. Fix render.yaml so the backend builds from the repo root and exposes /v1/health.
4. Write a coverage table in README.md mapping each of the 18 golden tests (T-A1 to T-OFF1) to its file and last result.
5. Report any golden that required an edit to a fixture; there should be none.
```

Verify (final, whole MVP)

```bash
python scripts/check_data.py && python scripts/build_data.py --check && python scripts/gen_types.py --check
pytest backend/tests -q
npm ci --prefix frontend
npm run lint --prefix frontend && npm test --prefix frontend
npm run build --prefix frontend && node frontend/scripts/check-budget.mjs
npx --prefix frontend playwright test
```

All of these must pass before demo day. Preset A, Preset B and Preset C must each reach Stage 6 through `/demo?preset=<preset_id>&stage=6`.

End of 03_BACKEND_CONTRACT.md
