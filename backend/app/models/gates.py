from __future__ import annotations

import json
from typing import Annotated, Any

from pydantic import Field, field_validator

from app.errors import KhetError
from app.models.common import (
    EmptyData, GateId, GateState, KhetModel, PlanStatus, ResponseEnvelope, SchemeMode, Sha256Str,
    VerificationMode,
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

EVIDENCE_MODELS: dict[str, type[KhetModel]] = {"G1": G1Evidence, "G2": G2Evidence, "G3": G3Evidence, "G4": G4Evidence, "G5": G5Evidence, "G6": G6Evidence}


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
    input_hash: Sha256Str
    checks: dict[str, bool] = Field(default_factory=dict)
    evidence: dict[str, Any] = Field(default_factory=dict)
    verification_mode: VerificationMode | None = None
    reconfirm: bool = False

    @field_validator("evidence")
    @classmethod
    def _evidence_small_and_photo_free(cls, v: dict[str, Any]) -> dict[str, Any]:
        if len(json.dumps(v, separators=(",", ":"), ensure_ascii=False).encode("utf-8")) > MAX_EVIDENCE_BYTES:
            raise ValueError("GATE_EVIDENCE_INVALID")
        _scan(v)
        return v


def validate_gate_payload(gate_id: str, body: GateSubmitRequest) -> dict[str, Any]:
    unknown = set(body.checks) - ALL_CHECK_KEYS[gate_id]
    if unknown:
        raise KhetError(422, "GATE_CHECKS_UNKNOWN", "Unknown check keys for this gate.", "इस गेट के लिए अज्ञात जाँच कुंजी।", field="checks", details={"unknown": sorted(unknown)})
    try:
        return EVIDENCE_MODELS[gate_id].model_validate(body.evidence).dump()
    except ValueError as exc:
        raise KhetError(422, "GATE_EVIDENCE_INVALID", "Evidence is malformed.", "प्रमाण की जानकारी गलत है।", field="evidence", details={"reason": str(exc)[:200]}) from exc


class GateSubmitData(KhetModel):
    gate: GateState
    plan_status: PlanStatus | None = None


GateSubmitResponse = ResponseEnvelope[GateSubmitData | EmptyData]
