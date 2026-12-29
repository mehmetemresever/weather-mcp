"""Unit tests for weather-mcp (uses mocked HTTP responses for fast offline testing)."""

import asyncio
import httpx
import server


class _FakeResponse:
    def __init__(self, payload: dict):
        self._payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self._payload


class _FakeAsyncClient:
    def __init__(self, responses: list[dict]):
        self._responses = list(responses)

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url: str, params: dict | None = None):
        return _FakeResponse(self._responses.pop(0))


def test_get_daily_weather_success(monkeypatch):
    fake_responses = [
        {"results": [{"name": "Istanbul", "country": "Turkey", "latitude": 41.01, "longitude": 28.97}]},
        {
            "timezone": "Europe/Istanbul",
            "daily": {
                "time": ["2026-12-29", "2026-12-30"],
                "weather_code": [2, 61],
                "temperature_2m_max": [12.5, 10.1],
                "temperature_2m_min": [6.2, 5.0],
                "precipitation_probability_max": [20, 75],
            },
        },
    ]
    monkeypatch.setattr(httpx, "AsyncClient", lambda timeout: _FakeAsyncClient(fake_responses))

    result = asyncio.run(server.get_daily_weather("Istanbul", days=2))
    assert result["city"] == "Istanbul"
    assert len(result["daily_forecast"]) == 2
    assert result["daily_forecast"][0]["condition"] == "Partly cloudy"
    assert result["daily_forecast"][1]["condition"] == "Slight rain"


def test_get_daily_weather_invalid_days():
    result = asyncio.run(server.get_daily_weather("Istanbul", days=15))
    assert "error" in result


def test_get_daily_weather_city_not_found(monkeypatch):
    monkeypatch.setattr(httpx, "AsyncClient", lambda timeout: _FakeAsyncClient([{"results": []}]))
    result = asyncio.run(server.get_daily_weather("AtlantisNowhere", days=1))
    assert "error" in result
