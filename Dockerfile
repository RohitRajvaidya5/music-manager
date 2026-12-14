# Multi-stage Dockerfile for Music Metadata Manager
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

# Install runtime dependencies first for optimal layer caching
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy source code and build project
COPY src ./src
RUN uv sync --frozen --no-dev

# Production runtime image
FROM python:3.12-slim-bookworm

LABEL maintainer="Music Metadata Manager"
LABEL description="Identify, enrich, and organize music metadata, album artwork, and lyrics."

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

# Working music directory mount point
VOLUME ["/music"]

ENTRYPOINT ["music-manager"]
CMD ["--help"]
