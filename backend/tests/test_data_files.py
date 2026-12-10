import gzip
import json
import subprocess
import sys
from datetime import date, timezone
from pathlib import Path

from app.clock import Clock
from app.data.loader import get_bundle, load_bundle, snapshot_hash


ROOT = Path(__file__).resolve().parents[2]


def test_clock_uses_utc_and_indian_dates(clock):
    assert clock.now().tzinfo == timezone.utc
    assert clock.now_iso() == "2026-12-02T09:30:00Z"
    assert clock.today_ist() == date(2026, 12, 2)
    assert isinstance(Clock().today_ist(), date)


def test_load_bundle_and_hashes(data):
    assert data.pipe_inner_mm[63] == 58.0
    assert all(isinstance(size, int) for size in data.pipe_inner_mm)
    assert data.catalog["FLT-DISC-2"]["pack_size"] == 1
    assert load_bundle().data_version == load_bundle().data_version
    before = snapshot_hash(data)
    assert snapshot_hash(data) == before
    separate_bundle = load_bundle()
    before_list_change = snapshot_hash(separate_bundle)
    separate_bundle.state_centroids.append({"state_code": "TEST"})
    assert snapshot_hash(separate_bundle) != before_list_change
    assert get_bundle() is data


def test_locales_have_matching_keys(data):
    english, hindi = data.i18n["en"], data.i18n["hi"]
    assert set(english["strings"]) == set(hindi["strings"])
    assert set(english["plan_text"]) == set(hindi["plan_text"])


def test_presets_are_complete(preset):
    expected_files = {
        "nashik_onion_1_5ha",
        "karnal_wheat_3_2ha",
        "jalna_tomato_0_8ha",
    }
    required = {
        "plot",
        "crop",
        "soil",
        "resources",
        "hydraulics",
        "subsidy",
        "label_en",
        "label_hi",
        "locale",
        "preset_id",
    }
    for preset_id in expected_files:
        value = preset(preset_id)
        assert value["preset_id"] == preset_id
        assert required <= value.keys()
        assert value["hydraulics"]["power_start_local"] == "06:00"

    jalna = preset("jalna_tomato_0_8ha")
    expected_jalna = {
        "preset_id": "jalna_tomato_0_8ha",
        "label_en": "Jalna · 0.8 ha Tomato · Diesel Pump",
        "label_hi": "जालना · 0.8 हेक्टेयर टमाटर · डीज़ल पंप",
        "locale": "en",
        "plot": {
            "pin": {"lat": 19.840362, "lng": 75.880478, "accuracy_m": 15},
            "polygon": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [75.880000, 19.840000],
                        [75.880955, 19.840000],
                        [75.880955, 19.840723],
                        [75.880000, 19.840723],
                        [75.880000, 19.840000],
                    ]
                ],
            },
            "state_code": "MH",
            "district_code": "MH_JALNA",
            "bigha_state_code": "MH",
            "ha_per_bigha_override": None,
        },
        "crop": {"crop_id": "tomato", "sowing_date_offset_days": -10},
        "soil": {
            "mode": "shc_card",
            "sample_status": "collected",
            "n_kg_ha": 230,
            "p_kg_ha": 12,
            "k_kg_ha": 150,
            "ph": 8.7,
            "ec_ds_m": 1.4,
            "oc_pct": 0.42,
        },
        "resources": {
            "budget_inr": 70000,
            "smartphone_comfort": "high",
            "network_type": "4g",
            "has_spare_android": True,
            "spare_android": {"android_version": 12, "ram_gb": 4},
            "inventory": {
                "pump": {
                    "present": True,
                    "pump_type": "diesel",
                    "hp": 5,
                    "starter_type": "none",
                    "age_years": 6,
                },
                "mainline": {
                    "present": True,
                    "diameter_mm": 50,
                    "length_m": 60,
                    "material": "hdpe",
                },
                "filter": {"present": False},
                "sump_tank_l": 0,
                "existing_drip_ha": 0,
                "existing_sprinkler_ha": 0,
            },
        },
        "hydraulics": {
            "water_source": "open_well",
            "pump_hp": 5,
            "pipe_diameter_mm": 50,
            "pipe_material": "hdpe",
            "distance_m": 60,
            "power_source": "diesel",
            "power_hours_per_day": 8,
            "power_start_local": "06:00",
            "container_capacity_l": 40,
            "bucket_runs_l": [22, 22, 23],
            "irrigation_method": "drip",
            "deficit_resolution": "accept_deficit_irrigation",
            "design_et0_mm_day_seed": 5.2,
        },
        "subsidy": {
            "total_landholding_ha": 0.8,
            "dealer_quote_inr": None,
            "subsidy_pursued": True,
            "docs_ready": {
                "land_record": True,
                "id_proof": True,
                "bank_passbook": True,
                "dealer_quote": True,
            },
            "bis_marks_verified": True,
        },
    }
    assert jalna == expected_jalna


def test_data_and_presets_meet_gzip_limits():
    for path in (ROOT / "public" / "data").glob("*.json"):
        assert len(gzip.compress(path.read_bytes())) <= 25_600
    for path in (ROOT / "public" / "presets").glob("*.json"):
        assert len(gzip.compress(path.read_bytes())) <= 15_360


def test_data_checker_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_data.py")],
        cwd=ROOT.parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
