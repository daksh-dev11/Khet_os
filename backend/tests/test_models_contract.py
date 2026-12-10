import pytest
from pydantic import ValidationError

from app.models import common
from app.models.session import new_session, SessionTx
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage4 import HydraulicsRequest


def test_new_session_shape():
    session = new_session("d1", "s1")
    assert session["_requests"] == {}
    assert session["gates"]["G1"]["status"] == "active"
    assert all(session["gates"][f"G{i}"]["status"] == "locked" for i in range(2, 7))
    assert session["gates"]["G1"]["verification_mode"] is None


def test_plot_polygon_codes():
    with pytest.raises(ValidationError) as exc:
        common.PlotPolygon.model_validate({"type": "Polygon", "coordinates": [[[73.0, 20.0], [73.1, 20.0], [73.0, 20.0]]]})
    assert "PLOT_POLYGON_TOO_FEW_POINTS" in str(exc.value)


def test_merge_keep_existing_none():
    tx = SessionTx({"plot": {"district_code": "MH_NASHIK"}}, {})
    tx.merge({"plot": {"district_code": None}}, keep_existing_on_none=True)
    assert tx.session["plot"]["district_code"] == "MH_NASHIK"
    tx.merge({"plot": {"district_code": "MH_JALNA"}}, keep_existing_on_none=False)
    assert tx.session["plot"]["district_code"] == "MH_JALNA"


def test_power_start_default():
    req = HydraulicsRequest.model_validate({
        "water_source": "open_well", "pipe_diameter_mm": 63, "pipe_material": "pvc",
        "distance_m": 120, "power_source": "three_phase", "container_capacity_l": 60,
    })
    assert req.power_start_local == "06:00"
