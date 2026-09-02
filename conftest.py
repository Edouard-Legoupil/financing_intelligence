"""Pytest configuration and fixtures.

Tests run against an isolated SQLite database and the `dev` authentication
mode, which is the only mode available without network access.
"""
from __future__ import annotations

import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["AUTH_MODE"] = "dev"
os.environ["AI_PROVIDER"] = "fake"

import pytest
from fastapi.testclient import TestClient

from financing_intelligence.api.app import app
from financing_intelligence.db.session import drop_db, init_db


@pytest.fixture()
def client() -> TestClient:
    drop_db()
    init_db()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def analyst_headers() -> dict[str, str]:
    return {"x-test-user": "analyst@example.com", "x-test-roles": "analyst"}


@pytest.fixture()
def viewer_headers() -> dict[str, str]:
    return {"x-test-user": "viewer@example.com", "x-test-roles": "viewer"}


@pytest.fixture()
def admin_headers() -> dict[str, str]:
    return {"x-test-user": "admin@example.com", "x-test-roles": "platform_admin"}
