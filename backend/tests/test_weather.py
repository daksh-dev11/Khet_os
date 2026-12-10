import datetime

import httpx
import respx

from app.engine.weather import get_daily_weather, reset_cache


@respx.mock
def test_cache_and_fallback(data, clock):
    reset_cache()
    route = respx.get(url__startswith="https://api.open-meteo.com/v1/forecast").mock(
        return_value=httpx.Response(200, json={"daily": {
            "precipitation_sum": [1] * 7,
            "et0_fao_evapotranspiration": [5] * 7,
        }})
    )
    import asyncio
    first = asyncio.run(get_daily_weather(20.0, 73.0, datetime.date(2026, 12, 2), "MH_NASHIK", "MH", {"et0_climatology": data.et0_climatology}, clock))
    second = asyncio.run(get_daily_weather(20.0, 73.0, datetime.date(2026, 12, 2), "MH_NASHIK", "MH", {"et0_climatology": data.et0_climatology}, clock))
    assert first[0] == "open_meteo"
    assert second[0] == "cache"
    assert route.call_count == 1
