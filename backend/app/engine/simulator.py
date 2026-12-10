from __future__ import annotations

import random

from app.engine import electrics

SEED = 0x4B484554
SERIES_LEN = 60


def build_profile(session: dict) -> dict:
    hyd = session["hydraulics"]
    zones = session["plan"]["zones"]
    hp = hyd["pump_hp"] or hyd["planned_pump_hp"]
    single = hyd["power_source"] == "single_phase"
    basis = "electric" if hyd["power_source"] in ("three_phase", "single_phase") else "equivalent_electric_demo"
    constants = electrics.profile_constants(hp, "single" if single else "three")
    rng = random.Random(SEED)
    current = [round(constants["rated_current_a"] * (1 + rng.uniform(-0.03, 0.03)), 2) for _ in range(SERIES_LEN)]
    flow = [round(hyd["q_lph"] * (1 + rng.uniform(-0.03, 0.03))) for _ in range(SERIES_LEN)]
    voltage = [round((230.0 if single else 415.0) * (1 + rng.uniform(-0.03, 0.03))) for _ in range(SERIES_LEN)]
    moisture = [round(31.2 + 0.05 * i + rng.uniform(-0.1, 0.1), 1) for i in range(SERIES_LEN)]
    dry_current = [round(constants["dry_run_sim_current_a"] * (1 + rng.uniform(-0.03, 0.03)), 2) for _ in range(SERIES_LEN)]
    dry_flow = [round(0.01 * hyd["q_lph"] * (1 + rng.uniform(-0.03, 0.03))) for _ in range(SERIES_LEN)]
    return {
        "profile_basis": basis,
        "rated_current_a": round(constants["rated_current_a"], 2),
        "dry_run_threshold_a": round(constants["dry_run_threshold_a"], 2),
        "overcurrent_threshold_a": round(constants["overcurrent_threshold_a"], 2),
        "dry_run_confirm_s": constants["dry_run_confirm_s"],
        "dry_run_sim_current_a": round(constants["dry_run_sim_current_a"], 2),
        "expected_flow_lph": hyd["q_lph"],
        "dry_flow_threshold_lph": round(0.05 * hyd["q_lph"], 1),
        "cooldown_s": 10,
        "series_len": 60,
        "current_a_series": current,
        "flow_lph_series": flow,
        "voltage_v_series": voltage,
        "soil_moisture_pct_series": moisture,
        "dry_current_a_series": dry_current,
        "dry_flow_lph_series": dry_flow,
        "zones": [
            {"zone_id": zone["zone_id"], "valve_id": zone["valve_id"], "run_minutes": zone["run_minutes"]}
            for zone in zones
        ],
    }


def dry_run_oracle(profile: dict) -> dict:
    return {
        "trip_tick": 5,
        "relay": "open",
        "pump_state": "off",
        "fault": "DRY_RUN",
    }
