import json
from pathlib import Path

import pytest

from app.clock import Clock
from app.data.loader import get_bundle


ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="session", autouse=True)
def fixed_today():
    import os

    os.environ["KHET_TODAY"] = "2026-12-02"


@pytest.fixture
def data():
    return get_bundle()


@pytest.fixture
def clock():
    return Clock("2026-12-02")


@pytest.fixture
def preset():
    def load(preset_id: str) -> dict:
        path = ROOT / "public" / "presets" / f"{preset_id}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    return load
