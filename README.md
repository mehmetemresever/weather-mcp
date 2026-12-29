# Weather MCP Server

A minimal, reusable **Model Context Protocol (MCP)** server template in Python that fetches live current conditions and daily weather forecasts using the free, keyless [Open-Meteo API](https://open-meteo.com/).

## Tools & Resources

- `get_current_weather(city)` — Current temperature, feels-like, humidity, wind speed, and condition.
- `get_daily_weather(city, days=3)` — Daily min/max temperature, condition, and precipitation probability (1–7 days).
- `weather://api-info` — Static MCP resource describing the data source.

## Quickstart

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
pytest
```

### Test with MCP Inspector

```bash
mcp dev server.py
```

### Connect to Claude Desktop / Cursor

```json
{
  "mcpServers": {
    "weather-mcp": {
      "command": "/ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe",
      "args": ["/ABSOLUTE/PATH/TO/weather-mcp/server.py"]
    }
  }
}
```
