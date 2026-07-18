# syntax = docker/dockerfile:1.6

FROM python:3.11.9-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /uvx /bin/

# Set environment variable to avoid interactive prompts during build
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

COPY pyproject.toml uv.lock /app/

ENV UV_PROJECT_ENVIRONMENT=/opt/pdftoaudio-venv

RUN <<EOF
    apt-get update
    apt-get upgrade -y
    apt-get install -y --no-install-recommends \
        ffmpeg
    apt-get clean
    rm -rf /var/lib/apt/lists/*
EOF

RUN uv sync --locked --no-dev --no-install-project

ENV PATH="/opt/pdftoaudio-venv/bin:$PATH"

# Copy your Python app into the container
COPY . /app
