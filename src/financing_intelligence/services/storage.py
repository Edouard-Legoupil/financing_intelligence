"""Local artifact storage abstraction.

In production, original bytes and extracted-text artifacts live in Azure Blob
Storage (spec 9.1). For local development and offline tests, this module stores
extracted text under `data/artifacts/` keyed by document id. The interface is
the seam where a Blob-backed implementation plugs in.
"""

from __future__ import annotations

import os
from pathlib import Path

from financing_intelligence.config import get_settings


def _artifacts_root() -> Path:
    # Derive a local artifacts directory from the SQLite location for cohesion,
    # falling back to ./data/artifacts.
    url = get_settings().database_url
    if url.startswith("sqlite:///"):
        base = Path(url[len("sqlite:///") :]).parent
        return base / "artifacts"
    return Path("data/artifacts")


def save_document_text(document_id: str, text: str) -> str:
    root = _artifacts_root()
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{document_id}.txt"
    path.write_text(text, encoding="utf-8")
    return str(path)


def load_document_text(document_id: str) -> str | None:
    path = _artifacts_root() / f"{document_id}.txt"
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def delete_document_text(document_id: str) -> None:
    path = _artifacts_root() / f"{document_id}.txt"
    if path.exists():
        os.remove(path)
