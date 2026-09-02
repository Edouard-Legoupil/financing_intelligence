"""RSS and Atom feed connectors (stdlib XML parsing)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass

from financing_intelligence.connectors.base import BaseHttpConnector, RetrievalResult


@dataclass
class FeedEntry:
    url: str
    title: str | None = None
    published_at: str | None = None


def _text(element: ET.Element | None) -> str | None:
    if element is None or element.text is None:
        return None
    return element.text.strip() or None


def parse_feed(xml_text: str) -> list[FeedEntry]:
    """Parse RSS 2.0 or Atom 1.0 into normalized feed entries."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    entries: list[FeedEntry] = []
    if root.tag.lower() == "feed":
        # Atom
        for entry in root.findall("{http://www.w3.org/2005/Atom}entry"):
            link = entry.find("{http://www.w3.org/2005/Atom}link")
            url = link.get("href") if link is not None else None
            title = _text(entry.find("{http://www.w3.org/2005/Atom}title"))
            published = _text(entry.find("{http://www.w3.org/2005/Atom}published")) or _text(
                entry.find("{http://www.w3.org/2005/Atom}updated")
            )
            if url:
                entries.append(FeedEntry(url=url, title=title, published_at=published))
        return entries

    for item in root.findall(".//item"):
        url = _text(item.find("link")) or _text(item.find("guid"))
        title = _text(item.find("title"))
        published = _text(item.find("pubDate"))
        if url:
            entries.append(FeedEntry(url=url, title=title, published_at=published))
    return entries


class RssConnector(BaseHttpConnector):
    connector_type = "rss"

    def retrieve(self, url: str, **kwargs: object) -> RetrievalResult:  # type: ignore[override]
        result = self.get(url)
        if not result.ok or result.text is None:
            return result
        result.text = None  # the feed itself is a listing, not a document
        return result


class AtomConnector(RssConnector):
    connector_type = "atom"
