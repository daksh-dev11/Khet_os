from __future__ import annotations

import gzip
import json
import os
import uuid

import httpx
import pytest
import respx

from app.config import load_settings
from app.data.loader import get_bundle, snapshot_hash
from app.db import MemoryStore
from app.main import create_app


@pytest.mark.asyncio
async def test_preset_apply_stage6(respx_mock):
    os.environ["KHET_TODAY"] = "2026-12-02"
    os.environ["ALLOWED_ORIGIN"] = "http://localhost:3000"
    settings = load_settings()
    app = create_app(MemoryStore(), settings)
    headers = {"X-Device-Id": str(uuid.uuid4()), "X-Session-Id": str(uuid.uuid4())}
    before = snapshot_hash(get_bundle())

    respx_mock.get(url__regex=r"https://api\.open-meteo\.com/v1/forecast.*").mock(
        return_value=httpx.Response(
            200,
            json={
                "daily": {
                    "precipitation_sum": [0.0] * 7,
                    "et0_fao_evapotranspiration": [3.1] * 7,
                }
            },
        )
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/v1/presets/nashik_onion_1_5ha/apply?stage=6",
            headers=headers,
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["stage_reached"] == 6
        assert body["data"]["plan"]["gross_inr"] == 126800
        assert len(body["data"]["plan"]["zones"]) == 3
        assert len(body["data"]["plan"]["delta_bom"]) == 7
        assert all(body["gates"][f"G{i}"]["status"] == "passed" for i in range(1, 6))
        assert body["gates"]["G6"]["status"] == "awaiting_hitl"

        raw = json.dumps(body, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        assert len(gzip.compress(raw)) < 15360

        sim = await client.post("/v1/simulator/profile", headers=headers, json={})
        assert sim.status_code == 200

        submit = await client.post(
            "/v1/gates/G6/submit",
            headers=headers,
            json={
                "input_hash": body["gates"]["G6"]["input_hash"],
                "checks": {
                    "handover_cards_shared": True,
                    "earthing_verified": True,
                    "ct_sensor_and_relay_installed": True,
                    "live_cutoff_test_done": True,
                },
                "evidence": {"dry_run_fault_test_passed": True},
                "verification_mode": "preset_attested",
            },
        )
        assert submit.status_code == 200
        assert submit.json()["gates"]["G6"]["status"] == "passed"
        assert submit.json()["data"]["plan_status"] == "commissioned"

    assert snapshot_hash(get_bundle()) == before
