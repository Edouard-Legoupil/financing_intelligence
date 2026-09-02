"""Integration tests for entity endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_donor_crud(client: TestClient, analyst_headers):
    resp = client.post(
        "/api/v1/donors",
        json={"name": "European Union", "aliases": ["EU"]},
        headers=analyst_headers,
    )
    assert resp.status_code == 201
    donor_id = resp.json()["id"]
    assert resp.json()["aliases"] == ["EU"]

    resp = client.get("/api/v1/donors", headers=analyst_headers)
    assert resp.status_code == 200
    assert any(d["id"] == donor_id for d in resp.json())


def test_geography_crud(client: TestClient, analyst_headers):
    resp = client.post(
        "/api/v1/geographies",
        json={"code": "MLI", "codeSystem": "ISO3166-1", "name": "Mali"},
        headers=analyst_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["code"] == "MLI"

    resp = client.get("/api/v1/geographies", headers=analyst_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_crisis_and_sectors(client: TestClient, analyst_headers):
    resp = client.post("/api/v1/crises", json={"name": "Sahel crisis"}, headers=analyst_headers)
    assert resp.status_code == 201

    resp = client.get("/api/v1/sectors", headers=analyst_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
