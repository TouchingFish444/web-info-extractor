FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

# Install locked runtime and dev dependencies first for better layer caching
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-install-project

# Copy application source and test suite, then install the package
COPY src ./src
COPY tests ./tests
RUN uv sync --frozen

# Run all automated tests by default when the container starts
CMD ["uv", "run", "--no-sync", "pytest", "-q"]
