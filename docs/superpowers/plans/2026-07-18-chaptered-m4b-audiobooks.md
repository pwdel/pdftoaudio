# Chaptered M4B Audiobooks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `$subagent-driven-development` (recommended, if installed) or `$executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add editable structure-aware chapters and produce verified Apple-compatible M4B audiobooks while retaining the existing MP3 output.

**Architecture:** A new `chapters` stage creates validated `book.json` and `chapters.json` files from cleaned text. Chunk and synthesis reports propagate chapter identity without allowing TTS chunks to cross boundaries. Finalization retains the v0.1.0 MP3 path, derives chapter timestamps from probed source segments, and creates an AAC M4B with embedded metadata and optional cover art.

**Tech Stack:** Python 3.11-3.14 standard library, unittest, FFmpeg, ffprobe, existing uv environment.

## Global Constraints

- Preserve `audio/final.mp3` and existing unchaptered jobs.
- Default finalization also writes `audio/final.m4b` with AAC audio at 64 kbps.
- Include front matter by default; `--exclude-front-matter` marks it excluded before chunking and TTS.
- Do not add Python dependencies or copy credentials or cover files into Git.
- Reject stale source digests, noncontiguous chapter ranges, invalid covers, and malformed probe results.
- Never let a TTS chunk cross a chapter boundary.
- Verify embedded chapter order, titles, timestamps, AAC codec, and requested cover art before publishing M4B.

---

### Task 1: Job paths and chapter planning

**Files:**
- Create: `app/pdftoaudio_core/chapters.py`
- Modify: `app/pdftoaudio_core/jobs.py`
- Create: `tests/test_chapters.py`
- Modify: `tests/test_jobs.py`

**Interfaces:**
- Produces: `FRONT_MATTER_TYPES: frozenset[str]`
- Produces: `source_digest(text: str) -> str`
- Produces: `detect_chapter_boundaries(text: str) -> list[dict[str, Any]]`
- Produces: `validate_chapter_plan(paths: JobPaths, text: str | None = None) -> dict[str, Any]`
- Produces: `plan_chapters(paths: JobPaths, force: bool = False, exclude_front_matter: bool = False) -> dict[str, Any]`
- Adds paths: `book_metadata`, `chapters_manifest`, `final_m4b`, `finalize_ffmetadata`

- [ ] **Step 1: Write failing chapter and path tests**

Cover testimonial, copyright, preface, numbered chapter, and appendix headings; contiguous ranges; `Opening` fallback; default inclusion; excluded front matter; refusal to overwrite; digest mismatch; gaps; overlaps; empty titles; and generated default book metadata. Assert `resolve_job` exposes all four new paths.

- [ ] **Step 2: Run tests and prove the module/paths are missing**

Run: `uv run python -m unittest tests.test_chapters tests.test_jobs -v`

Expected: FAIL on the missing module and attributes.

- [ ] **Step 3: Implement deterministic planning and strict validation**

Use SHA-256 over exact UTF-8 cleaned text. Scan isolated lines with character offsets and classify only high-confidence headings. Build ranges from each boundary to the next; prepend `Opening` when necessary. Store IDs as three-digit strings. Validate schema, digest, exact contiguous coverage from zero through `len(text)`, unique IDs, nonblank titles and source slices, allowed types, booleans, and integer offsets. Generate `book.json` with a title derived from hyphenated job names and empty authors/description.

- [ ] **Step 4: Run focused tests**

Run: `uv run python -m unittest tests.test_chapters tests.test_jobs -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add app/pdftoaudio_core/chapters.py app/pdftoaudio_core/jobs.py tests/test_chapters.py tests/test_jobs.py
git commit -m "Add editable audiobook chapter plans"
```

---

### Task 2: Chapter-aware chunk and synthesis handoff

**Files:**
- Modify: `app/pdftoaudio_core/chunk.py`
- Modify: `app/pdftoaudio_core/synthesize.py`
- Modify: `tests/test_chunk.py`
- Modify: `tests/test_synthesize.py`

**Interfaces:**
- Consumes: `validate_chapter_plan(paths, text)`
- Extends chunk entries with: `chapter_id`, `chapter_title`, `chapter_type`
- Extends synthesis entries with the same fields

- [ ] **Step 1: Write failing propagation tests**

Create a two-chapter plan where each chapter is smaller than the byte limit and assert two chunks still result. Assert excluded chapters generate no files, no chunk crosses a boundary, stale plans fail before forced output deletion, legacy jobs remain unchaptered, and synthesis copies the chapter fields from `reports/chunk.json` rather than guessing from filenames.

- [ ] **Step 2: Run tests and verify failure**

Run: `uv run python -m unittest tests.test_chunk tests.test_synthesize -v`

Expected: FAIL because chunking ignores chapter plans and synthesis does not propagate fields.

