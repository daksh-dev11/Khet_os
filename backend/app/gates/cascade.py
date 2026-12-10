from __future__ import annotations

CASCADE: dict[int, tuple[int, ...]] = {
    1: (4, 5, 6),
    2: (6,),
    3: (4, 5, 6),
    4: (5, 6),
    5: (6,),
    6: (),
}
CENTROID_MOVE_KM = 5.0


def downstream(stage: int, centroid_moved_km: float = 0.0) -> list[int]:
    out = set(CASCADE[stage])
    if stage == 1 and centroid_moved_km > CENTROID_MOVE_KM:
        out.add(2)
    return sorted(out)


def normalize_locks(gates: dict[str, dict]) -> None:
    upstream_ok = True
    for k in range(1, 7):
        gate = gates[f"G{k}"]
        if not upstream_ok and gate["status"] in ("active", "awaiting_hitl"):
            gate["status"] = "locked"
        elif upstream_ok and gate["status"] == "locked":
            gate["status"] = "active"
        upstream_ok = upstream_ok and gate["status"] == "passed"


def apply_stage_result(
    gates: dict[str, dict],
    stage: int,
    new_hash: str,
    ok: bool,
    reject_code: str | None = None,
    centroid_moved_km: float = 0.0,
) -> None:
    own = gates[f"G{stage}"]
    changed = own.get("input_hash") != new_hash
    was = own["status"]
    own["input_hash"] = new_hash
    if not ok:
        own.update(status="rejected", rejected_reason=reject_code, verified_at=None)
    elif changed:
        own.update(status="awaiting_hitl", rejected_reason=None, verified_at=None, checks={}, evidence={})
    elif was in ("active", "rejected", "invalidated"):
        own.update(status="awaiting_hitl", rejected_reason=None, verified_at=None)
    if changed or not ok:
        for k in downstream(stage, centroid_moved_km):
            gate = gates[f"G{k}"]
            if gate["status"] == "passed":
                gate["status"] = "invalidated"
    normalize_locks(gates)
