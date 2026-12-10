from __future__ import annotations

from app.gates.submit import required_checks
from app.models.session import new_session


def test_required_checks_by_stage():
    session = new_session("device", "session")
    assert required_checks(1, session) == [
        "boundary_matches_field",
        "crop_and_sowing_confirmed",
        "area_reasonable_confirmed",
    ]
    session["soil"] = {"mode": "shc_card"}
    assert "soil_values_copied_from_card" in required_checks(2, session)
    session["resources"] = {"inventory": {"pump": {"present": True}, "mainline": {"present": True}}, "has_spare_android": True}
    assert required_checks(3, session) == [
        "inventory_physically_seen",
        "pump_nameplate_read",
        "pipe_measured",
        "spare_phone_tested",
    ]

