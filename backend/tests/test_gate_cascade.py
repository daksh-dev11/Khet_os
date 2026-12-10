from __future__ import annotations

import copy

from app.gates.hashing import request_hash
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import SoilClassifyRequest
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage4 import HydraulicsRequest
from app.models.stage5 import SubsidyMatchRequest


def test_request_hash_fields(preset, clock):
    models = [
        preset("nashik_onion_1_5ha"),
        preset("nashik_onion_1_5ha"),
    ]
    del models
    plot = PlotAnalyzeRequest(
        locale="en",
        preset_id="nashik_onion_1_5ha",
        pin={"lat": 20.011452, "lng": 73.790717},
        polygon={"type": "Polygon", "coordinates": [[[73.79, 20.011], [73.7914, 20.011], [73.7914, 20.0119], [73.79, 20.0119], [73.79, 20.011]]]},
        crop_id="onion",
        sowing_date="2026-11-10",
    )
    before = request_hash(plot)
    changed = plot.model_copy(update={"locale": "hi"})
    assert request_hash(changed) == before
    changed = plot.model_copy(update={"preset_id": None})
    assert request_hash(changed) == before

    requests = [
        (PlotAnalyzeRequest, plot),
        (SoilClassifyRequest, SoilClassifyRequest(mode="district_baseline")),
        (AuditRetrofitRequest, AuditRetrofitRequest(budget_inr=50000, smartphone_comfort="medium", network_type="4g")),
        (HydraulicsRequest, HydraulicsRequest(water_source="borewell", pipe_diameter_mm=50, pipe_material="pvc", distance_m=100, power_source="three_phase", container_capacity_l=40)),
        (SubsidyMatchRequest, SubsidyMatchRequest(total_landholding_ha=1.5)),
    ]
    for cls, req in requests:
        dump = req.model_dump(mode="json")
        assert len(req.model_fields) > 0
        assert isinstance(dump, dict)

