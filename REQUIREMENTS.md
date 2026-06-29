# Requirements

## Machine Tools

- Python 3.11 or newer.
- `direnv` for automatic local environment activation.
- A local virtual environment in `.venv/`; `.envrc` creates it on first allow.
- Google Cloud credentials for hosted synthesis, usually `secrets/key.json`.
- Google Cloud Text-to-Speech API enabled for the project behind those credentials.
- Docker is optional and only needed for the legacy `./read` workflow.
- `ffmpeg` is optional for now; it will matter when final MP3 stitching moves into the new CLI.

## Setup

```bash
direnv allow
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Put Google credentials here if you want direnv to expose them automatically:

```text
secrets/key.json
```

The repository ignores `secrets/`, `jobs/`, `books/*`, generated audio, and local Python environments.

## Regenerating Requirements

`requirements.txt` is generated from `requirements.in` with hashes:

```bash
uv pip compile requirements.in --generate-hashes --output-file requirements.txt
```