- [ ] **Step 3: Implement chapter-aware chunking**

For cleaned source with `chapters.json`, validate before mutating files, iterate included chapter slices in manifest order, split each independently, and add chapter fields to every entry. Preserve the legacy whole-text path for sanitized source and jobs without a chapter plan. Reject plans with zero included chapters.

- [ ] **Step 4: Implement synthesis report propagation**

Load `reports/chunk.json`, index entries by exact `path`, require an entry for every text chunk, and copy optional chapter fields into output entries. Legacy reports without chapter fields remain valid.

- [ ] **Step 5: Run focused tests and commit**

Run: `uv run python -m unittest tests.test_chunk tests.test_synthesize -v`

Expected: PASS.

```bash
git add app/pdftoaudio_core/chunk.py app/pdftoaudio_core/synthesize.py tests/test_chunk.py tests/test_synthesize.py
git commit -m "Preserve chapters through speech synthesis"
```

---

### Task 3: Chapter timestamps, metadata, and M4B finalization

**Files:**
- Create: `app/pdftoaudio_core/m4b.py`
- Modify: `app/pdftoaudio_core/finalize.py`
- Create: `tests/test_m4b.py`
- Modify: `tests/test_finalize.py`

**Interfaces:**
- Produces: `probe_segment_durations(audio_files: list[Path], runner: CommandRunner) -> list[float]`
- Produces: `build_timed_chapters(entries: list[dict[str, Any]], durations: list[float]) -> list[dict[str, Any]]`
- Produces: `render_ffmetadata(book: dict[str, Any], chapters: list[dict[str, Any]]) -> str`
- Produces: `create_m4b(paths: JobPaths, audio_files: list[Path], synthesis: dict[str, Any], cover: Path | None, runner: CommandRunner) -> dict[str, Any]`
- Extends: `finalize_job(paths, force=False, runner=None, create_m4b_output=True, cover=None)`

- [ ] **Step 1: Write failing timing and metadata tests**

Test cumulative millisecond boundaries across multiple segments per chapter, chapter transitions, final end time, escaping of backslash/equals/semicolon/hash/newline, global title/author/narrator/description/language/genre mapping, missing chapter identity fallback, and mismatched duration counts.

- [ ] **Step 2: Write failing M4B command and verification tests**

Use a recording fake runner to assert segment probes, AAC `64k`, `-map_metadata`, `-map_chapters`, no-cover command, JPEG/PNG attached-picture command, missing/unsupported cover rejection, atomic temporary cleanup, AAC codec enforcement, exact chapter title/count/order/timestamp verification, and preservation of a successfully created MP3 when M4B fails.

- [ ] **Step 3: Run tests and prove failure**

Run: `uv run python -m unittest tests.test_m4b tests.test_finalize -v`

Expected: FAIL because M4B support does not exist.

- [ ] **Step 4: Implement the focused M4B module**

Probe each segment using ffprobe JSON. Group consecutive synthesis entries by chapter ID; use `Book` as the legacy fallback. Render FFmetadata with millisecond timebase. Load and validate `book.json` when present. Resolve an explicit cover first, then configured cover. Build FFmpeg inputs for concat and FFmetadata, optionally map an attached picture, encode audio as AAC 64 kbps, and probe `format`, `streams`, and `chapters` from the temporary result. Compare the probe to expected metadata before atomic rename.

- [ ] **Step 5: Integrate without weakening MP3 finalization**

Keep the existing concat-copy MP3 operation and verification. Then call `create_m4b` unless disabled. Write schema-version-2 `finalize.json` containing `outputs.mp3`, optional `outputs.m4b`, input segments, embedded chapters, cover state, and commands. On M4B failure remove only `.final.tmp.m4b` and mark finalization failed while preserving `final.mp3`.

- [ ] **Step 6: Run focused tests and commit**

Run: `uv run python -m unittest tests.test_m4b tests.test_finalize -v`

Expected: PASS.

```bash
git add app/pdftoaudio_core/m4b.py app/pdftoaudio_core/finalize.py tests/test_m4b.py tests/test_finalize.py
git commit -m "Publish verified chaptered M4B audiobooks"
```

---

### Task 4: CLI workflow and status progression

**Files:**
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `app/pdftoaudio_core/jobs.py`
- Modify: `tests/test_cli.py`
- Modify: `tests/test_jobs.py`

**Interfaces:**
- Adds: `chapters BOOK [--force] [--exclude-front-matter]`
- Adds finalize/stitch flags: `--no-m4b`, `--cover PATH`

- [ ] **Step 1: Write failing CLI and status tests**

Assert help lists `chapters`; command output reports included/excluded counts and next chunk command; cleanup points to chapters; finalize passes `create_m4b_output` and expanded cover; summary names both outputs; status displays `book.json`, `chapters.json`, and `audio/final.m4b`; next-step progression includes chapters; and a manifest policy for `--no-m4b` can complete without M4B.

