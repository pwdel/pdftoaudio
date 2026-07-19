# Requirements

## Machine Tools

- Python 3.11 through 3.14; the local uv environment uses Python 3.14.
- `direnv` for automatic local environment activation.
- `uv` for Python installation, dependency locking, and the local `.venv/`.
- System `ffmpeg` with the AAC encoder and `ffprobe` with chapter output for MP3 and M4B finalization.
- The `codex` CLI for `clean --mode codex`.
- Google Cloud credentials for hosted synthesis at `$HOME/.keys/googletexttospeech/gen-lang-client.json`.
- Google Cloud Text-to-Speech API enabled for the project behind those credentials.
- Docker is optional and only needed for the legacy `./read` workflow.

## Setup

```bash
direnv allow
uv sync --locked
```

Run project commands and tests through the synced environment:

```bash
uv run ./pdftoaudio help
uv run python -m unittest discover -s tests -v
ffmpeg -hide_banner -encoders | rg ' AAC| aac '
ffprobe -version
```

Keep credentials outside every repository. `.envrc` uses `$HOME/.keys/googletexttospeech/gen-lang-client.json` when it exists and respects an existing `GOOGLE_APPLICATION_CREDENTIALS` override. Never copy a service-account JSON file into this project.

The repository ignores `jobs/`, `books/*`, generated audio, and local Python environments.

Codex cleanup and Google synthesis can consume paid usage. Test individual cleanup sections and short speech chunks before running a full book.

## Dependency updates

Add or remove project packages with `uv add` and `uv remove`. Commit both `pyproject.toml` and `uv.lock` after dependency changes.
