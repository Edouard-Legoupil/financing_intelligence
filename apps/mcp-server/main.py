"""MCP server entrypoint.

The MCP adapter is also mounted under `/mcp` inside the FastAPI app. This
standalone entrypoint exposes the same JSON-RPC surface for deployments that
prefer to run the adapter as a separate process (spec 18).
"""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[2] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import uvicorn  # noqa: E402

from financing_intelligence.api.app import create_app  # noqa: E402


def main() -> None:
    uvicorn.run(create_app(), host="0.0.0.0", port=8001)


if __name__ == "__main__":
    main()
