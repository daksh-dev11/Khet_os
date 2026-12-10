from app.engine.electrics import profile_constants


def test_nashik_electrical_constants():
    a = profile_constants(5, "three")
    assert abs(a["rated_current_a"] - 7.63) < 0.01
    assert abs(a["dry_run_threshold_a"] - 4.96) < 0.01


def test_karnal_electrical_constants():
    a = profile_constants(10, "three")
    assert abs(a["rated_current_a"] - 15.26) < 0.01
    assert abs(a["dry_run_threshold_a"] - 9.92) < 0.01


def test_single_phase_electrical_constants():
    a = profile_constants(3, "single")
    assert abs(a["rated_current_a"] - 17.30) < 0.01
