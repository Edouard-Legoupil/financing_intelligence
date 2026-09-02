"""Integration tests for digest drafting and publication (FR-DIG-*)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _publish_event(client: TestClient, analyst_headers, title: str, date: str) -> str:
    resp = client.post(
        "/api/v1/funding-events",
        json={
            "eventType": "new_funding",
            "title": title,
            "announcementDate": date,
            "amountValue": "5000000",
            "currency": "USD",
            "statusNormalized": "committed",
            "donors": ["United States"],
        },
        headers=analyst_headers,
    )
    event_id = resp.json()["id"]
    client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={"action": "approve"},
        headers=analyst_headers,
    )
    return event_id


def test_digest_lifecycle(client: TestClient, analyst_headers, viewer_headers):
    _publish_event(client, analyst_headers, "US funding for shelter", "2026-08-20")

    resp = client.post(
        "/api/v1/digests",
        json={
            "title": "Weekly Donor Brief",
            "dateFrom": "2026-08-01",
            "dateTo": "2026-08-31",
            "audience": "DER",
        },
        headers=analyst_headers,
    )
    assert resp.status_code == 201
    digest_id = resp.json()["id"]
    assert resp.json()["status"] == "draft"
    assert "US funding for shelter" in resp.json()["versions"][0]["content"]

    # Viewer cannot create a digest.
    resp = client.post(
        "/api/v1/digests",
        json={"title": "x", "dateFrom": "2026-08-01", "dateTo": "2026-08-31"},
        headers=viewer_headers,
    )
    assert resp.status_code == 403

    resp = client.post(f"/api/v1/digests/{digest_id}/approve", headers=analyst_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"

    resp = client.post(f"/api/v1/digests/{digest_id}/publish", headers=analyst_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "published"


def test_digest_requires_approval_before_publish(client: TestClient, analyst_headers):
    resp = client.post(
        "/api/v1/digests",
        json={"title": "Draft", "dateFrom": "2026-08-01", "dateTo": "2026-08-31"},
        headers=analyst_headers,
    )
    digest_id = resp.json()["id"]
    resp = client.post(f"/api/v1/digests/{digest_id}/publish", headers=analyst_headers)
    assert resp.status_code == 422
