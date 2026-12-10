from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from app.models.common import (
    EmptyData, KhetModel, KusumComponent, PriceBasis, ResponseEnvelope, SchemeMode, ZoneId,
)


class DocsReady(KhetModel):
    land_record: bool = False
    id_proof: bool = False
    bank_passbook: bool = False
    dealer_quote: bool = False


class SubsidyMatchRequest(KhetModel):
    total_landholding_ha: Annotated[float, Field(ge=0.05, le=50)] | None = None
    dealer_quote_inr: Annotated[int, Field(gt=0, le=100_000_000)] | None = None
    subsidy_pursued: bool = True
    docs_ready: DocsReady = DocsReady()
    bis_marks_verified: bool = False
    phase_zone_ids: Annotated[list[ZoneId], Field(max_length=6)] = Field(default_factory=list)
    upsize_mainline: bool = False

    def session_patch(self) -> dict[str, dict[str, Any]]:
        d = self.model_dump(mode="json")
        d["phase_zone_ids"] = sorted(set(d["phase_zone_ids"]))
        return {"subsidy": d}


class KusumSection(KhetModel):
    component: KusumComponent | None = None
    eligible: bool
    eligible_hp_for_cfa: float | None = None
    indicative_cfa_inr: int | None = None
    reason: str | None = None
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
    flags: list[str] = Field(default_factory=list)
    phase_zone_ids: Annotated[list[ZoneId], Field(max_length=6)] = Field(default_factory=list)
    upsize_mainline: bool = False


class SubsidyMatchData(KhetModel):
    subsidy: SubsidySection


SubsidyMatchResponse = ResponseEnvelope[SubsidyMatchData | EmptyData]
