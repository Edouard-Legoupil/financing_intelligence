"""Connector registry mapping configured connector types to implementations."""

from __future__ import annotations

from financing_intelligence.connectors.base import Connector
from financing_intelligence.connectors.html import HtmlConnector, PdfConnector
from financing_intelligence.connectors.rss import AtomConnector, RssConnector

_REGISTRY: dict[str, type[Connector]] = {
    "html": HtmlConnector,
    "rss": RssConnector,
    "atom": AtomConnector,
    "pdf": PdfConnector,
    "press_release": HtmlConnector,
}


def get_connector(connector_type: str) -> Connector:
    cls = _REGISTRY.get(connector_type)
    if cls is None:
        raise ValueError(f"Unsupported connector type: {connector_type}")
    return cls()


def supported_connector_types() -> list[str]:
    return sorted(_REGISTRY.keys())
