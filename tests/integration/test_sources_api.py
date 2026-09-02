"""Integration tests for source management and RBAC."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _payload() -> dict:
    return {
        "name": "ReliefWeb",
        "baseUrl": "https://reliefweb.int/updates/rss.xml",
        "connectorType": "rss",
        "trustTier": "institutional_secondary",
    }


def test_viewer_cannot_create_source(client: TestClient, viewer_headers):
    resp = client.post("/api/v1/sources", json=_payload(), headers=viewer_headers)
    assert resp.status_code == 403


def test_admin_can_create_and_get_source(client: TestClient, admin_headers):
    resp = client.post("/api/v1/sources", json=_payload(), headers=admin_headers)
    assert resp.status_code == 201
    source_id = resp.json()["id"]

    resp = client.get(f"/api/v1/sources/{source_id}", headers=admin_headers)
    assert resp.status_code == 200
    assert resp.json()["connectorType"] == "rss"


def test_invalid_connector_type_rejected(client: TestClient, admin_headers):
    payload = _payload()
    payload["connectorType"] = "not_real"
    resp = client.post("/api/v1/sources", json=payload, headers=admin_headers)
    assert resp.status_code == 422


def test_update_source(client: TestClient, admin_headers):
    resp = client.post("/api/v1/sources", json=_payload(), headers=admin_headers)
    source_id = resp.json()["id"]
    resp = client.patch(
        f"/api/v1/sources/{source_id}", json={"active": False}, headers=admin_headers
    )
    assert resp.status_code == 200
    assert resp.json()["active"] is False
