# UV Dependencies and Machine Tooling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `$subagent-driven-development` (recommended, if installed) or `$executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `pdftoaudio` a uv-managed project, add broadly useful system FFmpeg setup to both machine installers, and leave the current Mac with a verified working project environment.

**Architecture:** `pdftoaudio` will own its Python dependency declaration and lock in `pyproject.toml` and `uv.lock`. The separate `machinesetup` repository will continue to own cross-project executables, installing FFmpeg beside its existing uv formula while retaining PyYAML as the only baseline Python library.

**Tech Stack:** uv, Python 3.12, PEP 621 `pyproject.toml`, Homebrew, Bash, FFmpeg, unittest

## Global Constraints

- Support Python 3.11 through 3.13; use Python 3.12 for the current local environment.
- Use `pyproject.toml` and `uv.lock` as the only Python dependency authority.
- Keep `pypdf`, `google-cloud-texttospeech`, `protobuf`, and `pydub` project-scoped.
- Keep PyYAML as the only baseline Python library in `machinesetup`.
- Install the FFmpeg executable through machine setup on both macOS and Linux.
- Preserve all pre-existing uncommitted `machinesetup` changes for OBS Studio and asciinema.
- Never store credentials inside this or any other repository.
- Reference the existing credential only as `$HOME/.keys/googletexttospeech/gen-lang-client.json`; never hard-code a username.
- Do not read or print the credential contents.
- Do not call Google Cloud Text-to-Speech during verification.

---

### Task 1: Convert `pdftoaudio` to uv project metadata

**Files:**
- Create: `pyproject.toml`
- Create: `uv.lock` using `uv lock`
- Modify: `.envrc`
- Delete: `requirements.in`
- Delete: `requirements.txt`
- Modify: `README.md`
- Modify: `REQUIREMENTS.md`

**Interfaces:**
- Consumes: existing Python imports from `app/pdftoaudio_core/extract.py` and `app/pdftoaudio_core/synthesize.py`
- Produces: `uv sync --locked` creates `.venv` with `pypdf`, `google-cloud-texttospeech`, `protobuf`, and `pydub`

- [ ] **Step 1: Add project metadata with the existing application dependency versions**

Create `pyproject.toml`:

```toml
[project]
name = "pdftoaudio"
version = "0.1.0"
description = "Convert PDF books into chunked text and synthesized audio"
readme = "README.md"
requires-python = ">=3.11,<3.14"
dependencies = [
  "google-cloud-texttospeech==2.18.0",
  "protobuf==5.27.5",
  "pydub==0.25.1",
  "pypdf==5.1.0",
]
```

Do not carry forward the `ffmpeg==1.4` or `ffprobe==0.5` Python packages. They are unrelated wrappers and do not provide the required system executables.

- [ ] **Step 2: Generate the uv lock and verify resolution**

Run:

```bash
uv lock --python 3.12
uv lock --check
```

Expected: `uv.lock` is created and the check exits successfully.

- [ ] **Step 3: Make direnv activate uv's environment without creating one itself**

Replace `.envrc` with:

```bash
export UV_PYTHON=3.12

if [ -d "$PWD/.venv" ]; then
  source "$PWD/.venv/bin/activate"
fi

export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"

GOOGLE_TTS_KEY="$HOME/.keys/googletexttospeech/gen-lang-client.json"
if [ -z "${GOOGLE_APPLICATION_CREDENTIALS:-}" ] && [ -f "$GOOGLE_TTS_KEY" ]; then
  export GOOGLE_APPLICATION_CREDENTIALS="$GOOGLE_TTS_KEY"
fi
unset GOOGLE_TTS_KEY
```

The setup documentation will instruct users to run `uv sync` after `direnv allow`; `.envrc` must not mutate the environment by installing packages.

- [ ] **Step 4: Remove the legacy dependency authorities**

Delete `requirements.in` and `requirements.txt` with the patch tool. Confirm there are no remaining references:

```bash
rg -n 'requirements\.in|requirements\.txt|pip install' . -g '!docs/superpowers/plans/*' -g '!docs/superpowers/specs/*'
```

Expected: no active setup instructions or source messages refer to the deleted files. If `app/pdftoaudio_core/synthesize.py` still suggests `pip install -r requirements.txt`, change the exception message to:

```python
"google-cloud-texttospeech is required for provider 'google'. "
"Install project dependencies with: uv sync"
```

- [ ] **Step 5: Update project setup documentation**

In `REQUIREMENTS.md`, describe `uv`, Python 3.11–3.13, system FFmpeg, and the external credential path as machine requirements. State explicitly that credentials must never be copied into a repository. Replace the pip setup and requirements-regeneration sections with:

````markdown
## Setup

