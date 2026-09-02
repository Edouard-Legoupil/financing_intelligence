"""FastAPI application entrypoint.

Run with:
    PYTHONPATH=src uvicorn financing_intelligence.api.app:app --reload
or:
    python apps/api/main.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly from the repository root without an editable install.
_SRC = Path(__file__).resolve().parents[2] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import uvicorn  # noqa: E402

from financing_intelligence.api.app import app  # noqa: E402
from financing_intelligence.observability import configure_logging  # noqa: E402


def main() -> None:
    configure_logging()
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
