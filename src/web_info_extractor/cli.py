"""Command-line interface for web-info-extractor."""

from __future__ import annotations

import argparse
import sys

from web_info_extractor.extractor import (
    DEFAULT_TIMEOUT,
    WebFetchError,
    WebInfoExtractor,
)


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="web-info-extractor",
        description="Extract the title and unique HTTP/HTTPS links from a web page.",
    )
    parser.add_argument("url", help="Target HTTP/HTTPS URL to fetch and parse.")
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP request timeout in seconds (default: {DEFAULT_TIMEOUT}).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning process exit code."""
    args = build_parser().parse_args(argv)
    try:
        extractor = WebInfoExtractor(timeout=args.timeout)
        info = extractor.extract(args.url)
    except (ValueError, WebFetchError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(info.format_text())
    return 0