```bash
direnv allow
uv sync --locked
```

Run project commands and tests through the synced environment:

```bash
uv run ./pdftoaudio help
uv run python -m unittest discover -s tests -v
```

## Dependency updates

Add or remove project packages with `uv add` and `uv remove`. Commit both `pyproject.toml` and `uv.lock` after dependency changes.
````

Add a concise setup block near the top of `README.md` using `direnv allow` and `uv sync --locked` before the job workflow.

Replace active references to `secrets/key.json` with `$HOME/.keys/googletexttospeech/gen-lang-client.json`. Keep the CLI's `--credentials` option documented as an override, but show only paths outside the repository.

- [ ] **Step 6: Verify project metadata and documentation**

Run:

```bash
uv lock --check
git diff --check
rg -n 'requirements\.in|requirements\.txt|pip install' . -g '!docs/superpowers/plans/*' -g '!docs/superpowers/specs/*'
```

Expected: lock and diff checks pass; the search returns no stale active references.

- [ ] **Step 7: Commit the uv migration**

```bash
git add pyproject.toml uv.lock .envrc README.md REQUIREMENTS.md app/pdftoaudio_core/synthesize.py requirements.in requirements.txt
git commit -m "Migrate project dependencies to uv"
```

---

### Task 2: Add FFmpeg to macOS and Linux machine setup

**Files:**
- Modify: `/Users/patrick/Projects/machinesetup/MACOS/install.sh`
- Modify: `/Users/patrick/Projects/machinesetup/LINUX/install.sh`
- Modify: `/Users/patrick/Projects/machinesetup/MACOS/MACOS.md`
- Modify: `/Users/patrick/Projects/machinesetup/LINUX/LINUX.md`
- Modify: `/Users/patrick/Projects/machinesetup/README.md`
- Modify: `/Users/patrick/Projects/machinesetup/OBJECTIVE.md`
- Create or modify at install time: `$HOME/.gitignore_global`

**Interfaces:**
- Consumes: existing Homebrew installation and verification conventions in both installers
- Produces: `ffmpeg` and `ffprobe` executables available on `PATH`; `$HOME/.keys` mode `700`; global Git ignore coverage for `.keys/`; documentation that keeps uv and PyYAML ownership explicit

- [ ] **Step 1: Record the dirty-worktree baseline before editing**

Run:

```bash
git -C /Users/patrick/Projects/machinesetup status --short
git -C /Users/patrick/Projects/machinesetup diff > /tmp/machinesetup-before-ffmpeg.patch
```

Expected: the six existing modified files are recorded. Do not restore, overwrite, or reformat the OBS/asciinema changes.

- [ ] **Step 2: Add FFmpeg to both Homebrew formula lists**

In `MACOS/install.sh` and `LINUX/install.sh`, add `ffmpeg` to the existing `brew install` command beside the other core CLI formulas. Keep the already-present `uv` entry unchanged.

The macOS command must contain:

```bash
brew install ansible multipass direnv uv go node pyenv pyenv-virtualenv pre-commit gettext tree gh trufflehog terraform doctl ossp-uuid k6 asciinema ffmpeg
```

The Linux command must contain:

```bash
brew install ansible direnv uv go node pyenv pyenv-virtualenv pre-commit gettext tree gh trufflehog terraform doctl ossp-uuid k6 asciinema ffmpeg
```

- [ ] **Step 3: Add executable verification to both installers**

After the existing asciinema check in each installer, add:

```bash
if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "FFmpeg installation appears to have failed." >&2
  exit 1
fi

if ! command -v ffprobe >/dev/null 2>&1; then
  echo "ffprobe installation appears to have failed." >&2
  exit 1
fi
```

Add these lines to each printed verification checklist:

```bash
echo "  ffmpeg -version"
echo "  ffprobe -version"
```

- [ ] **Step 4: Document FFmpeg and confirm uv remains covered**

Update both platform guides' core CLI lists and Homebrew examples to include `ffmpeg`. Add `ffmpeg -version` and `ffprobe -version` to both copies of each guide's verification checklist.

In `README.md`:

- Add `ffmpeg` to the Core CLI list that already contains `uv`.
- Add a media-tooling sentence explaining that FFmpeg provides `ffmpeg` and `ffprobe`.
- Keep the Python baseline limited to PyYAML.

In `OBJECTIVE.md`, add:

```markdown
- [x] Install and document FFmpeg media tooling
```

- [ ] **Step 5: Add external credential-directory safeguards to both installers**

After shell initialization in each installer, add:

```bash
mkdir -p "$HOME/.keys"
chmod 700 "$HOME/.keys"
GLOBAL_GITIGNORE="$HOME/.gitignore_global"
append_if_missing "$GLOBAL_GITIGNORE" '.keys/'
git config --global core.excludesFile "$GLOBAL_GITIGNORE"
```

