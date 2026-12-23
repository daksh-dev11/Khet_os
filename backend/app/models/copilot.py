from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from app.models.common import CopilotSource, KhetModel, Locale, Sha256Str

CopilotErrorCode = Literal[
    "COPILOT_TIMEOUT",
    "COPILOT_PROVIDER_ERROR",
    "COPILOT_NUMERIC_LEAK_BLOCKED",
    "COPILOT_OFFLINE_FAQ",
]


class CopilotAsk(KhetModel):
    question: Annotated[str, Field(min_length=1, max_length=400)]
    locale: Locale = Locale.EN


class CopilotAnswer(KhetModel):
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
    sku_id: str | None = None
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
    a: str
