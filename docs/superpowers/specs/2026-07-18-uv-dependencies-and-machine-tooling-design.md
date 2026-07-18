# UV Dependencies and Machine Tooling Design

## Objective

Make PDF-to-audio development reproducible with uv while keeping broadly useful machine tools in `machinesetup`. Install and verify the dependencies on the current Mac without managing Google credentials.

## Dependency Boundary

`pdftoaudio` owns its Python application dependencies:

- `pypdf`
- `google-cloud-texttospeech`
- `protobuf`
- `pydub`

These dependencies belong in `pyproject.toml` and `uv.lock`. The existing `requirements.in` and `requirements.txt` files will be removed so uv is the only dependency authority. The project will use a uv-managed `.venv` and a supported stable Python version rather than the currently broken Homebrew Python 3.14 environment.

`machinesetup` owns generally useful machine-level tools and baseline Python libraries:

- Keep PyYAML in the baseline pyenv Python.
- Keep uv in the macOS and Linux core CLI installations.
- Add the system `ffmpeg` package on macOS and Linux, including `ffmpeg` and `ffprobe` verification.
- Do not add PDF-to-audio Python libraries to the baseline Python environment.

`ffmpeg` is included in machine setup because it is broadly useful for Codex-driven audio and video inspection, conversion, and generation. It cannot be installed as an executable through `uv sync`.

## Project Workflow

The project setup flow will be:

```bash
direnv allow
uv sync
uv run python -m unittest discover -s tests -v
```

`.envrc` will expose the project environment and existing `PYTHONPATH` behavior without creating a virtual environment through `python -m venv`. Documentation will use uv commands consistently. `secrets/key.json` remains optional and user-managed.

## Machine Setup Changes

The macOS installer will add `ffmpeg` to its Homebrew formula list. The Linux installer will also install `ffmpeg` through Homebrew, matching the repository's existing cross-platform CLI convention. Both scripts will fail clearly if either `ffmpeg` or `ffprobe` is unavailable after installation.

The macOS and Linux documentation, root README, objective checklist, and verification output will identify `ffmpeg` as core media tooling. Existing uncommitted changes for OBS Studio and asciinema will be preserved and extended rather than overwritten.

The existing uv installation is already correct in both setup scripts. The change will retain it and make its presence explicit in documentation and verification rather than adding a second installation path.

## Current Machine Installation

On the current Mac:

1. Install Homebrew `ffmpeg`.
2. Replace the broken project `.venv` with a uv-managed environment using a stable supported Python.
3. Run `uv sync` from the repository.
4. Verify `ffmpeg`, `ffprobe`, `pypdf`, Google Cloud Text-to-Speech, protobuf, and pydub.
5. Run the complete local test suite.

Recreating `.venv` is safe because it is generated project state. No source documents, generated jobs, audio, or secrets will be deleted.

## Error Handling and Verification

- Dependency resolution must produce a committed `uv.lock`.
- `uv sync --locked` must succeed after lock generation.
- Both machine setup shell scripts must pass syntax checking.
- The project test suite must pass inside the uv environment.
- Google synthesis will not be called because credentials are intentionally out of scope.
- The machine setup repository's pre-existing modifications must remain intact.

## Scope

This work does not implement MP3 finalization, obtain Google credentials, start Docker, or change application behavior. It only establishes dependency ownership, installs required local tooling, and updates setup automation and documentation.
