"""Offline unit tests for HTML parsing and WebInfoExtractor."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
import requests

from web_info_extractor import (
    PageInfo,
    WebFetchError,
    WebInfoExtractor,
    parse_html,
)


@dataclass
class StubResponse:
    """Minimal fake HTTP response object for offline testing."""

    text: str
    url: str = ""
    status_error: requests.HTTPError | None = None

    def raise_for_status(self) -> None:
        if self.status_error is not None:
            raise self.status_error


class StubSession:
    """Minimal fake requests.Session recording calls without network I/O."""

    def __init__(
        self,
        response: StubResponse | None = None,
        error: requests.RequestException | None = None,
    ) -> None:
        self._response = response
        self._error = error
        self.calls: list[tuple[str, float]] = []

    def get(self, url: str, timeout: float) -> StubResponse:
        self.calls.append((url, timeout))
        if self._error is not None:
            raise self._error
        assert self._response is not None
        return self._response


def test_parse_html_extracts_title_and_deduplicates_links_in_order() -> None:
    html = """
    <html>
      <head><title>  Example Page  </title></head>
      <body>
        <a href="/docs">Documentation</a>
        <a href="https://example.com/about">About</a>
        <a href="/docs">Duplicate Doc</a>
        <a href="/docs#install">Doc Section</a>
        <a href="http://other.org/path#top">Other</a>
      </body>
    </html>
    """
    info = parse_html(html, base_url="https://example.com/")

    assert info == PageInfo(
        title="Example Page",
        links=[
            "https://example.com/docs",
            "https://example.com/about",
            "http://other.org/path",
        ],
    )
    assert info.link_count == 3
    assert info.format_text() == (
        "Title: Example Page\n"
        "Links: 3\n"
        "- https://example.com/docs\n"
        "- https://example.com/about\n"
        "- http://other.org/path"
    )


def test_parse_html_handles_missing_and_blank_title() -> None:
    missing = parse_html(
        "<html><body><a href='/a'>A</a></body></html>", "https://a.test"
    )
    blank = parse_html("<html><head><title>   </title></head></html>", "https://a.test")

    assert missing.title == ""
    assert missing.links == ["https://a.test/a"]
    assert blank.title == ""
    assert blank.links == []


def test_parse_html_handles_page_with_no_valid_links() -> None:
    html = """
    <html>
      <head><title>No Valid Links</title></head>
      <body>
        <a>No href</a>
        <a href="   ">Whitespace href</a>
        <a href="#section">In-page anchor</a>
        <a href="mailto:test@example.com">Email</a>
        <a href="javascript:void(0)">JS</a>
        <a href="ftp://files.example.com/a.zip">FTP</a>
      </body>
    </html>
    """
    info = parse_html(html, base_url="https://example.com/")

    assert info.title == "No Valid Links"
    assert info.links == []
    assert info.link_count == 0
    assert info.format_text() == "Title: No Valid Links\nLinks: 0"


def test_extractor_rejects_non_positive_timeout() -> None:
    with pytest.raises(ValueError, match="timeout must be greater than 0"):
        WebInfoExtractor(timeout=0)


def test_extractor_creates_default_session_when_omitted() -> None:
    extractor = WebInfoExtractor(timeout=5.0)
    assert extractor.timeout == 5.0
    assert isinstance(extractor._session, requests.Session)


def test_extractor_extracts_using_redirected_final_url() -> None:
    html = """
    <html>
      <head><title>Redirected</title></head>
      <body><a href="guide/start">Start</a></body>
    </html>
    """
    session = StubSession(
        response=StubResponse(text=html, url="https://docs.example.com/v2/")
    )
    extractor = WebInfoExtractor(timeout=7.5, session=session)  # type: ignore[arg-type]

    info = extractor.extract("https://example.com/docs")

    assert session.calls == [("https://example.com/docs", 7.5)]
    assert info.title == "Redirected"
    assert info.links == ["https://docs.example.com/v2/guide/start"]


def test_extractor_falls_back_to_input_url_when_response_url_empty() -> None:
    html = "<html><head><title>Fallback</title></head><body><a href='/x'>X</a></body></html>"
    session = StubSession(response=StubResponse(text=html, url=""))
    extractor = WebInfoExtractor(session=session)  # type: ignore[arg-type]

    info = extractor.extract("https://example.com/page")

    assert info.links == ["https://example.com/x"]


@pytest.mark.parametrize(
    "bad_url",
    ["ftp://example.com/file", "example.com", "https://", ""],
)
def test_extractor_rejects_invalid_url(bad_url: str) -> None:
    session = StubSession(response=StubResponse(text=""))
    extractor = WebInfoExtractor(session=session)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Invalid HTTP/HTTPS URL"):
        extractor.extract(bad_url)

    assert session.calls == []


def test_extractor_raises_web_fetch_error_on_timeout() -> None:
    session = StubSession(error=requests.Timeout("request timed out"))
    extractor = WebInfoExtractor(timeout=2.0, session=session)  # type: ignore[arg-type]

    with pytest.raises(WebFetchError, match="Failed to fetch https://example.com"):
        extractor.extract("https://example.com")

    assert session.calls == [("https://example.com", 2.0)]


def test_extractor_raises_web_fetch_error_on_http_error() -> None:
    session = StubSession(
        response=StubResponse(
            text="Not Found",
            url="https://example.com/missing",
            status_error=requests.HTTPError("404 Client Error"),
        )
    )
    extractor = WebInfoExtractor(session=session)  # type: ignore[arg-type]

    with pytest.raises(WebFetchError, match="404 Client Error"):
        extractor.extract("https://example.com/missing")
