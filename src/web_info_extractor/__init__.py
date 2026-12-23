"""Public API exports for web-info-extractor."""

from web_info_extractor.cli import main
from web_info_extractor.extractor import (
    DEFAULT_TIMEOUT,
    PageInfo,
    WebFetchError,
    WebInfoExtractor,
    parse_html,
)

__all__ = [
    "DEFAULT_TIMEOUT",
    "PageInfo",
    "WebFetchError",
    "WebInfoExtractor",
    "main",
    "parse_html",
]
