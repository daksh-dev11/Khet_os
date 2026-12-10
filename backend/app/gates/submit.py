from __future__ import annotations

from app.engine.kvk import haversine_km
from app.config import load_settings
from app.errors import KhetError
from app.gates.cascade import normalize_locks
from app.gates.hashing import gate_hash
from app.models.gates import ALL_CHECK_KEYS, GateSubmitRequest, validate_gate_payload
from app.presets import load_preset


def required_checks(n: int, session: dict) -> list[str]:
    inv = (session.get("resources") or {}).get("inventory") or {}
    res = session.get("resources") or {}
    sub = session.get("subsidy") or {}
    if n == 1:
        return ["boundary_matches_field", "crop_and_sowing_confirmed", "area_reasonable_confirmed"]
    if n == 2:
        base = ["kvk_reviewed", "sampling_guide_understood"]
        return base + (
            ["soil_values_copied_from_card"]
            if session["soil"]["mode"] == "shc_card"
            else ["provisional_acknowledged"]
        )
    if n == 3:
        out = ["inventory_physically_seen"]
        if (inv.get("pump") or {}).get("present"):
            out.append("pump_nameplate_read")
        if (inv.get("mainline") or {}).get("present"):
            out.append("pipe_measured")
        if res.get("has_spare_android"):
            out.append("spare_phone_tested")
        return out
    if n == 4:
        return ["bucket_test_physically_done", "pipe_measurements_confirmed", "power_hours_confirmed"]
    if n == 5:
        if not sub.get("subsidy_pursued"):
            return []
        return ["dealer_quote_obtained", "bis_marks_verified", "net_payable_accepted"]
    return [
        "handover_cards_shared",
        "earthing_verified",
        "ct_sensor_and_relay_installed",
        "live_cutoff_test_done",
    ]


async def submit_gate(tx, gate_id: str, body: GateSubmitRequest, data, clock):
    n = int(gate_id[1:])
    gate = tx.session["gates"][gate_id]
    if gate["status"] not in ("awaiting_hitl", "invalidated"):
        raise KhetError(409, "GATE_NOT_AWAITING", "This gate is not awaiting confirmation.", "यह गेट पुष्टि के लिए तैयार नहीं है।")

    if body.reconfirm and gate["status"] == "invalidated":
        from app.routers.runner import rerun_stage

        await rerun_stage(tx, n, data, clock)
        gate = tx.session["gates"][gate_id]
        stored_checks = gate.get("checks") or {}
        body = body.model_copy(update={"checks": stored_checks})

    if body.input_hash != gate_hash(tx.session, n):
        raise KhetError(409, "GATE_STALE_INPUT", "The gate input has changed.", "गेट की जानकारी बदल गई है।")

    evidence = validate_gate_payload(gate_id, body)
    required = required_checks(n, tx.session)
    missing = [key for key in required if body.checks.get(key) is not True]

    if n == 6 and evidence.get("dry_run_fault_test_passed") is not True:
        missing.append("dry_run_fault_test_passed")
    if missing:
        missing = list(dict.fromkeys(missing))
        raise KhetError(
            422,
            "GATE_CHECKS_INCOMPLETE",
            "Required checks are incomplete.",
            "ज़रूरी जाँचें पूरी नहीं हैं।",
            field="checks",
            details={"missing": missing},
        )

    mode = body.verification_mode
    preset_mode = False
    if mode == "preset_attested":
        preset_id = tx.session.get("preset_id")
        if not preset_id:
            raise KhetError(422, "GATE_CHECKS_UNKNOWN", "preset_attested requires a preset session.", "प्रीसेट सत्र में ही preset_attested मान्य है।")
        try:
            load_preset(load_settings().khet_preset_dir, preset_id)
            preset_mode = True
        except KhetError:
            preset_mode = False
            raise

    if n == 6:
        if tx.session["plan"].get("status") != "compiled":
            raise KhetError(409, "GATE_NOT_AWAITING", "The plan is not compiled.", "योजना अभी तैयार नहीं है।")
        if mode != "electrician_signed" and not preset_mode:
            raise KhetError(
                422,
                "GATE_CHECKS_INCOMPLETE",
                "G6 requires electrician_signed or preset_attested.",
                "G6 में electrician_signed या preset_attested ज़रूरी है।",
                field="verification_mode",
            )
    elif n == 1:
        device_fix = evidence.get("device_fix")
        if mode == "on_site" and device_fix:
            plot = tx.session["plot"]
            distance_m = haversine_km(
                device_fix["lat"],
                device_fix["lng"],
                plot["centroid"]["lat"],
                plot["centroid"]["lng"],
            ) * 1000
            if distance_m <= 150 and device_fix["accuracy_m"] <= 50:
                mode = "on_site"
            else:
                mode = "remote_attested"
                tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif mode == "on_site":
            mode = "remote_attested"
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif mode == "remote_attested":
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif mode is None:
            mode = "remote_attested"
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
        elif not preset_mode:
            mode = "remote_attested"
            tx.session.setdefault("plan", {})["confidence"] = "reduced"
    elif mode is None:
        mode = "on_site"

    if mode == "preset_attested" and not preset_mode:
        raise KhetError(422, "GATE_CHECKS_UNKNOWN", "preset_attested requires a preset session.", "प्रीसेट सत्र में ही preset_attested मान्य है।")

    gate.update(
        status="passed",
        checks={key: True for key in required},
        evidence=evidence,
        verification_mode=mode,
        verified_at=clock.now_iso(),
        rejected_reason=None,
    )
    normalize_locks(tx.session["gates"])
    if n == 6:
        tx.session["plan"]["status"] = "commissioned"
        tx.session["plan"]["confidence"] = tx.session["plan"].get("confidence", "normal")
    tx.touch(n, clock.now_iso())
    return gate


