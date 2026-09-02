"""HTML connector with a conservative, dependency-free text extractor."""

from __future__ import annotations

import re
from html.parser import HTMLParser

from financing_intelligence.connectors.base import BaseHttpConnector, RetrievalResult

_WS = re.compile(r"\s+")


class _TextExtractor(HTMLParser):
    """Extract title and readable text, dropping script/style/template content.

    Retrieved HTML is untrusted; the extracted text is used only as a
    processing representation and is re-sanitized before analyst display.
    """

    SKIP_TAGS = {"script", "style", "template", "noscript", "svg", "iframe"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._in_title = False
        self.title_parts: list[str] = []
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:  # type: ignore[override]
        tag = tag.lower()
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:  # type: ignore[override]
        tag = tag.lower()
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:  # type: ignore[override]
        if self._skip_depth > 0:
            return
        text = _WS.sub(" ", data).strip()
        if not text:
            return
        if self._in_title:
            self.title_parts.append(text)
        else:
            self.chunks.append(text)


def extract_html_text(html: str) -> tuple[str, str | None]:
    parser = _TextExtractor()
    parser.feed(html)
    title = " ".join(parser.title_parts).strip() or None
    return "\n".join(parser.chunks), title


class HtmlConnector(BaseHttpConnector):
    connector_type = "html"

    def retrieve(self, url: str, **kwargs: object) -> RetrievalResult:  # type: ignore[override]
        result = self.get(url)
        if not result.ok or result.text is None:
            return result
        text, title = extract_html_text(result.text)
        result.text = text
        result.title = title
        return result


class PdfConnector(BaseHttpConnector):
    """PDF retrieval.

    Text-based PDF extraction is performed in the document-processing pipeline.
    This connector only retrieves and fingerprints the artifact; image-only or
    encrypted PDFs are routed to a defined failure state by the pipeline.
    """

    connector_type = "pdf"

    def retrieve(self, url: str, **kwargs: object) -> RetrievalResult:  # type: ignore[override]
        return self.get(url)
