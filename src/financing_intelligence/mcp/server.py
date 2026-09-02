"""MCP adapter (spec 12).

The MCP server is an authenticated adapter over approved platform capabilities:
read tools return only records the caller is authorized to view, generation
tools require explicit scopes, and every call is audit-logged. It reuses the
API authorization dependencies rather than bypassing them.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from financing_intelligence.api.auth import CurrentUser
from financing_intelligence.api.deps import get_db, require_roles
from financing_intelligence.db.models import Donor, FundingEvent
from financing_intelligence.errors import AppError, NotFoundError, ValidationFailed
from financing_intelligence.services import digests as digest_service
from financing_intelligence.services.audit import record_audit
from financing_intelligence.services.serialization import event_detail, event_summary

mcp_router = APIRouter(tags=["mcp"])

READER = require_roles("viewer", "analyst", "source_admin", "platform_admin", "auditor")
ANALYST = require_roles("analyst", "platform_admin")

TOOLS: dict[str, dict[str, Any]] = {
    "search_funding_events": {
        "description": "Search published and proposed funding events with filters and citations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "donor": {"type": "string"},
                "status": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100},
            },
        },
        "scopes": ["viewer"],
    },
    "get_funding_event": {
        "description": "Return a single funding event with evidence spans.",
        "inputSchema": {
            "type": "object",
            "properties": {"event_id": {"type": "string"}},
            "required": ["event_id"],
        },
        "scopes": ["viewer"],
    },
    "search_donors": {
        "description": "Search controlled donor entities.",
        "inputSchema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
        },
        "scopes": ["viewer"],
    },
    "get_evidence": {
        "description": "Return evidence spans for a funding event.",
        "inputSchema": {
            "type": "object",
            "properties": {"event_id": {"type": "string"}},
            "required": ["event_id"],
        },
        "scopes": ["viewer"],
    },
    "generate_digest_draft": {
        "description": "Generate a draft intelligence digest from published events.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "dateFrom": {"type": "string", "format": "date"},
                "dateTo": {"type": "string", "format": "date"},
                "audience": {"type": "string"},
            },
            "required": ["title", "dateFrom", "dateTo"],
        },
        "scopes": ["analyst"],
    },
}


@mcp_router.post("/rpc")
def mcp_rpc(
    request: Request,
    payload: dict[str, Any],
    session: Session = Depends(get_db),
    user: CurrentUser = Depends(READER),
) -> dict[str, Any]:
    method = payload.get("method")
    params = payload.get("params") or {}
    rpc_id = payload.get("id")

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {"tools": _list_tools(user)}}
    if method == "tools/call":
        tool_name = params.get("name")
        if not isinstance(tool_name, str):
            return {
                "jsonrpc": "2.0",
                "id": rpc_id,
                "error": {"code": -32602, "message": "Missing tool name."},
            }
        try:
            result = _call_tool(session, user, tool_name, params.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": rpc_id, "result": result}
        except AppError as exc:
            return {
                "jsonrpc": "2.0",
                "id": rpc_id,
                "error": {"code": exc.status_code, "message": exc.detail},
            }
    return {
        "jsonrpc": "2.0",
        "id": rpc_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _list_tools(user: CurrentUser) -> list[dict[str, Any]]:
    tools = []
    for name, spec in TOOLS.items():
        if user.has_any_role(*spec["scopes"]):
            tools.append(
                {
                    "name": name,
                    "description": spec["description"],
                    "inputSchema": spec["inputSchema"],
                }
            )
    return tools


def _call_tool(
    session: Session, user: CurrentUser, name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    if name not in TOOLS:
        raise NotFoundError(f"Unknown tool: {name}")
    spec = TOOLS[name]
    if not user.has_any_role(*spec["scopes"]):
        from financing_intelligence.errors import AuthorizationError

        raise AuthorizationError(f"Tool '{name}' requires scopes: {', '.join(spec['scopes'])}.")

    result = _dispatch(session, user, name, arguments)
    record_audit(
        session,
        actor_id=user.id,
        action="update",
        resource_type="mcp_tool",
        resource_id=name,
        reason="mcp call",
    )
    return {"content": [{"type": "text", "text": _json(result)}], "citations": _citations(result)}


def _dispatch(
    session: Session, user: CurrentUser, name: str, args: dict[str, Any]
) -> dict[str, Any]:
    if name == "search_funding_events":
        stmt = (
            select(FundingEvent)
            .order_by(FundingEvent.created_at.desc())
            .limit(min(args.get("limit", 20), 100))
        )
        if args.get("query"):
            like = f"%{args['query']}%"
            stmt = stmt.where(FundingEvent.title.ilike(like))
        if args.get("status"):
            stmt = stmt.where(FundingEvent.status_normalized == args["status"])
        events = list(session.execute(stmt).scalars().all())
        if args.get("donor"):
            events = [
                e
                for e in events
                if any(
                    p.name.lower() == args["donor"].lower() for p in e.parties if p.role == "donor"
                )
            ]
        return {"items": [event_summary(e) for e in events]}

    if name == "get_funding_event":
        event = _event_or_404(session, args.get("event_id"))
        return event_detail(event)

    if name == "search_donors":
        donor_stmt = select(Donor).order_by(Donor.canonical_name)
        if args.get("query"):
            donor_stmt = donor_stmt.where(Donor.canonical_name.ilike(f"%{args['query']}%"))
        donors = session.execute(donor_stmt.limit(50)).scalars().all()
        return {"items": [{"id": d.id, "name": d.canonical_name} for d in donors]}

    if name == "get_evidence":
        event = _event_or_404(session, args.get("event_id"))
        return {
            "items": [
                {
                    "id": e.id,
                    "documentId": e.document_id,
                    "fieldName": e.field_name,
                    "quote": e.quote,
                }
                for e in event.evidence_spans
            ]
        }

    if name == "generate_digest_draft":
        from datetime import date

        digest = digest_service.generate_digest_draft(
            session,
            title=args["title"],
            date_from=date.fromisoformat(args["dateFrom"]),
            date_to=date.fromisoformat(args["dateTo"]),
            audience=args.get("audience"),
            actor_id=user.id,
        )
        version = digest.versions[0] if digest.versions else None
        return {
            "digestId": digest.id,
            "status": digest.status,
            "content": version.content if version else "",
        }

    raise ValidationFailed(f"Unhandled tool: {name}")


def _event_or_404(session: Session, event_id: str | None) -> FundingEvent:
    if not event_id:
        raise ValidationFailed("event_id is required.")
    event = session.get(FundingEvent, event_id)
    if event is None:
        raise NotFoundError("Funding event not found.")
    return event


def _json(value: Any) -> str:
    import json

    return json.dumps(value, default=str, ensure_ascii=False)


def _citations(result: dict[str, Any]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    items = result.get("items", [])
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and item.get("id"):
                citations.append(
                    {"eventId": item.get("id"), "evidenceCount": item.get("evidenceCount", 0)}
                )
    elif isinstance(result, dict) and result.get("id"):
        citations.append(
            {"eventId": result.get("id"), "evidenceCount": result.get("evidenceCount", 0)}
        )
    return citations
