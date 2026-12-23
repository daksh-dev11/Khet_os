from __future__ import annotations

import os
import uuid

import httpx
import pytest

from app.config import load_settings
from app.db import MemoryStore
from app.main import create_app


@pytest.fixture
def settings():
    os.environ["KHET_TODAY"] = "2026-12-02"
    os.environ.setdefault("ALLOWED_ORIGIN", "http://localhost:3000")
    return load_settings()


@pytest.fixture
def client(settings):
    transport = httpx.ASGITransport(app=create_app(MemoryStore(), settings))
    return httpx.AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.asyncio
async def test_api_contract(client):
    preflight = await client.options(
        "/v1/plot/analyze",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-device-id,x-session-id",
        },
    )
    assert preflight.status_code == 200
    assert "x-device-id" in preflight.headers["access-control-allow-headers"].lower()

    production_preflight = await client.options(
        "/v1/health",
        headers={
            "Origin": "https://khet-os-two.vercel.app",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type,x-device-id,x-session-id",
        },
    )
    assert production_preflight.status_code == 200
    assert production_preflight.headers["access-control-allow-origin"] == (
        "https://khet-os-two.vercel.app"
    )

    health = await client.get("/v1/health")
    assert health.status_code == 200
    assert health.json()["data_version"].startswith("sha256:")

    preset = await client.get("/v1/presets/nashik_onion_1_5ha")
    assert preset.status_code == 200
    assert preset.json()["preset_id"] == "nashik_onion_1_5ha"

    missing = await client.get("/v1/presets/not_a_preset")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "PRESET_NOT_FOUND"

    headers = {"X-Device-Id": str(uuid.uuid4()), "X-Session-Id": "bad"}
    bad = await client.post("/v1/plot/analyze", headers=headers, json={})
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "SESSION_HEADERS_MISSING"

