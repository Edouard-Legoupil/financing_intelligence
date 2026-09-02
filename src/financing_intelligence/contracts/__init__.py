"""Versioned data contracts (JSON schemas, shared types).

These Pydantic models are the canonical shapes exchanged with the REST API,
MCP tools, workers, and (for extraction) the model boundary. Every contract
change must bump a schema version and regenerate OpenAPI (spec 19.13).
"""
