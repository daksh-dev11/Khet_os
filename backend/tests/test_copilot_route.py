from __future__ import annotations

import json
import os
import uuid
from dataclasses import replace

import httpx
import pytest

from app.config import load_settings
from app.db import MemoryStore
from app.main import create_app

LLM_URL = "https://llm.test/v1/chat/completions"
PRESET_A_URL = "/v1/presets/nashik_onion_1_5ha/apply?stage=6"


def _app(api_key: str = "test-key"):
    os.environ["KHET_TODAY"] = "2026-12-02"
    settings = replace(
        load_settings(),
        llm_base_url="https://llm.test/v1",
        llm_api_key=api_key,
        llm_model="test-model",
    )
    return create_app(MemoryStore(), settings)


def _headers():
    return {
        "X-Device-Id": str(uuid.uuid4()),
        "X-Session-Id": str(uuid.uuid4()),
    }


def _mock_weather(respx_mock):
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


async def _compile(client: httpx.AsyncClient, headers: dict[str, str]):
    response = await client.post(PRESET_A_URL, headers=headers)
    assert response.status_code == 200, response.text


def _provider_response(text: str):
    return httpx.Response(
        200,
        json={"choices": [{"message": {"content": text}}]},
    )


@pytest.mark.asyncio
async def test_valid_reply_and_scrubbed_question_are_sent(respx_mock):
    _mock_weather(respx_mock)
    provider = respx_mock.post(LLM_URL).mock(
        return_value=_provider_response(
            "Your plan has 3 zones, ₹1,26,800, and 164 minutes."
        )
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app()),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "Call me 123-456-7890 please", "locale": "en"},
        )

    assert response.status_code == 200, response.text
    assert response.json()["source"] == "llm"
    assert response.json()["error"] is None
    payload = json.loads(provider.calls[0].request.content)
    assert set(payload) == {"model", "temperature", "max_tokens", "messages"}
    user_message = payload["messages"][1]["content"]
    assert "QUESTION=Call me [removed] please" in user_message
    assert "123-456-7890" not in user_message
    assert "123-456-7890" not in provider.calls[0].request.content.decode()
    assert "PLAN_JSON=" in user_message


@pytest.mark.asyncio
async def test_numeric_leak_returns_templated_fallback(respx_mock):
    _mock_weather(respx_mock)
    respx_mock.post(LLM_URL).mock(return_value=_provider_response("Your plan has 7 zones."))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app()),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "Explain the plan", "locale": "en"},
        )

    assert response.status_code == 200
    answer = response.json()
    assert answer["source"] == "fallback"
    assert answer["error"] == "COPILOT_NUMERIC_LEAK_BLOCKED"
    assert "3 zones" in answer["answer"]
    assert "₹1,26,800" in answer["answer"]


@pytest.mark.asyncio
async def test_provider_timeout_returns_fallback(respx_mock):
    _mock_weather(respx_mock)
    respx_mock.post(LLM_URL).mock(
        side_effect=httpx.ReadTimeout("provider timed out")
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app()),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "Explain the plan", "locale": "en"},
        )

    assert response.status_code == 200
    assert response.json()["error"] == "COPILOT_TIMEOUT"
    assert response.json()["source"] == "fallback"


@pytest.mark.asyncio
async def test_malformed_provider_json_returns_provider_error_fallback(respx_mock):
    _mock_weather(respx_mock)
    respx_mock.post(LLM_URL).mock(return_value=httpx.Response(200, content=b"{"))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app()),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "Explain the plan", "locale": "en"},
        )

    assert response.status_code == 200
    assert response.json()["error"] == "COPILOT_PROVIDER_ERROR"
    assert response.json()["source"] == "fallback"


@pytest.mark.asyncio
async def test_missing_api_key_returns_offline_fallback(respx_mock):
    _mock_weather(respx_mock)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app(api_key="")),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "Explain the plan", "locale": "en"},
        )

    assert response.status_code == 200
    assert response.json()["error"] == "COPILOT_OFFLINE_FAQ"
    assert response.json()["source"] == "fallback"


@pytest.mark.asyncio
async def test_eleventh_question_in_hour_is_rate_limited(respx_mock):
    _mock_weather(respx_mock)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app(api_key="")),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        for _ in range(10):
            response = await client.post(
                "/v1/copilot/ask",
                headers=headers,
                json={"question": "Explain the plan", "locale": "en"},
            )
            assert response.status_code == 200
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "Explain the plan", "locale": "en"},
        )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "COPILOT_RATE_LIMITED"
    assert response.json()["error"]["retryable"] is True


@pytest.mark.asyncio
async def test_uncompiled_session_is_rejected_and_route_is_not_gate_locked():
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app(api_key="")),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/v1/copilot/ask",
            headers=_headers(),
            json={"question": "Explain the plan", "locale": "en"},
        )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "COPILOT_NO_VERIFIED_SUMMARY"


@pytest.mark.asyncio
async def test_hindi_locale_uses_hindi_fallback(respx_mock):
    _mock_weather(respx_mock)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=_app(api_key="")),
        base_url="http://test",
    ) as client:
        headers = _headers()
        await _compile(client, headers)
        response = await client.post(
            "/v1/copilot/ask",
            headers=headers,
            json={"question": "योजना समझाएँ", "locale": "hi"},
        )

    assert response.status_code == 200
    answer = response.json()
    assert answer["error"] == "COPILOT_OFFLINE_FAQ"
    assert answer["source"] == "fallback"
    assert "आपकी योजना में 3 ज़ोन हैं" in answer["answer"]
    assert "आपका भुगतान" in answer["answer"]
