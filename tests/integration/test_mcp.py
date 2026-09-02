"""Integration tests for the MCP adapter (spec 12)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_tools_list(client: TestClient, viewer_headers):
    resp = client.post(
        "/mcp/rpc",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
        headers=viewer_headers,
    )
    body = resp.json()
    names = {t["name"] for t in body["result"]["tools"]}
    assert "search_funding_events" in names
    assert "generate_digest_draft" not in names  # analyst-only tool hidden


def test_search_funding_events_tool(client: TestClient, analyst_headers):
    client.post(
        "/api/v1/funding-events",
        json={
            "eventType": "new_funding",
            "title": "EU funding",
            "amountValue": "1000000",
            "currency": "EUR",
            "donors": ["European Union"],
        },
        headers=analyst_headers,
    )
    resp = client.post(
        "/mcp/rpc",
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "search_funding_events", "arguments": {"query": "EU"}},
        },
        headers=analyst_headers,
    )
    body = resp.json()
    assert body["result"]["content"][0]["type"] == "text"
    assert "EU funding" in body["result"]["content"][0]["text"]


def test_generate_digest_draft_tool_requires_scope(client: TestClient, viewer_headers):
    resp = client.post(
        "/mcp/rpc",
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "generate_digest_draft",
                "arguments": {"title": "x", "dateFrom": "2026-08-01", "dateTo": "2026-08-31"},
            },
        },
        headers=viewer_headers,
    )
    body = resp.json()
    assert body["error"]["code"] == 403
