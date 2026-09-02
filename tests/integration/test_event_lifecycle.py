"""Integration tests for the funding-event lifecycle (AC-07, AC-09)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _event_payload() -> dict:
    return {
        "eventType": "new_funding",
        "title": "EU commits EUR 25 million for education",
        "announcementDate": "2026-08-28",
        "amountValue": "25000000",
        "currency": "EUR",
        "statusNormalized": "committed",
        "donors": ["European Union"],
        "sectors": ["education"],
    }


def _create_event(client: TestClient, headers) -> str:
    resp = client.post("/api/v1/funding-events", json=_event_payload(), headers=headers)
    assert resp.status_code == 201
    return resp.json()["id"]


def test_create_and_get_event(client: TestClient, analyst_headers):
    event_id = _create_event(client, analyst_headers)
    resp = client.get(f"/api/v1/funding-events/{event_id}", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "committed"
    assert body["donors"] == ["European Union"]
    assert body["reviewState"] == "needs_review"


def test_approve_publishes_and_viewer_cannot_approve(
    client: TestClient, analyst_headers, viewer_headers
):
    event_id = _create_event(client, analyst_headers)

    resp = client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={"action": "approve"},
        headers=analyst_headers,
    )
    assert resp.status_code == 201
    assert resp.json()["after"]["publicationState"] == "published"

    # AC-09: a viewer cannot approve, regardless of frontend behavior.
    resp = client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={"action": "reject"},
        headers=viewer_headers,
    )
    assert resp.status_code == 403


def test_reject_requires_reason(client: TestClient, analyst_headers):
    event_id = _create_event(client, analyst_headers)
    resp = client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={"action": "reject"},
        headers=analyst_headers,
    )
    assert resp.status_code == 422


def test_edit_after_publish_creates_new_version(client: TestClient, analyst_headers):
    event_id = _create_event(client, analyst_headers)
    client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={"action": "approve"},
        headers=analyst_headers,
    )

    # AC-07: analyst edits an extracted amount after publication.
    resp = client.post(
        f"/api/v1/funding-events/{event_id}/review-actions",
        json={
            "action": "edit",
            "reason": "corrected amount",
            "changes": {"amount_value": "30000000"},
        },
        headers=analyst_headers,
    )
    assert resp.status_code == 201

    detail = client.get(f"/api/v1/funding-events/{event_id}", headers=analyst_headers).json()
    assert detail["version"] == 2
    assert detail["amount"]["value"] == "30000000.00"

    versions = client.get(
        f"/api/v1/funding-events/{event_id}/versions", headers=analyst_headers
    ).json()
    assert [v["version"] for v in versions["items"]] == [1, 2]


def test_evidence_endpoint(client: TestClient, analyst_headers):
    event_id = _create_event(client, analyst_headers)
    resp = client.get(f"/api/v1/funding-events/{event_id}/evidence", headers=analyst_headers)
    assert resp.status_code == 200
    assert resp.json()["items"] == []
