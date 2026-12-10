from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.errors import KhetError
from app.models.common import SCHEMA_VERSION, GateState, KhetModel, Locale, UtcTimestamp

STAGE_SECTIONS: dict[int, tuple[str, ...]] = {
    1: ("plot", "crop", "weather"), 2: ("kvk", "soil"), 3: ("resources",),
    4: ("hydraulics",), 5: ("subsidy",), 6: ("plan",),
}


class KhetSession(KhetModel):
    schema_version: str = SCHEMA_VERSION
    session_id: str
    device_id: str
    locale: Locale = Locale.EN
    preset_id: str | None = None
    created_at: UtcTimestamp
    updated_at: UtcTimestamp
    plot: dict[str, Any] = {}
    crop: dict[str, Any] = {}
    weather: dict[str, Any] = {}
    soil: dict[str, Any] = {}
    kvk: dict[str, Any] = {}
    resources: dict[str, Any] = {}
    hydraulics: dict[str, Any] = {}
    subsidy: dict[str, Any] = {}
    plan: dict[str, Any] = {}
    gates: dict[str, GateState]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _blank_gate(k: int) -> dict[str, Any]:
    return {"gate_id": f"G{k}", "stage": k, "status": "active" if k == 1 else "locked",
            "verification_mode": None, "checks": {}, "evidence": {}, "input_hash": None,
            "verified_at": None, "rejected_reason": None}


def new_session(device_id: str, session_id: str, locale: str = "en",
                preset_id: str | None = None, now_iso: str | None = None) -> dict[str, Any]:
    now = now_iso or _utc_now_iso()
    return {"schema_version": SCHEMA_VERSION, "session_id": session_id, "device_id": device_id,
            "locale": locale, "preset_id": preset_id, "created_at": now, "updated_at": now,
            "plot": {}, "crop": {}, "weather": {}, "soil": {}, "kvk": {}, "resources": {},
            "hydraulics": {}, "subsidy": {}, "plan": {},
            "gates": {f"G{k}": _blank_gate(k) for k in range(1, 7)}, "_requests": {}}


@dataclass
class SessionTx:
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

    def merge(self, patch: dict[str, dict[str, Any]], keep_existing_on_none: bool = False) -> None:
        for name, part in patch.items():
            target = self.session.setdefault(name, {})
            for key, value in part.items():
                if keep_existing_on_none and value is None:
                    if key in target and target[key] is not None:
                        continue
                target[key] = copy.deepcopy(value)

    def touch(self, stage: int, now_iso: str) -> None:
        self.stage_updated_at[str(stage)] = now_iso
        self.session["updated_at"] = now_iso
