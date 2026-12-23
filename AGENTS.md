# AGENTS.md

> Project-level instructions for Coding Agents working on `web-info-extractor`.
> Structure inspired by `cyberkaida/reverse-engineering-assistant/AGENTS.md`, updated to reflect the finalized codebase, offline test suite, coverage requirements, Ruff rules, and `pre-commit` hooks.

## Project Overview

`web-info-extractor` is a lightweight Python package that fetches a web page by URL and extracts structured summary information:

- **Page title**: text inside `<title>` (returns `""` when missing or blank).
- **Valid hyperlinks**: absolute `http`/`https` URLs extracted from `<a href="...">` tags; relative URLs are resolved against the final response URL, pure in-page anchors (`#...`) are skipped, URL fragments are stripped via `urllib.parse.urldefrag`, and links are deduplicated in first-seen order.
- **Link count**: total number of deduplicated valid links (`PageInfo.link_count`).

Keep core business logic concise (~100 lines, strictly <= 150 lines excluding tests, config files, comments, and blank lines). Do not add a GUI, web server, or heavy CLI framework.

---

## Development Tools & Commands

- **Language & Manager**: Python 3.11+, managed with `uv` (`pyproject.toml` + `uv.lock`; never commit `.venv/`).
- **Runtime Dependencies**: `requests` (`>=2.34.2`), `beautifulsoup4` (`>=4.15.0`).
- **Dev Dependencies**: `pytest`, `pytest-cov`, `ruff`, `pre-commit`.

### Common Commands

```bash
# Restore locked runtime + dev environment
uv sync

# Run the CLI against a URL
uv run web-info-extractor https://www.iana.org/domains/reserved
uv run web-info-extractor https://www.iana.org/domains/reserved --timeout 5

# Inspect dependency tree
uv tree

# Run automated offline tests with statement & branch coverage
uv run pytest -v --cov=web_info_extractor --cov-branch --cov-report=term-missing

# Static analysis & format checks (Ruff)
uv run ruff check .
uv run ruff format --check .

# Install and run Git pre-commit hooks
uv run pre-commit install
uv run pre-commit run --all-files
```

---

## Project Structure

```text
web-info-extractor/
├── AGENTS.md                        # Project-level instructions for Coding Agents
├── .pre-commit-config.yaml          # Ruff check & format pre-commit hook configuration
├── pyproject.toml                   # Package metadata, uv dependencies, scripts, Ruff config
├── uv.lock                          # Locked dependency graph
├── README.md                        # Setup and usage documentation
├── src/
│   └── web_info_extractor/
│       ├── __init__.py              # Public API re-exports
│       ├── extractor.py             # PageInfo, WebFetchError, parse_html(), WebInfoExtractor
│       └── cli.py                   # argparse CLI (build_parser, main)
└── tests/
    ├── test_extractor.py            # Offline unit tests for HTML parsing and HTTP fetching
    └── test_cli.py                  # Offline unit tests for CLI entry point
```

---

## Development & Coding Guidelines

### Code Style (PEP 8 & Ruff)
- **Target Version**: Python **3.11+**.
- **Ruff Configuration** (`pyproject.toml`): `line-length = 88`, lint rules `select = ["E4", "E7", "E9", "F", "I"]`.
- **Naming**: Classes & exceptions `PascalCase`; functions, methods, and variables `snake_case`; constants `UPPER_SNAKE_CASE`.
- **Typing & Docstrings**: Annotate all public functions, methods, and attributes with modern built-in generics (`list[str]`, `str | None`); keep concise docstrings on public APIs.

### Architecture & Error Handling
- Keep **HTML parsing** (`parse_html`) pure and independent of network I/O.
- Encapsulate **HTTP fetching** in `WebInfoExtractor` with explicit `timeout > 0`, `response.raise_for_status()`, and injectable `session` for offline testing.
- Validate `http`/`https` URLs before sending requests (`ValueError` on invalid URLs or non-positive timeout) and wrap `requests.RequestException` in `WebFetchError` preserving the exception chain.
- Keep CLI argument parsing and exit-code handling isolated in `cli.py`.

---

## Testing & Quality Gates

1. **Offline Tests Only**: Unit tests in `tests/` must never depend on live website availability; mock/stub HTTP responses via `StubSession`/`StubResponse` or `pytest.MonkeyPatch`.
2. **Coverage Thresholds**:
   - Business code statement coverage must remain **100%**.
   - Branch coverage must remain **>= 50%** (currently **100%** across all business branches).
   - Never use `# pragma: no cover` or artificial coverage exclusions to game metrics.
3. **Pre-Commit Verification**: Before every commit, ensure `uv run pytest --cov=web_info_extractor --cov-branch --cov-report=term-missing`, `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pre-commit run --all-files` all pass cleanly.
4. **Scope & Hygiene**: Never add unnecessary dependencies, commit `.venv/` or cache files, or leak credentials/tokens.
