"""Connector SDK: idempotent retrieval with retry, backoff, and jitter (FR-SRC-005)."""

from __future__ import annotations

import hashlib
import random
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx


@dataclass
class RetrievalResult:
    url: str
    canonical_url: str | None = None
    status_code: int | None = None
    content_type: str | None = None
    content: bytes | None = None
    text: str | None = None
    title: str | None = None
    published_at: str | None = None
    error: str | None = None
    headers: dict[str, Any] = field(default_factory=dict)

    @property
    def content_hash(self) -> str | None:
        if self.content is None:
            return None
        return hashlib.sha256(self.content).hexdigest()

    @property
    def ok(self) -> bool:
        return self.error is None and self.status_code is not None and 200 <= self.status_code < 300


class Connector(Protocol):
    """A source connector retrieves one or more artifacts from a source."""

    connector_type: str

    def retrieve(self, url: str, **kwargs: Any) -> RetrievalResult: ...


class BaseHttpConnector:
    connector_type = "http"
    timeout = 30.0
    max_retries = 3
    backoff_base = 2.0

    def __init__(self, timeout: float | None = None, user_agent: str | None = None) -> None:
        self.timeout = timeout or self.timeout
        self.user_agent = user_agent or "UNHCR-Financing-Intelligence/0.1 (+contact@example.org)"
        self._client: httpx.Client | None = None

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={"User-Agent": self.user_agent},
            )
        return self._client

    def get(self, url: str) -> RetrievalResult:
        last_error: str | None = None
        for attempt in range(self.max_retries):
            try:
                response = self._get_client().get(url)
                if 200 <= response.status_code < 300 or response.status_code in {
                    304,
                    403,
                    404,
                    410,
                    429,
                }:
                    return RetrievalResult(
                        url=str(response.url),
                        canonical_url=str(response.url),
                        status_code=response.status_code,
                        content_type=response.headers.get("content-type"),
                        content=response.content,
                        text=response.text,
                        headers=dict(response.headers),
                    )
                last_error = f"HTTP {response.status_code}"
            except httpx.HTTPError as exc:  # noqa: PERF203 - keep per-attempt
                last_error = str(exc)
            if attempt < self.max_retries - 1:
                time.sleep(self.backoff_base**attempt + random.uniform(0, 0.5))
        return RetrievalResult(url=url, status_code=None, error=last_error)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
