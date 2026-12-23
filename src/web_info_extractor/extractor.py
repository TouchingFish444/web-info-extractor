"""Core HTML parsing and web page fetching logic."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_TIMEOUT: float = 10.0
ALLOWED_SCHEMES: frozenset[str] = frozenset({"http", "https"})


class WebFetchError(RuntimeError):
    """Raised when fetching a web page fails."""


@dataclass(frozen=True)
class PageInfo:
    """Extracted summary information for a single web page."""

    title: str
    links: list[str]

    @property
    def link_count(self) -> int:
        """Return the number of deduplicated valid links."""
        return len(self.links)

    def format_text(self) -> str:
        """Format extracted page info as human-readable text."""
        lines = [f"Title: {self.title}", f"Links: {self.link_count}"]
        if self.links:
            lines.extend(f"- {link}" for link in self.links)
        return "\n".join(lines)


def _is_valid_http_url(url: str) -> bool:
    """Return True if *url* uses http/https and includes a network location."""
    parsed = urlparse(url)
    return parsed.scheme in ALLOWED_SCHEMES and bool(parsed.netloc)


def parse_html(html: str, base_url: str) -> PageInfo:
    """Parse HTML content and extract the page title and unique HTTP/HTTPS links.

    Relative ``href`` values are resolved against ``base_url``. Pure in-page
    anchors (starting with ``#``) are skipped, and URL fragments are stripped
    before deduplicating in first-seen order.
    """
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""

    links: list[str] = []
    seen: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = str(anchor["href"]).strip()
        if not href or href.startswith("#"):
            continue

        absolute_url, _ = urldefrag(urljoin(base_url, href))
        if not _is_valid_http_url(absolute_url):
            continue

        if absolute_url not in seen:
            seen.add(absolute_url)
            links.append(absolute_url)

    return PageInfo(title=title, links=links)


class WebInfoExtractor:
    """Fetch web pages over HTTP(S) and extract structured page information."""

    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT,
        session: requests.Session | None = None,
    ) -> None:
        if timeout <= 0:
            raise ValueError("timeout must be greater than 0")
        self.timeout = timeout
        self._session = session if session is not None else requests.Session()

    def fetch_html(self, url: str) -> tuple[str, str]:
        """Fetch raw HTML from *url* and return ``(html, final_url)``."""
        if not _is_valid_http_url(url):
            raise ValueError(f"Invalid HTTP/HTTPS URL: {url}")

        try:
            response = self._session.get(url, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise WebFetchError(f"Failed to fetch {url}: {exc}") from exc

        return response.text, response.url or url

    def extract(self, url: str) -> PageInfo:
        """Fetch *url* and return extracted :class:`PageInfo`."""
        html, final_url = self.fetch_html(url)
        return parse_html(html, base_url=final_url)
