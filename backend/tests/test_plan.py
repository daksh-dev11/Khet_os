import gzip
import json

from app.engine.plan import response_view
from tests.helpers import run_engines


def test_compile_all_presets(data, clock, respx_mock):
    a = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    b = run_engines("karnal_wheat_3_2ha", 6, data, clock, respx_mock)
    c = run_engines("jalna_tomato_0_8ha", 6, data, clock, respx_mock)
    assert a["plan"]["zone_count"] == 3
    assert b["plan"]["zone_count"] == 2
    assert c["plan"]["zone_count"] == 4
    assert len(a["plan"]["delta_bom"]) == 7
    assert abs(a["plan"]["electrician_card"]["rated_current_a"] - 7.63) < 0.01
    assert abs(b["plan"]["electrician_card"]["rated_current_a"] - 15.26) < 0.01
    assert sum(slot["run_minutes"] for slot in c["plan"]["irrigation_schedule"]) <= 408.1
    assert "DEFICIT_IRRIGATION" in c["plan"]["flags"]
    for session in (a, b, c):
        view = response_view(session["plan"])
        assert "simulator_profile" not in view
        payload = json.dumps(view, ensure_ascii=False).encode("utf-8")
        assert len(gzip.compress(payload)) < 15360
        assert len(session["plan"]["schedule_7d"]) == 7
        assert session["plan"]["mandi_card"]["docs_required"]
        assert session["plan"]["electrician_card"]["wiring_steps"]
