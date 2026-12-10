import asyncio
import datetime
import json
from pathlib import Path
from shapely.geometry import shape

from app.clock import Clock
from app.engine.geo import analyze_plot
from app.engine.kvk import nearest
from app.models.stage1 import PlotAnalyzeRequest
from app.models.stage2 import KvkNearestRequest


ROOT = Path(__file__).resolve().parents[2]


def test_sampling_plan(data):
    preset = json.loads((ROOT / "public" / "presets" / "nashik_onion_1_5ha.json").read_text(encoding="utf-8"))
    req = PlotAnalyzeRequest(**preset["plot"], crop_id="onion", sowing_date=datetime.date(2026, 11, 12))
    result = asyncio.run(analyze_plot(req, {}, data, Clock("2026-12-02")))
    session = {"plot": result.sections["plot"], "kvk": {}, "crop": result.sections["crop"]}
    kvk_result = nearest(KvkNearestRequest(), session, data, Clock("2026-12-02"))
    plan = kvk_result.sections["soil"]["sampling_plan"]
    assert plan["composite_samples"] == 1
    assert plan["points_per_composite"] == 10
    poly = shape(session["plot"]["polygon"])
    assert all(shape(feature["geometry"]).within(poly) for feature in plan["points"]["features"])
