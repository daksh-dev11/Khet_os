from app.engine.audit import retrofit
from app.models.stage3 import AuditRetrofitRequest
from app.models.stage1 import Stage1Data


def test_nashik_reuse(data, clock):
    req = AuditRetrofitRequest(
        budget_inr=100000, smartphone_comfort="medium", network_type="3g",
        has_spare_android=True,
        spare_android={"android_version": 11, "ram_gb": 3},
        inventory={
            "pump": {"present": True, "pump_type": "electric_3phase", "hp": 5, "starter_type": "dol", "age_years": 4},
            "mainline": {"present": True, "diameter_mm": 63, "length_m": 120, "material": "pvc"},
            "filter": {"present": False},
        },
    )
    session = {"plot": {"area_ha": 1.5}}
    result = retrofit(req, session, data, clock)
    resources = result.sections["resources"]
    assert resources["budget_inr_per_ha"] == 66667
    assert resources["gateway_qualified"] is True
    assert resources["inventory"]["pump"]["reuse_status"] == "reuse_as_is"
    assert resources["inventory"]["pump"]["starter_reuse_status"] == "reuse_as_is"
    assert resources["inventory"]["filter"]["reuse_status"] == "absent"