- [ ] **Step 2: Run tests and prove failure**

Run: `uv run python -m unittest tests.test_cli tests.test_jobs -v`

Expected: FAIL on missing commands, flags, paths, and progression.

- [ ] **Step 3: Wire commands and status**

Import `plan_chapters`, add parser arguments and routing, update all next-command strings, print both final outputs when applicable, and record `settings.m4b_enabled` so status distinguishes deliberate legacy output from an incomplete modern job.

- [ ] **Step 4: Run focused tests and commit**

Run: `uv run python -m unittest tests.test_cli tests.test_jobs -v`

Expected: PASS.

```bash
git add app/pdftoaudio_core/cli.py app/pdftoaudio_core/jobs.py tests/test_cli.py tests/test_jobs.py
git commit -m "Expose chaptered audiobook workflow"
```

---

### Task 5: Documentation and release-facing guidance

**Files:**
- Modify: `README.md`
- Modify: `REQUIREMENTS.md`
- Modify: `TODO.md`

**Interfaces:**
- Documents the v0.2 workflow, editable artifacts, formats, players, transfer, and migration.

- [ ] **Step 1: Update workflow and artifact documentation**

Document `chapters`, `book.json`, `chapters.json`, front-matter defaults and exclusions, no-cross-boundary chunking, `final.mp3`, `final.m4b`, optional cover behavior, and `ffprobe` verification. Explain that M4B is MPEG-4 audio conventionally using AAC and chapter metadata, while MP3 remains the universal fallback.

- [ ] **Step 2: Add player and Apple transfer guidance**

Recommend Apple Books, explain Mac import plus Finder/iCloud transfer, list BookPlayer as the free iPhone import alternative, VLC as cross-platform fallback, and Audiobookshelf as optional self-hosted infrastructure. State that Apple Podcasts is not the local-audiobook default.

- [ ] **Step 3: Update requirements and roadmap**

Require FFmpeg with AAC encoding support and ffprobe chapter output. Mark chaptered M4B and metadata complete; retain hosting and provider work as future items.

- [ ] **Step 4: Verify prose and commit**

Run:

```bash
rg -n 'chapters|M4B|Apple Books|BookPlayer|final\.mp3|final\.m4b|front matter' README.md REQUIREMENTS.md TODO.md
git diff --check
```

Expected: all topics present and no whitespace errors.

```bash
git add README.md REQUIREMENTS.md TODO.md
git commit -m "Document chaptered M4B audiobooks"
```

---

### Task 6: Full automated and real-job verification

**Files:**
- Generated and ignored: `jobs/pragmatic-programmer-pages-001-010/**`

**Interfaces:**
- Verifies the complete specification against real FFmpeg and ffprobe output.

- [ ] **Step 1: Run the complete automated suite**

Run:

```bash
uv lock --check
uv pip check
uv run python -m unittest discover -s tests -v
uv run python -m compileall -q app
git diff --check
```

Expected: dependency checks and every test pass.

- [ ] **Step 2: Upgrade the ten-page job metadata**

Run `chapters --force`, inspect detected testimonials/contents boundaries, set title and authors in ignored `book.json`, then force-rechunk. Confirm every chunk has one chapter ID and front matter is included.

- [ ] **Step 3: Produce and inspect the real M4B**

Reuse existing synthesized MP3s only if chunk text and audio identities still match; otherwise synthesize the bounded job again with the external credentials. Run `finalize --force`, then use ffprobe JSON to prove AAC, positive duration/size, ordered chapters, and expected titles. Confirm `final.mp3` remains playable and duration-compatible.

- [ ] **Step 4: Verify exclusion policy without paid calls**

Regenerate chapters with `--exclude-front-matter`, force-rechunk, and inspect `chunk.json` to prove excluded chapter IDs have no chunks. Restore the included plan and chunks afterward so the retained demo represents default behavior.

- [ ] **Step 5: Refresh codebase memory and commit any verification fixes**

Run:

```bash
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py index .
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py stats
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py memory update .
```

Expected: branch memory current at the final implementation SHA.

---

### Task 7: Pull request handoff

**Files:**
- No source changes expected.

- [ ] **Step 1: Audit requirements and repository state**

Map each design requirement to a test, source implementation, documentation, or real artifact. Confirm only `.codebase-graph/` is untracked and no ignored job, book, audio, cover, or credential file is staged.

- [ ] **Step 2: Push and open a detailed PR**

Push `codex-chaptered-m4b` and open a pull request against `main` describing architecture, migration, Apple/player guidance, all automated checks, real ten-page M4B evidence, front-matter exclusion evidence, and safety/cost controls.

- [ ] **Step 3: Verify PR metadata**

Confirm the PR is open, mergeable, based on `main`, and contains all branch commits.
