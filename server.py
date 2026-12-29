"""Minimal Weather MCP Server using the free, keyless Open-Meteo API."""

import argparse
import os
import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("weather-mcp")

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HTTP_TIMEOUT = 10.0

WMO_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


def _describe_code(code: int | None) -> str:
    if code is None:
        return "Unknown"
    return WMO_CODES.get(code, f"Weather code {code}")


async def _geocode_city(client: httpx.AsyncClient, city: str) -> dict | None:
    """Resolve a city name to latitude, longitude, and normalized location metadata."""
    resp = await client.get(
        GEOCODING_URL,
        params={"name": city.strip(), "count": 1, "language": "en", "format": "json"},
    )
    resp.raise_for_status()
    results = resp.json().get("results") or []
    return results[0] if results else None


@mcp.tool()
async def get_current_weather(city: str) -> dict:
    """Get the current weather conditions for a city using the free Open-Meteo API.

    Args:
        city: City name (e.g., 'Istanbul', 'Ankara', 'London').
    """
    if not city.strip():
        return {"error": "City name cannot be empty."}

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        location = await _geocode_city(client, city)
        if not location:
            return {"error": f"City '{city}' not found. Check spelling and try again."}

        resp = await client.get(
            FORECAST_URL,
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
                "timezone": "auto",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    current = data.get("current", {})
    return {
        "city": location["name"],
        "country": location.get("country"),
        "timezone": data.get("timezone"),
        "observed_at": current.get("time"),
        "condition": _describe_code(current.get("weather_code")),
        "temperature_c": current.get("temperature_2m"),
        "feels_like_c": current.get("apparent_temperature"),
        "humidity_percent": current.get("relative_humidity_2m"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
    }


@mcp.tool()
async def get_daily_weather(city: str, days: int = 3) -> dict:
    """Get the daily weather forecast for a city (1 to 7 days) using Open-Meteo.

    Args:
        city: City name (e.g., 'Istanbul', 'Izmir', 'Berlin').
        days: Number of forecast days (between 1 and 7, default 3).
    """
    if not city.strip():
        return {"error": "City name cannot be empty."}
    if days < 1 or days > 7:
        return {"error": "Parameter 'days' must be between 1 and 7."}

    async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
        location = await _geocode_city(client, city)
        if not location:
            return {"error": f"City '{city}' not found. Check spelling and try again."}

        resp = await client.get(
            FORECAST_URL,
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "forecast_days": days,
                "timezone": "auto",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    daily = data.get("daily", {})
    dates = daily.get("time", [])
    codes = daily.get("weather_code", [])
    max_temps = daily.get("temperature_2m_max", [])
    min_temps = daily.get("temperature_2m_min", [])
    rain_probs = daily.get("precipitation_probability_max", [])

    forecast = [
        {
            "date": dates[i],
            "condition": _describe_code(codes[i] if i < len(codes) else None),
            "temp_min_c": min_temps[i] if i < len(min_temps) else None,
            "temp_max_c": max_temps[i] if i < len(max_temps) else None,
            "precipitation_probability_percent": (
                rain_probs[i] if i < len(rain_probs) else None
            ),
        }
        for i in range(len(dates))
    ]

    return {
        "city": location["name"],
        "country": location.get("country"),
        "timezone": data.get("timezone"),
        "days_requested": days,
        "daily_forecast": forecast,
    }


@mcp.resource("weather://api-info")
def api_info() -> str:
    """Metadata describing the upstream free weather API."""
    return (
        "Weather MCP Server powered by Open-Meteo (https://open-meteo.com/). "
        "Free, keyless geocoding and daily forecast API."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Weather MCP Server.")
    parser.add_argument(
        "--http",
        action="store_true",
        help="Run as a Streamable HTTP server (Custom MCP URL mode) instead of stdio.",
    )
    parser.add_argument(
        "--host",
        default=os.getenv("HOST", "127.0.0.1"),
        help="Host to bind in --http mode (default: 127.0.0.1; use 0.0.0.0 in cloud/Docker).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", "8000")),
        help="Port to bind in --http mode (default: 8000).",
    )
    args = parser.parse_args()

    if args.http:
        mcp.run(
            transport="streamable-http",
            host=args.host,
            port=args.port,
            streamable_http_path="/mcp",
        )
    else:
        mcp.run(transport="stdio")
