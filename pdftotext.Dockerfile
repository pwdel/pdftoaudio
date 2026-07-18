# syntax = docker/dockerfile:1.6

FROM python:3.11.9-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.10.9 /uv /uvx /bin/

COPY pyproject.toml uv.lock /tmp/pdftoaudio/

ENV UV_PROJECT_ENVIRONMENT=/opt/pdftoaudio-venv

RUN cd /tmp/pdftoaudio && uv sync --locked --no-dev --no-install-project

ENV PATH="/opt/pdftoaudio-venv/bin:$PATH"

# Set working directory in the container
WORKDIR /app

# This is where your code will go in the mounted directory
CMD ["python"]
