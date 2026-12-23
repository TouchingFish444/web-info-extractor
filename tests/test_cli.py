"""Offline unit tests for the CLI entry point."""

from __future__ import annotations

import pytest

from web_info_extractor.cli import main
from web_info_extractor.extractor import PageInfo, WebFetchError, WebInfoExtractor


def test_cli_main_prints_extracted_info_and_returns_zero(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    recorded: dict[str, object] = {}

    def fake_extract(self: WebInfoExtractor, url: str) -> PageInfo:
        recorded["timeout"] = self.timeout
        recorded["url"] = url
        return PageInfo(title="Demo", links=["https://example.com/docs"])

    monkeypatch.setattr(WebInfoExtractor, "extract", fake_extract)

    exit_code = main(["https://example.com/", "--timeout", "3.5"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert recorded == {"timeout": 3.5, "url": "https://example.com/"}
    assert captured.out == "Title: Demo\nLinks: 1\n- https://example.com/docs\n"
    assert captured.err == ""


def test_cli_main_returns_one_on_invalid_url(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["ftp://example.com/"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert "Invalid HTTP/HTTPS URL" in captured.err


def test_cli_main_returns_one_on_fetch_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_extract(self: WebInfoExtractor, url: str) -> PageInfo:
        raise WebFetchError(f"Failed to fetch {url}: connection refused")

    monkeypatch.setattr(WebInfoExtractor, "extract", fake_extract)

    exit_code = main(["https://example.com/"])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert (
        "Error: Failed to fetch https://example.com/: connection refused"
        in captured.err
    )
