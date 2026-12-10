import json
from pathlib import Path
from shapely.geometry import shape

from app.engine.zones import split_equal_area


ROOT = Path(__file__).resolve().parents[2]


def test_nashik_three_zones():
    preset = json.loads((ROOT / "public" / "presets" / "nashik_onion_1_5ha.json").read_text(encoding="utf-8"))
    polygon = preset["plot"]["polygon"]
    strips = split_equal_area(polygon, 3, 14989.759674966334)
    areas = [strip.area_m2 for strip in strips]
    assert max(areas) - min(areas) < 0.005 * sum(areas) / len(areas)
    assert split_equal_area(polygon, 1, 14989.759674966334)[0].geom_lnglat.equals(shape(polygon))
