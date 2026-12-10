from __future__ import annotations

from typing import Literal


def profile_constants(hp: float, phase: Literal["single", "three"]) -> dict:
    if phase == "three":
        rated = hp * 746 / (1.732 * 415 * 0.80 * 0.85)
    else:
        rated = hp * 746 / (230 * 0.75 * 0.75)
    return {
        "rated_current_a": rated,
        "dry_run_threshold_a": 0.65 * rated,
        "overcurrent_threshold_a": 1.25 * rated,
        "dry_run_confirm_s": 5,
        "dry_run_sim_current_a": 0.35 * rated,
    }
