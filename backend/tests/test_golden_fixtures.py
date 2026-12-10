import json
from pathlib import Path

from pyproj import Geod
from shapely.geometry import shape

from app.data.loader import snapshot_hash
from app.engine.simulator import build_profile, dry_run_oracle
from tests.helpers import run_engines


def test_golden_fixtures_and_data_immutability(preset, data, clock, respx_mock):
    golden = Path(__file__).resolve().parent / "golden"
    golden.mkdir(parents=True, exist_ok=True)

    preset_data = preset("nashik_onion_1_5ha")
    polygon = preset_data["plot"]["polygon"]
    geod = Geod(ellps="WGS84")
    area_m2, _ = geod.geometry_area_perimeter(shape(polygon))
    area_m2 = abs(area_m2)
    (golden / "area_nashik.json").write_text(
        json.dumps({"polygon": polygon, "area_m2": area_m2}, ensure_ascii=False),
        encoding="utf-8",
    )

    session = run_engines("nashik_onion_1_5ha", 6, data, clock, respx_mock)
    profile = build_profile(session)
    oracle = dry_run_oracle(profile)
    (golden / "sim_dry_run.json").write_text(
        json.dumps({"profile": profile, "oracle": oracle}, ensure_ascii=False),
        encoding="utf-8",
    )

    assert json.loads((golden / "area_nashik.json").read_text(encoding="utf-8"))["area_m2"] > 0
    assert json.loads((golden / "sim_dry_run.json").read_text(encoding="utf-8"))["oracle"]["trip_tick"] == 5

    before = snapshot_hash(data)
    for preset_id in (
        "nashik_onion_1_5ha",
        "karnal_wheat_3_2ha",
        "jalna_tomato_0_8ha",
    ):
        run_engines(preset_id, 6, data, clock, respx_mock)
    assert snapshot_hash(data) == before
