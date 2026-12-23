# web-info-extractor

A lightweight Python tool built with `uv`, `requests`, and `beautifulsoup4` to extract a web page's title and deduplicated absolute HTTP/HTTPS links.

## Setup

```bash
uv sync
```

## Usage

```bash
uv run web-info-extractor https://www.iana.org/domains/reserved
```

Optional timeout configuration (default: `10.0` seconds):

```bash
uv run web-info-extractor https://www.iana.org/domains/reserved --timeout 5
```

Example output:

```text
Title: IANA-managed Reserved Domains
Links: 44
- https://www.iana.org/
- https://www.iana.org/domains
- https://www.iana.org/protocols
...
```