Document `$HOME/.keys` as the location for external credentials in both platform guides. Explain that `.keys/` is globally ignored as defense-in-depth, permissions are restricted, and credentials must never be copied into project repositories.

- [ ] **Step 6: Verify scripts and preservation of prior work**

Run:

```bash
bash -n /Users/patrick/Projects/machinesetup/MACOS/install.sh
bash -n /Users/patrick/Projects/machinesetup/LINUX/install.sh
rg -n 'brew install.*uv.*ffmpeg|ffmpeg -version|ffprobe -version|PyYAML|gitignore_global|\.keys/' /Users/patrick/Projects/machinesetup
git -C /Users/patrick/Projects/machinesetup diff --check
git -C /Users/patrick/Projects/machinesetup diff --stat
```

Expected: both syntax checks and the whitespace check pass; uv, FFmpeg, ffprobe, PyYAML, and external credential safeguards are documented; the existing OBS/asciinema changes remain in the diff.

- [ ] **Step 7: Leave the combined dirty branch uncommitted for owner review**

Because all six target files already contain user-owned uncommitted work, do not create a commit that silently combines unrelated OBS/asciinema and FFmpeg changes. Report the final diff and let the repository owner decide whether to commit the branch together or split it interactively.

---

### Task 3: Install and verify dependencies on the current Mac

**Files:**
- Replace generated directory: `.venv/`
- Read only: `pyproject.toml`, `uv.lock`

**Interfaces:**
- Consumes: Task 1's locked uv project and Task 2's documented FFmpeg formula
- Produces: working `ffmpeg`, `ffprobe`, and `.venv/bin/python` with all project imports

- [ ] **Step 1: Install the system FFmpeg formula**

Run:

```bash
brew install ffmpeg
ffmpeg -version
ffprobe -version
```

Expected: Homebrew succeeds and both commands print version information.

- [ ] **Step 2: Secure the existing external credential without reading it**

Run:

```bash
mkdir -p "$HOME/.keys/googletexttospeech"
chmod 700 "$HOME/.keys" "$HOME/.keys/googletexttospeech"
chmod 600 "$HOME/.keys/googletexttospeech/gen-lang-client.json"
stat -f '%N mode=%Sp' "$HOME/.keys" "$HOME/.keys/googletexttospeech" "$HOME/.keys/googletexttospeech/gen-lang-client.json"
```

Expected: both directories report `drwx------` and the JSON reports `-rw-------`. Do not use commands that output file contents.

- [ ] **Step 3: Configure the current global Git ignore**

Run the same idempotent operations defined in Task 2, then verify:

```bash
git config --global --get core.excludesFile
rg -n '^\.keys/$' "$HOME/.gitignore_global"
```

Expected: Git reports `$HOME/.gitignore_global` and the file contains exactly one `.keys/` entry.

- [ ] **Step 4: Preserve the broken environment before replacement**

Resolve a temporary backup directory and move only the project `.venv` into it:

```bash
PDFAUDIO_VENV_BACKUP="$(mktemp -d /tmp/pdftoaudio-venv-backup.XXXXXX)"
mv /Users/patrick/Projects/github_io_repos/pdftoaudio/.venv "$PDFAUDIO_VENV_BACKUP/.venv"
printf 'Old environment preserved at %s\n' "$PDFAUDIO_VENV_BACKUP/.venv"
```

Expected: the old generated environment remains recoverable under `/tmp`; no source or job data moves.

- [ ] **Step 5: Sync the locked environment with Python 3.12**

Run from the project root:

```bash
uv python install 3.12
uv sync --locked --python 3.12
```

Expected: uv creates `.venv` and installs all locked dependencies.

- [ ] **Step 6: Verify dependency imports without credentials or network calls**

Run:

```bash
uv run python -c 'import pypdf, google.cloud.texttospeech, google.protobuf, pydub; print("project imports: ok")'
uv pip check
```

Expected: imports print `project imports: ok`; `uv pip check` reports no broken requirements. Importing the Google client library must not instantiate a client or call its API. Verify that `GOOGLE_APPLICATION_CREDENTIALS` expands from `$HOME`, but do not print or parse the referenced file.

- [ ] **Step 7: Run the complete local test suite**

Run:

```bash
uv run python -m unittest discover -s tests -v
```

Expected: all tests pass without Google credentials.

- [ ] **Step 8: Refresh and verify the codebase graph after repository changes**

Run:

```bash
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py index .
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py stats
git status --short
```

Expected: the graph refresh succeeds, `.codebase-graph/` remains the only unrelated untracked path, and all intended `pdftoaudio` changes are committed.
