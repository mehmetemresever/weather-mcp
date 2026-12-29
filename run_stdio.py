"""Entrypoint for running weather-mcp over local stdio transport.

Used by desktop and CLI AI clients (Antigravity, Claude Desktop, Claude Code, Codex, Cursor).
Note: Never write debug output to stdout in stdio mode — stdout carries JSON-RPC frames.
"""

from server import mcp


if __name__ == "__main__":
    mcp.run(transport="stdio")
