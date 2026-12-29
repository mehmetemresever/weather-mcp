"""Entrypoint for running weather-mcp over Streamable HTTP (Custom MCP URL mode).

Exposes the MCP endpoint at http://<host>:<port>/mcp (default: http://127.0.0.1:8000/mcp).
Use --host 0.0.0.0 --port $PORT when deploying to a cloud provider.
"""

import argparse
import os

from server import mcp


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run weather-mcp as a Streamable HTTP server (/mcp)."
    )
    parser.add_argument(
        "--host",
        default=os.getenv("HOST", "127.0.0.1"),
        help="Host to bind (default: 127.0.0.1; use 0.0.0.0 in cloud/Docker).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", "8000")),
        help="Port to bind (default: 8000).",
    )
    args = parser.parse_args()

    mcp.run(
        transport="streamable-http",
        host=args.host,
        port=args.port,
        streamable_http_path="/mcp",
    )
