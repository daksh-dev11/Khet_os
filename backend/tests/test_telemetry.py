import uuid

import httpx
import pytest

from app.config import load_settings
from app.db import MemoryStore
from app.main import create_app


@pytest.fixture
async def telemetry_client():
    store = MemoryStore()
    app = create_app(store, load_settings())
    device_id = str(uuid.uuid4())
    session_id = str(uuid.uuid4())
    headers = {"X-Device-Id": device_id, "X-Session-Id": session_id}
    async with store.locked(device_id, session_id, create=True):
        pass
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client, store, headers, device_id, session_id


async def set_simulator_profile(store, device_id, session_id):
    async with store.locked(device_id, session_id, create=False) as tx:
        tx.session["plan"] = {
            "status": "compiled",
            "simulator_profile": {
                "dry_run_threshold_a": 2.5,
                "overcurrent_threshold_a": 12.5,
            },
        }


@pytest.mark.asyncio
async def test_telemetry_ingest(telemetry_client):
    client, store, headers, device_id, session_id = telemetry_client
    reading = {
        "current_a": 7.2,
        "flow_lph": 1200.0,
        "voltage_v": 230.0,
        "soil_moisture_pct": 45.0,
        "valve_id": "V1",
    }
    response = await client.post(
        "/v1/telemetry/ingest", headers=headers, json=reading
    )
    assert response.status_code == 200
    body = response.json()
    assert body["current_a"] == reading["current_a"]
    assert body["flow_lph"] == reading["flow_lph"]
    assert body["voltage_v"] == reading["voltage_v"]
    assert body["soil_moisture_pct"] == reading["soil_moisture_pct"]
    assert body["valve_id"] == "V1"
    assert body["source"] == "esp32"
    assert body["fault"] is None
    assert body["received_at"].endswith("Z")

    session = await store.read_session(device_id, session_id)
    assert session["telemetry"] == body


@pytest.mark.asyncio
async def test_telemetry_latest_returns_saved_reading(telemetry_client):
    client, store, headers, device_id, session_id = telemetry_client
    empty = await client.get("/v1/telemetry/latest", headers=headers)
    assert empty.status_code == 200
    assert empty.json() is None

    reading = {
        "current_a": 7.2,
        "flow_lph": 1200.0,
        "voltage_v": 230.0,
        "soil_moisture_pct": 45.0,
        "valve_id": "V1",
    }
    await client.post("/v1/telemetry/ingest", headers=headers, json=reading)
    latest = await client.get("/v1/telemetry/latest", headers=headers)
    assert latest.status_code == 200
    assert latest.json()["current_a"] == reading["current_a"]
    assert latest.json()["valve_id"] == "V1"

    session = await store.read_session(device_id, session_id)
    assert session["telemetry"] == latest.json()


@pytest.mark.asyncio
async def test_telemetry_dry_run_fault(telemetry_client):
    client, store, headers, device_id, session_id = telemetry_client
    await set_simulator_profile(store, device_id, session_id)

    response = await client.post(
        "/v1/telemetry/ingest",
        headers=headers,
        json={
            "current_a": 2.4,
            "flow_lph": 0.0,
            "voltage_v": 230.0,
            "soil_moisture_pct": 20.0,
        },
    )
    assert response.status_code == 200
    assert response.json()["fault"] == "dry_run"


@pytest.mark.asyncio
async def test_telemetry_overcurrent_fault(telemetry_client):
    client, store, headers, device_id, session_id = telemetry_client
    await set_simulator_profile(store, device_id, session_id)

    response = await client.post(
        "/v1/telemetry/ingest",
        headers=headers,
        json={
            "current_a": 12.6,
            "flow_lph": 1200.0,
            "voltage_v": 230.0,
            "soil_moisture_pct": 45.0,
        },
    )
    assert response.status_code == 200
    assert response.json()["fault"] == "overcurrent"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "field,value",
    [
        ("current_a", -0.1),
        ("flow_lph", -1.0),
        ("voltage_v", -5.0),
        ("soil_moisture_pct", -1.0),
        ("soil_moisture_pct", 100.1),
    ],
)
async def test_telemetry_ingest_rejects_out_of_bounds(telemetry_client, field, value):
    client, _store, headers, _device_id, _session_id = telemetry_client
    reading = {
        "current_a": 7.2,
        "flow_lph": 1200.0,
        "voltage_v": 230.0,
        "soil_moisture_pct": 45.0,
    }
    reading[field] = value
    response = await client.post("/v1/telemetry/ingest", headers=headers, json=reading)
    assert response.status_code == 422
