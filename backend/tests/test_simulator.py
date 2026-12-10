from app.engine.simulator import build_profile, dry_run_oracle
from tests.helpers import run_engines


def test_t_sim1_profile_and_oracle(data, clock, respx_mock):
    s = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    profile = build_profile(s)
    assert len(profile["current_a_series"]) == 60
    assert len(profile["flow_lph_series"]) == 60
    assert dry_run_oracle(profile)["trip_tick"] == 5


def test_non_electric_and_absent_pump_profile(data, clock, respx_mock):
    s = run_engines("jalna_tomato_0_8ha", 6, data, clock, respx_mock)
    profile = build_profile(s)
    assert profile["profile_basis"] == "equivalent_electric_demo"
