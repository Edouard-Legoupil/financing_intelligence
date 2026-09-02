"""Unit tests for the deterministic offline AI provider."""

from __future__ import annotations

from financing_intelligence.ai.providers import FakeProvider


def test_classify_relevant():
    result = FakeProvider().classify("The donor announced EUR 25 million in new funding.")
    assert result.relevance == "relevant"


def test_classify_not_relevant():
    result = FakeProvider().classify("A general update about staff appointments.")
    assert result.relevance == "not_relevant"


def test_extract_amount_and_donor():
    events = FakeProvider().extract(
        "The European Union committed EUR 25 million for education on 2026-08-28.",
        document_id="doc-1",
        source_url="https://example.org/a",
        language="en",
    )
    assert len(events) == 1
    assert events[0].amount_value == 25_000_000
    assert events[0].currency == "EUR"
    assert "European Union" in [p.name for p in events[0].parties]
    assert events[0].announcement_date == "2026-08-28"


def test_extract_returns_nothing_without_signal():
    events = FakeProvider().extract(
        "Nothing to see here.", document_id="d", source_url=None, language="en"
    )
    assert events == []
