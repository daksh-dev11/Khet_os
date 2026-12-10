import asyncio
import datetime
import json
from pathlib import Path

from app.clock import Clock
from app.engine.geo import analyze_plot
from app.models.stage1 import PlotAnalyzeRequest


ROOT = Path(__file__).resolve().parents[2]


def _preset(name):
    return json.loads((ROOT / "public" / "presets" / name).read_text(encoding="utf-8"))


def test_nashik_preset(data):
    preset = _preset("nashik_onion_1_5ha.json")
    req = PlotAnalyzeRequest(**preset["plot"], crop_id=preset["crop"]["crop_id"],
                              sowing_date=datetime.date(2026, 11, 12))
    result = asyncio.run(analyze_plot(req, {}, data, Clock("2026-12-02")))
    assert result.validation_ok
    assert 1.45 <= result.sections["plot"]["area_ha"] <= 1.55
    assert result.sections["plot"]["state_code"] == "MH"
    assert result.sections["plot"]["district_code"] == "MH_NASHIK"
