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
        return {"resources": {k: d[k] for k in ("budget_inr", "smartphone_comfort", "network_type", "has_spare_android", "spare_android", "inventory")}}


class PumpAsset(PumpInput):
    reuse_status: ReuseStatus = ReuseStatus.ABSENT
    starter_reuse_status: ReuseStatus = ReuseStatus.ABSENT


class MainlineAsset(MainlineInput):
    reuse_status: ReuseStatus = ReuseStatus.ABSENT


class FilterAsset(FilterInput):
    reuse_status: ReuseStatus = ReuseStatus.ABSENT


class InventorySection(KhetModel):
    pump: PumpAsset
    mainline: MainlineAsset
    filter: FilterAsset
    sump_tank_l: int = 0
    existing_drip_ha: float = 0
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
    retrofit_flags: list[str] = Field(default_factory=list)


class AuditRetrofitData(KhetModel):
    resources: ResourcesSection


AuditRetrofitResponse = ResponseEnvelope[AuditRetrofitData | EmptyData]
