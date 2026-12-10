from __future__ import annotations

import hashlib
import json
from typing import Any

FLOAT_DP = 4
COORD_DP = 6


def _norm(value: Any, in_coords: bool = False) -> Any:
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        rounded = round(value, COORD_DP if in_coords else FLOAT_DP)
        if rounded == 0:
            return 0
        return int(rounded) if rounded.is_integer() else rounded
    if isinstance(value, (list, tuple)):
        return [_norm(item, in_coords) for item in value]
    if isinstance(value, dict):
        return {str(key): _norm(item, in_coords or key == "coordinates") for key, item in sorted(value.items())}
    raise TypeError("unhashable type")


def canonical_json(obj: Any) -> str:
    return json.dumps(_norm(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_of(obj: Any) -> str:
    return "sha256:" + hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def request_hash(req: Any) -> str:
    dumped = req.model_dump(mode="json", exclude={"locale", "preset_id"})
    return sha256_of(dumped)


def gate_hash(session: dict, stage: int) -> str:
    if stage == 6:
        upstream = [session["gates"][f"G{k}"].get("input_hash") for k in range(1, 6)]
        return sha256_of(upstream)
    dumped = dict(session["_requests"][str(stage)])
    dumped.pop("locale", None)
    dumped.pop("preset_id", None)
    return sha256_of(dumped)
