# Weather MCP Server

A minimal, reusable **Model Context Protocol (MCP)** server in Python (**MCP SDK v2**) that fetches live current conditions and daily weather forecasts using the free, keyless [Open-Meteo API](https://open-meteo.com/).

This repository is designed both as a **working Weather MCP server** and as a **clean starter template** to understand how MCP works from scratch through a real example.

---

## What Is MCP? (In 30 Seconds)

Large Language Models (Claude, ChatGPT, Gemini) are closed text engines — they cannot call live APIs, query databases, or read real-time data on their own.

**MCP (Model Context Protocol)** is an open standard (often compared to **USB-C for AI apps**) that lets any AI application (**Host**) connect to external capabilities (**MCP Servers**) over **JSON-RPC 2.0**:

- **Host:** The AI app you chat with (Claude Desktop, Cursor, Antigravity, or your own agent).
- **Client:** Lives inside the Host and manages the connection to an MCP Server.
- **Server (`server.py` in this repo):** A lightweight local or remote program exposing up to 3 primitives:
  - **Tools (`@mcp.tool()`):** Executable functions the AI can call (e.g., `get_daily_weather`).
  - **Resources (`@mcp.resource()`):** Read-only data addressable by URI (e.g., `weather://api-info`).
  - **Prompts (`@mcp.prompt()`):** Reusable workflow templates for the AI.

---

## How This MCP Works — Step-by-Step Example

Suppose you connect this server to Claude Desktop or Cursor and ask:
> *"What is the 2-day weather forecast for Istanbul?"*

```mermaid
sequenceDiagram
    actor User as User
    participant Host as AI Host (Claude / Cursor / Agent)
    participant Server as weather-mcp (server.py)
    participant API as Open-Meteo API (Free, No Key)

    Note over Host,Server: Step 1 — Tool Discovery (tools/list)
    Host->>Server: What tools do you offer?
    Server-->>Host: JSON Schema for get_current_weather & get_daily_weather

    Note over User,API: Step 2 — Live Request & Tool Call
    User->>Host: "What is the 2-day weather forecast for Istanbul?"
    Host->>Server: JSON-RPC (stdio): get_daily_weather(city="Istanbul", days=2)
    Server->>Server: Validate inputs (non-empty city, 1 <= days <= 7)
    Server->>API: 1) Geocoding API: resolve "Istanbul" -> lat/lon
    API-->>Server: lat=41.01, lon=28.95
    Server->>API: 2) Forecast API: fetch 2-day daily forecast
    API-->>Server: weather_code=61, min=5.1C, max=10.1C
    Server->>Server: Map WMO code (61 -> "Slight rain") & return clean JSON
    Server-->>Host: Structured JSON response
    Host-->>User: "Today in Istanbul: slight rain, 5.1°C to 10.1°C..."
```

### Step 1: Discovery — What the AI Actually Sees (`tools/list`)

Because `get_daily_weather` has Python type hints (`city: str, days: int = 3`) and a docstring, `MCPServer` automatically generates a **JSON Schema** and sends it to the AI when the connection starts:

```json
{
  "name": "get_daily_weather",
  "description": "Get the daily weather forecast for a city (1 to 7 days) using Open-Meteo.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "city": { "type": "string" },
      "days": { "type": "integer", "default": 3 }
    },
    "required": ["city"]
  }
}
```

That schema is how the AI knows **when** to call the tool and **exactly what JSON arguments** to send.

### Step 2: Tool Call — What the AI Sends

```json
{
  "tool": "get_daily_weather",
  "arguments": {
    "city": "Istanbul",
    "days": 2
  }
}
```

### Step 3: Execution & Structured Response — What `server.py` Returns

`server.py` validates the arguments, resolves `"Istanbul"` to coordinates via Open-Meteo Geocoding, fetches the forecast, converts raw WMO weather codes (`61 -> "Slight rain"`), and returns structured JSON:

```json
{
  "city": "Istanbul",
  "country": "Republic of Türkiye",
  "timezone": "Europe/Istanbul",
  "days_requested": 2,
  "daily_forecast": [
    {
      "date": "2026-12-29",
      "condition": "Slight rain",
      "temp_min_c": 5.1,
      "temp_max_c": 10.1,
      "precipitation_probability_percent": 100
    },
    {
      "date": "2026-12-30",
      "condition": "Partly cloudy",
      "temp_min_c": 6.0,
      "temp_max_c": 10.6,
      "precipitation_probability_percent": 0
    }
  ]
}
```

### Step 4: Grounded Answer

The AI reads that structured JSON and writes a natural, grounded answer for the user — without hallucinating live weather data.

---

## Exposed Tools & Resources

| Primitive | Name | Purpose |
| :--- | :--- | :--- |
| **Tool** | `get_current_weather(city)` | Current temperature, feels-like, humidity, wind speed, and condition. |
| **Tool** | `get_daily_weather(city, days=3)` | Daily min/max temperature, condition, and precipitation probability (`1–7` days). |
| **Resource** | `weather://api-info` | Read-only metadata describing the upstream Open-Meteo API. |

### Example Prompts Once Connected
- *"What's the current weather in Istanbul?"*
- *"Give me a 5-day forecast for Ankara and tell me if I need an umbrella."*
- *"Compare today's weather in Izmir and London."*

---

## Repository Structure

```text
weather-mcp/
├── server.py              # MCPServer definition, Open-Meteo client, tools & resource
├── tests/
│   └── test_server.py     # Offline pytest unit tests (mocked HTTP)
├── requirements.txt       # mcp[cli]>=2.0.0, httpx, pytest
└── README.md
```

## Testing Strategy (`pytest`)

`tests/test_server.py` uses `monkeypatch` to mock HTTP calls so tests run offline in ~2 seconds and verify three key behaviors:
1. **Happy path (`test_get_daily_weather_success`):** Verifies geocoding + forecast parsing and WMO weather-code mapping (`61 -> "Slight rain"`).
2. **Input validation (`test_get_daily_weather_invalid_days`):** Ensures out-of-range `days` values return a structured `{"error": ...}` message instead of crashing.
3. **Not-found handling (`test_get_daily_weather_city_not_found`):** Ensures unknown city names return a clear, LLM-recoverable error.

---

## Quickstart & Setup (Two Ways to Connect)

An MCP server is just a small program (`server.py`) that must be running somewhere to answer the AI's requests. Depending on where your AI client lives, you can run and connect this server in **two standard ways**:

| Mode | Transport | When to Use | How You Connect |
| :--- | :--- | :--- | :--- |
| **Option 1: Local** | `stdio` | Claude Desktop, Cursor, Claude Code on your own machine | No URL — the AI app launches `python server.py` automatically in the background |
| **Option 2: Custom MCP URL** | `streamable-http` | ChatGPT Web, Claude Web, Cursor Remote, n8n, or sharing with a team | Start `python server.py --http` (locally or in the cloud) and paste the `/mcp` URL |

### 1. Install Dependencies & Verify Tests

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
pytest -v
```

### 2A. Option 1 — Local Mode (`stdio`, No URL Needed)

Add this entry to `claude_desktop_config.json` or `.cursor/mcp.json`. When you open the app, it starts `server.py` for you automatically:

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

### 2B. Option 2 — Custom MCP URL Mode (`Streamable HTTP`)

When an AI app asks you for a **Custom MCP URL** (just like Notion or GitHub MCP), there must be a running server behind that URL:

1. **Run locally to test:**
   ```bash
   python server.py --http
   ```
   Your local Custom MCP URL is now live at:
   ```text
   http://127.0.0.1:8000/mcp
   ```
   *(Keep the terminal open while testing — stopping the process stops the URL.)*

2. **Deploy 24/7 for a public `https://.../mcp` URL:**
   Host this repo on Render, Railway, or Fly.io with the start command:
   ```bash
   python server.py --http --host 0.0.0.0 --port $PORT
   ```
   Then paste `https://your-app-domain/mcp` into any **Add Custom MCP URL** screen.

### 3. Inspect Interactively with MCP Inspector

```bash
mcp dev server.py
```
