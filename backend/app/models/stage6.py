from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, Literal

from pydantic import Field

from app.models.common import (
    BilingualText, BomUnit, CropId, EmptyData, KhetModel, LocalClock, PlanConfidence, PlanStatus,
    PriceBasis, ProfileBasis, ReuseStatus, ResponseEnvelope, ScheduleOwner, StarterType, UtcTimestamp,
    ValveId, ZoneId, ZonePolygon, PumpType,
)

ZoneIdList = Annotated[list[ZoneId], Field(max_length=6)]


class PlanCompileRequest(KhetModel):
    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {}


class Zone(KhetModel):
    zone_id: ZoneId
    area_ha: float
    polygon: ZonePolygon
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
    delta_qty: Annotated[float, Field(gt=0)]
    reuse_status: ReuseStatus
    unit_price_inr: int
    line_total_inr: int
    pmksy_eligible: bool
    bis_required: bool
    bis_standard_ref: str | None = None
    zone_ids: list[ZoneId] = Field(default_factory=list)


class ReusedItem(KhetModel):
    sku_id: str
    name_en: str
    name_hi: str
    reused_qty: float
    reuse_status: ReuseStatus


class OptionalLine(KhetModel):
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
    electrician_check_flag: bool = False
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
    def session_patch(self) -> dict[str, dict[str, Any]]:
        return {}


class SimulatorPlanPart(KhetModel):
    simulator_profile: SimulatorProfile


class SimulatorProfileData(KhetModel):
    plan: SimulatorPlanPart


class PlanCompiled(KhetModel):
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
    flags: list[str] = Field(default_factory=list)
    mandi_card: MandiCard
    electrician_card: ElectricianCard
    schedule_7d: Annotated[list[ScheduleDay], Field(min_length=7, max_length=7)]
    irrigation_schedule: list[IrrigationSlot]
    compiled_at: UtcTimestamp


class PlanSection(PlanCompiled):
    simulator_profile: SimulatorProfile | None = None


class PlanCompileData(KhetModel):
    plan: PlanCompiled


class PresetApplyData(KhetModel):
    plot: dict[str, Any] | None = None
    crop: dict[str, Any] | None = None
    weather: dict[str, Any] | None = None
    soil: dict[str, Any] | None = None
    kvk: dict[str, Any] | None = None
    resources: dict[str, Any] | None = None
    hydraulics: dict[str, Any] | None = None
    subsidy: dict[str, Any] | None = None
    plan: dict[str, Any] | None = None


class PresetApplyResponse(ResponseEnvelope[PresetApplyData]):
    preset_id: str
    stage_reached: int


PlanCompileResponse = ResponseEnvelope[PlanCompileData | EmptyData]
SimulatorProfileResponse = ResponseEnvelope[SimulatorProfileData | EmptyData]
