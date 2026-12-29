# Weather MCP Server

A minimal, reusable **Model Context Protocol (MCP)** server in Python (**MCP SDK v2**) that fetches live current conditions and daily weather forecasts using the free, keyless [Open-Meteo API](https://open-meteo.com/).

Designed both as a **working Weather MCP server** and as a **clean starter template** to learn how MCP works end to end through a real example.

---

## 1. What Is MCP? (In 30 Seconds)

Large Language Models (Claude, ChatGPT, Gemini) cannot call live APIs or look up real-time weather on their own. **MCP (Model Context Protocol)** is an open standard (*USB-C for AI apps*) that lets any AI application (**Host**) talk to external capabilities (**MCP Servers**) over **JSON-RPC 2.0**:

- **Host:** The AI app you chat with (Antigravity, Claude, Cursor, Codex, ChatGPT).
- **Server (`server.py`):** A small program exposing **Tools** (`@mcp.tool()`), **Resources** (`@mcp.resource()`), and **Prompts** (`@mcp.prompt()`).

An MCP server can run in **two transport modes** (this repo supports both):

| Mode | Entrypoint | Transport | Best For | How It Runs |
| :--- | :--- | :--- | :--- | :--- |
| **Local** | `run_stdio.py` | `stdio` | Desktop/CLI tools (Antigravity, Claude Desktop, Codex, Cursor) | No URL — the AI app launches `python run_stdio.py` automatically |
| **Remote / URL** | `run_http.py` | `streamable-http` | Web apps (Claude Web, ChatGPT Web), n8n, or team servers | Run `python run_http.py` (locally or in cloud) and connect via `/mcp` URL |

---

## 2. How This MCP Works (Step-by-Step Example)

### Exposed Capabilities

| Primitive | Name | Purpose |
| :--- | :--- | :--- |
| **Tool** | `get_current_weather(city)` | Current temperature, feels-like, humidity, wind speed, and condition. |
| **Tool** | `get_daily_weather(city, days=3)` | Daily min/max temperature, condition, and precipitation probability (`1–7` days). |
| **Resource** | `weather://api-info` | Read-only metadata describing the upstream Open-Meteo API. |

### Request Lifecycle

Suppose you ask your AI client: *"What is the 2-day weather forecast for Istanbul?"*

```mermaid
sequenceDiagram
    actor User as User
    participant Host as AI Host (Antigravity / Claude / Codex)
    participant Server as weather-mcp (server.py)
    participant API as Open-Meteo API (Free, No Key)

    Note over Host,Server: Step 1 — Discovery (tools/list)
    Host->>Server: What tools do you offer?
    Server-->>Host: JSON Schema generated from @mcp.tool() type hints & docstrings

    Note over User,API: Step 2 — Live Request & Tool Call
    User->>Host: "What is the 2-day weather forecast for Istanbul?"
    Host->>Server: Call get_daily_weather(city="Istanbul", days=2)
    Server->>Server: Validate inputs (non-empty city, 1 <= days <= 7)
    Server->>API: 1) Geocoding API: "Istanbul" -> lat/lon
    API-->>Server: lat=41.01, lon=28.95
    Server->>API: 2) Forecast API: 2-day daily forecast
    API-->>Server: weather_code=61, min=5.1C, max=10.1C
    Server->>Server: Map WMO code (61 -> "Slight rain") & return clean JSON
    Server-->>Host: Structured JSON response
    Host-->>User: "Today in Istanbul: slight rain, 5.1°C to 10.1°C..."
```

1. **Discovery (`tools/list`):** Because `get_daily_weather` has Python type hints (`city: str, days: int = 3`) and a docstring, `MCPServer` automatically sends this JSON Schema to the AI on startup:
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
2. **Tool Call (AI → Server):** The AI chooses `get_daily_weather` from that menu and sends:
   ```json
   { "tool": "get_daily_weather", "arguments": { "city": "Istanbul", "days": 2 } }
   ```
3. **Structured Response (Server → AI):** `server.py` validates inputs, queries Open-Meteo, maps WMO weather codes, and returns clean JSON:
   ```json
   {
     "city": "Istanbul",
     "country": "Republic of Türkiye",
     "timezone": "Europe/Istanbul",
     "days_requested": 2,
     "daily_forecast": [
       { "date": "2026-12-29", "condition": "Slight rain", "temp_min_c": 5.1, "temp_max_c": 10.1, "precipitation_probability_percent": 100 },
       { "date": "2026-12-30", "condition": "Partly cloudy", "temp_min_c": 6.0, "temp_max_c": 10.6, "precipitation_probability_percent": 0 }
     ]
   }
   ```
4. **Grounded Answer:** The AI reads the JSON and writes a natural, factual answer.

---

## 3. Quickstart: Install & Run

```bash
git clone https://github.com/mehmetemresever/weather-mcp.git
cd weather-mcp

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
pytest -v
```

### Optional: Test Interactively or Start HTTP Mode

- **Interactive MCP Inspector (Browser UI):**
  ```bash
  mcp dev server.py
  ```
- **Start local Custom MCP URL (`Streamable HTTP`):**
  ```bash
  python run_http.py
  # Live at: http://127.0.0.1:8000/mcp
  ```
- **Cloud Deploy Command (Render / Railway / Fly.io for 24/7 `https://.../mcp`):**
  ```bash
  python run_http.py --host 0.0.0.0 --port $PORT
  ```

---

## 4. Connect to Your AI Client

You only need **one** method per client (they all configure the same connection):
- **App UI (`+ Custom` / Connectors):** For **URL-based (`Streamable HTTP`)** servers. Local `stdio` scripts are **not** added via UI URL boxes.
- **CLI (`agy mcp add`, `claude mcp add`, `codex mcp add`):** Easiest way to register either `stdio` or `Streamable HTTP` without manually editing files.
- **Config File (`JSON` / `TOML`):** Universal way to register local `stdio` scripts (and remote URLs) in desktop apps.

### Config File Locations

| Client | Windows Path | macOS / Linux Path | UI Custom URL? |
| :--- | :--- | :--- | :---: |
| **Antigravity** | `%USERPROFILE%\.gemini\config\mcp_config.json` | `~/.gemini/config/mcp_config.json` | Yes (`Customizations → Installed → MCP Servers → + Custom`) |
| **Claude Desktop** | `%APPDATA%\Claude\claude_desktop_config.json` | `~/Library/Application Support/Claude/claude_desktop_config.json` | No (`stdio` via JSON) |
| **Claude Code** | `%USERPROFILE%\.claude.json` (or `<project>\.mcp.json`) | `~/.claude.json` | CLI (`claude mcp add`) |
| **Claude Web / ChatGPT Web** | None (cloud only) | None (cloud only) | Yes (`Settings → Connectors → Add Custom MCP`) |
| **OpenAI Codex** | `%USERPROFILE%\.codex\config.toml` | `~/.codex/config.toml` | CLI (`codex mcp add`) |
| **Cursor** | `%USERPROFILE%\.cursor\mcp.json` | `~/.cursor/mcp.json` | Yes (`Settings → Tools & MCP`) |

### A) Antigravity

- **Local (`stdio`) — CLI or `mcp_config.json`:**
  ```bash
  agy mcp add weather-mcp -- /ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe /ABSOLUTE/PATH/TO/weather-mcp/run_stdio.py
  ```
  ```json
  {
    "mcpServers": {
      "weather-mcp": {
        "command": "/ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe",
        "args": ["/ABSOLUTE/PATH/TO/weather-mcp/run_stdio.py"]
      }
    }
  }
  ```
- **URL (`Streamable HTTP`) — App UI, CLI, or `mcp_config.json`:**
  - **App UI:** Left sidebar → **Customizations** → **Installed** → **MCP Servers** → **`+ Custom`** → paste `http://127.0.0.1:8000/mcp` (or deployed `https://.../mcp`).
  - **CLI:** `agy mcp add weather-mcp http://127.0.0.1:8000/mcp`
  - **JSON:** `{"mcpServers": {"weather-mcp": {"url": "http://127.0.0.1:8000/mcp"}}}`

### B) Claude (Desktop, Claude Code & Claude Web)

- **Local (`stdio`) — Claude Desktop JSON or Claude Code CLI:**
  ```bash
  claude mcp add weather-mcp -- /ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe /ABSOLUTE/PATH/TO/weather-mcp/run_stdio.py
  ```
  ```json
  {
    "mcpServers": {
      "weather-mcp": {
        "command": "/ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe",
        "args": ["/ABSOLUTE/PATH/TO/weather-mcp/run_stdio.py"]
      }
    }
  }
  ```
- **URL (`Streamable HTTP`):**
  - **Claude Code CLI:** `claude mcp add --transport http weather-mcp http://127.0.0.1:8000/mcp`
  - **Claude Web UI:** **Settings → Connectors → Add custom connector** → paste `https://your-domain/mcp`.

### C) OpenAI Codex

- **Local (`stdio`) — CLI or `~/.codex/config.toml`:**
  ```bash
  codex mcp add weather-mcp -- /ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe /ABSOLUTE/PATH/TO/weather-mcp/run_stdio.py
  ```
  ```toml
  [mcp_servers.weather-mcp]
  command = "/ABSOLUTE/PATH/TO/weather-mcp/.venv/Scripts/python.exe"
  args = ["/ABSOLUTE/PATH/TO/weather-mcp/run_stdio.py"]
  ```
- **URL (`Streamable HTTP`) — CLI or `~/.codex/config.toml`:**
  ```bash
  codex mcp add weather-mcp --url http://127.0.0.1:8000/mcp
  ```
  ```toml
  [mcp_servers.weather-mcp]
  url = "http://127.0.0.1:8000/mcp"
  ```

### D) ChatGPT Web

Deploy the server with `python run_http.py --host 0.0.0.0 --port $PORT`, then go to **Settings → Connectors → Add Custom MCP** and paste your `https://your-domain/mcp` URL.

### Try These Prompts Once Connected
- *"What's the current weather in Istanbul?"*
- *"Give me a 5-day forecast for Ankara and tell me if I need an umbrella."*
- *"Compare today's weather in Izmir and London."*

---

## 5. Project Structure & Testing

```text
weather-mcp/
├── run_stdio.py           # Entrypoint for local stdio transport
├── run_http.py            # Entrypoint for Streamable HTTP (/mcp URL) transport
├── server.py              # Shared MCPServer (v2) tools, resource & Open-Meteo client
├── tests/
│   └── test_server.py     # Offline pytest unit tests (mocked HTTP)
├── requirements.txt       # mcp[cli]>=2.0.0, httpx, pytest
└── README.md
```

`tests/test_server.py` mocks `httpx.AsyncClient` with `monkeypatch` so tests run offline in ~2 seconds and verify:
1. **Happy path (`test_get_daily_weather_success`):** Geocoding + forecast parsing and WMO weather-code mapping (`61 -> "Slight rain"`).
2. **Input validation (`test_get_daily_weather_invalid_days`):** Out-of-range `days` returns a structured `{"error": ...}` instead of crashing.
3. **Not-found handling (`test_get_daily_weather_city_not_found`):** Unknown city names return a clear, LLM-recoverable error.
