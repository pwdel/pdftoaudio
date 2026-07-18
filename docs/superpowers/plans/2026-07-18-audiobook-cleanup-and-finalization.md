# Audiobook Cleanup and Finalization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `$subagent-driven-development` (recommended, if installed) or `$executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the PDF-to-audiobook workflow with Codex cleanup, accurate review findings, TTS validation, FFmpeg finalization, external-only credentials, and an accurate roadmap.

**Architecture:** Keep each stage filesystem-driven and resumable. `review.py` identifies suspicious source spans, `cleanup.py` plans and validates Codex section work, `tts_validation.py` protects synthesis, and `finalize.py` validates and joins ordered MP3 segments. `cli.py` wires these focused modules into the existing job state machine.

**Tech Stack:** Python 3.14, uv, unittest, local `codex exec`, Google Cloud Text-to-Speech, FFmpeg/ffprobe, JSON reports

## Global Constraints

- Preserve prose meaning, sequence, chapter structure, examples, and attribution.
- Do not summarize ordinary prose.
- Convert source-code listings and dense tables into concise spoken explanations that preserve technical meaning.
- Keep credentials outside repositories under `$HOME/.keys/`.
- Never call Codex, Google, or FFmpeg from unit tests; inject fakes.
- Use atomic writes for final job artifacts.
- Keep full-book Codex cleanup and synthesis behind separate cost approval.
- Support resumable cleanup with section IDs and SHA-256 source digests.
- Treat `<`, `>`, and `&` as warnings while Google uses plain-text synthesis.

---

### Task 1: Extend job paths, state, and external-only workspace

**Files:**
- Modify: `app/pdftoaudio_core/jobs.py`
- Modify: `app/pdftoaudio_core/workspace.py`
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `tests/test_jobs.py`
- Modify: `tests/test_workspace.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Produces: `JobPaths.cleanup_dir`, `cleanup_sections`, `cleanup_report`, `cleanup_markdown`, `tts_validation_report`, `finalize_report`, and `final_audio`
- Produces: status order `review -> clean -> chunk -> synthesize -> finalize -> complete`

- [ ] **Step 1: Add failing job-state tests**

Add tests that assert the new paths and transitions:

```python
def test_resolve_job_includes_cleanup_and_finalize_paths(self):
    paths = resolve_job(self.project_root, "my-book")
    self.assertEqual(paths.cleanup_dir, self.project_root / "jobs/my-book/cleanup")
    self.assertEqual(paths.cleanup_sections, paths.cleanup_dir / "sections.json")
    self.assertEqual(paths.cleanup_report, paths.reports_dir / "cleanup.json")
    self.assertEqual(paths.cleanup_markdown, paths.reports_dir / "cleanup.md")
    self.assertEqual(paths.tts_validation_report, paths.reports_dir / "tts-validation.json")
    self.assertEqual(paths.finalize_report, paths.reports_dir / "finalize.json")
    self.assertEqual(paths.final_audio, paths.audio_dir / "final.mp3")

def test_status_suggests_finalize_after_synthesis(self):
    self.paths.cleaned_text.write_text("Clean text\n", encoding="utf-8")
    self.paths.chunk_report.write_text("{}\n", encoding="utf-8")
    self.paths.synthesize_report.write_text("{}\n", encoding="utf-8")
    self.assertEqual(next_command(self.paths), "pdftoaudio finalize my-book")
```

Run: `uv run python -m unittest tests.test_jobs -v`

Expected: FAIL because the paths and finalization transition do not exist.

- [ ] **Step 2: Extend `JobPaths` and status**

Add these fields and resolve them in `resolve_job`:

```python
cleanup_dir: Path
cleanup_sections: Path
cleanup_report: Path
cleanup_markdown: Path
tts_validation_report: Path
finalize_report: Path
final_audio: Path
```

Create `cleanup_dir` in `ensure_job_dirs`. Add cleanup, validation, and finalization artifacts to `STATUS_FILES`. Change the end of `next_command` to:

```python
if not paths.synthesize_report.exists():
    return f"pdftoaudio synthesize {paths.book} --provider google"
if not paths.finalize_report.exists() or not paths.final_audio.exists():
    return f"pdftoaudio finalize {paths.book}"
return None
```

- [ ] **Step 3: Remove `secrets/` from active workspace behavior**

Change `WORKSPACE_DIRECTORIES` to contain only:

```python
WORKSPACE_DIRECTORIES = (
    ("books", "source PDFs before init, for example books/my-book.pdf"),
    ("jobs", "generated per-book job files; do not commit"),
)
```

Update workspace and CLI tests to expect only `books/` and `jobs/`. Change CLI workspace descriptions from “local secrets” to “external credentials under $HOME/.keys”. Retain `secrets/*` in `.gitignore` as legacy defense.

- [ ] **Step 4: Run focused tests and commit**

Run:

```bash
uv run python -m unittest tests.test_jobs tests.test_workspace tests.test_cli -v
git diff --check
```

Expected: PASS.

Commit:

```bash
git add app/pdftoaudio_core/jobs.py app/pdftoaudio_core/workspace.py app/pdftoaudio_core/cli.py tests/test_jobs.py tests/test_workspace.py tests/test_cli.py
git commit -m "Extend job state through finalization"
```

---

### Task 2: Refine review detectors

**Files:**
- Modify: `app/pdftoaudio_core/review.py`
- Modify: `tests/test_review.py`

**Interfaces:**
- Consumes: sanitized UTF-8 text
- Produces: existing review schema with new codes `repeated_page_furniture`, `watermark`, `ocr_garbage`, `orphan_line`, `irregular_spacing`, `odd_unicode`, and `tts_sensitive_character`

- [ ] **Step 1: Add failing detector tests**

Add fixtures that prove readable Unicode stays clean and extraction damage is found:

```python
def test_review_accepts_readable_unicode_punctuation(self):
    report = review_text("“It’s useful—really useful…” Café.\n", "book")
    self.assertNotIn("odd_unicode", {item["code"] for item in report["issues"]})

def test_review_flags_watermark_spacing_and_tts_sensitive_text(self):
    text = "Prepared exclusively for Zach\np a g e 2 6\nUse A & B < C.\n"
    codes = {item["code"] for item in review_text(text, "book")["issues"]}
    self.assertTrue({"watermark", "irregular_spacing", "tts_sensitive_character"} <= codes)

def test_review_flags_repeated_short_page_furniture(self):
    text = "Chapter One\nBody A.\nHeader Title\n\nChapter Two\nBody B.\nHeader Title\n"
    issues = review_text(text, "book")["issues"]
    self.assertTrue(any(item["code"] == "repeated_page_furniture" for item in issues))
```

Run: `uv run python -m unittest tests.test_review -v`

Expected: FAIL on missing codes and the generic non-ASCII behavior.

- [ ] **Step 2: Implement detector helpers**

Add focused helpers:

```python
WATERMARK_RE = re.compile(r"prepared\s+exclusively\s+for|digitized\s+by|scan(?:ned)?\s+by", re.I)
LETTER_SPACING_RE = re.compile(r"(?:\b[A-Za-z]\s+){3,}[A-Za-z]\b")
SAFE_FORMAT_CHARACTERS = {"\u200c", "\u200d"}

def is_odd_unicode(character: str) -> bool:
    category = unicodedata.category(character)
    return character == "\ufffd" or category in {"Co", "Cn"} or (
        category == "Cf" and character not in SAFE_FORMAT_CHARACTERS
    )
```

Use normalized repeated short-line counts for page furniture, line-level ratios for OCR garbage, surrounding line lengths for orphan lines, and literal character checks for `<>&`. Remove the broad `non_ascii_character` detector.

- [ ] **Step 3: Run tests and commit**

Run: `uv run python -m unittest tests.test_review -v`

Expected: PASS.

Commit:

```bash
git add app/pdftoaudio_core/review.py tests/test_review.py
git commit -m "Refine PDF text review findings"
```

---

### Task 3: Add TTS text validation and synthesis preflight

**Files:**
- Create: `app/pdftoaudio_core/tts_validation.py`
- Create: `tests/test_tts_validation.py`
- Modify: `app/pdftoaudio_core/synthesize.py`
- Modify: `tests/test_synthesize.py`

**Interfaces:**
- Produces: `validate_tts_text(text: str, source: str) -> dict[str, Any]`
- Produces: `blocking_findings(report: dict[str, Any]) -> list[dict[str, Any]]`
- Consumes: each chunk before Google synthesis

- [ ] **Step 1: Add failing validation tests**

```python
def test_ssml_sensitive_characters_warn_without_blocking(self):
    report = validate_tts_text("A & B < C > D.", "chunks/001.txt")
    self.assertEqual({item["code"] for item in report["warnings"]}, {"tts_sensitive_character"})
    self.assertEqual(blocking_findings(report), [])

def test_controls_replacement_and_long_sentences_block(self):
    text = "bad\x01 replacement \ufffd " + ("word " * 120) + "."
    codes = {item["code"] for item in blocking_findings(validate_tts_text(text, "x"))}
    self.assertEqual(codes, {"unsafe_control", "replacement_character", "long_sentence"})
```

Run: `uv run python -m unittest tests.test_tts_validation -v`

Expected: FAIL because the module does not exist.

- [ ] **Step 2: Implement the validator**

Return a versioned report with `source`, `characters`, `bytes`, `warnings`, and `blocking`. Use the existing sentence logic from `review.py` with a 500-character threshold. Include line numbers and excerpts in every finding.

- [ ] **Step 3: Enforce validation in synthesis**

In `synthesize_job`, validate each nonempty chunk before calling the provider. Aggregate validation results and write `paths.tts_validation_report`. If any chunk has blocking findings, update the `synthesize` manifest step to `error` and raise:

```python
ValueError(
    f"TTS validation failed for {len(blocked_chunks)} chunk(s); "
    f"see {paths.tts_validation_report}"
)
```

Add a fake-synthesizer test proving the function is not called when validation blocks.

- [ ] **Step 4: Run tests and commit**

Run:

```bash
uv run python -m unittest tests.test_tts_validation tests.test_synthesize -v
```

Expected: PASS.

Commit:

```bash
git add app/pdftoaudio_core/tts_validation.py app/pdftoaudio_core/synthesize.py tests/test_tts_validation.py tests/test_synthesize.py
git commit -m "Validate text before speech synthesis"
```

---

### Task 4: Plan deterministic cleanup sections

**Files:**
- Create: `app/pdftoaudio_core/cleanup.py`
- Create: `tests/test_cleanup.py`

**Interfaces:**
- Produces: `plan_sections(text: str, issues: list[dict[str, Any]], max_chars: int = 12000) -> list[dict[str, Any]]`
- Produces: `prepare_section(section: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]`
- Produces: `source_digest(text: str) -> str`

- [ ] **Step 1: Add failing planning and deterministic-cleanup tests**

```python
def test_plan_sections_preserves_text_order_and_digest(self):
    text = "Chapter One\n\nFirst paragraph.\n\nChapter Two\n\nSecond paragraph.\n"
    sections = plan_sections(text, [], max_chars=45)
    self.assertEqual([item["id"] for item in sections], [1, 2])
    self.assertEqual("".join(item["source_text"] for item in sections), text)
    self.assertTrue(all(len(item["source_sha256"]) == 64 for item in sections))

def test_prepare_section_repairs_pdf_wrapping_and_reviewed_furniture(self):
    section = {
        "id": 1,
        "source_start_line": 1,
        "source_text": "Header\nA photo-\ncopying example wraps\nacross lines.\n",
        "issues": [
            {"code": "repeated_page_furniture", "line_start": 1, "line_end": 1}
        ],
    }
    prepared, changes = prepare_section(section)
    self.assertEqual(prepared, "A photocopying example wraps across lines.\n")
    self.assertEqual({item["kind"] for item in changes}, {"removed_furniture", "repaired_word", "joined_paragraph"})
```

Run: `uv run python -m unittest tests.test_cleanup -v`

Expected: FAIL because cleanup functions do not exist.

- [ ] **Step 2: Implement stable paragraph-based sections**

Split with `re.finditer(r".*?(?:\n\s*\n|\Z)", text, re.S)`, group complete blocks up to `max_chars`, and hard-split only a single oversized block. Record source offsets, line ranges, SHA-256, overlapping issues, and 300-character previous/next context excerpts.

- [ ] **Step 3: Implement deterministic preparation**

Remove only lines covered by `likely_page_number`, `repeated_page_furniture`, or `watermark`. Join `([A-Za-z]{2,})-\n([a-z]{2,})` without the hyphen. Join single newlines inside prose blocks with spaces while preserving blank paragraphs, headings, and code-like lines. Return every edit with kind, source lines, summary, and low risk.

- [ ] **Step 4: Run tests and commit**

Run: `uv run python -m unittest tests.test_cleanup -v`

Expected: PASS.

Commit:

```bash
git add app/pdftoaudio_core/cleanup.py tests/test_cleanup.py
git commit -m "Plan deterministic audiobook cleanup sections"
```

---

### Task 5: Run Codex cleanup, validate outputs, and assemble the book

**Files:**
- Modify: `app/pdftoaudio_core/cleanup.py`
- Modify: `tests/test_cleanup.py`
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Produces: `CodexRunner = Callable[[dict[str, Any], Path], dict[str, Any]]`
- Produces: `run_codex_section(payload: dict[str, Any], schema_path: Path, output_path: Path, project_root: Path, command: str = "codex") -> dict[str, Any]`
- Produces: `clean_job(paths: JobPaths, mode: str = "codex", force: bool = False, section_id: int | None = None, max_chars: int = 12000, runner: CodexRunner | None = None) -> dict[str, Any]`

- [ ] **Step 1: Add failing fake-runner, resume, and validation tests**

```python
def echo_runner(payload, schema_path):
    return {
        "section_id": payload["section_id"],
        "source_sha256": payload["source_sha256"],
        "cleaned_text": payload["prepared_text"],
        "changes": payload["deterministic_changes"],
        "unresolved": [],
    }

def test_clean_job_assembles_sections_and_reports(self):
    report = clean_job(self.paths, runner=echo_runner, max_chars=40)
    self.assertTrue(self.paths.cleaned_text.exists())
    self.assertTrue(self.paths.cleanup_report.exists())
    self.assertTrue(self.paths.cleanup_markdown.exists())
    self.assertEqual(report["status"], "ok")

def test_clean_job_reuses_digest_matching_outputs(self):
    calls = []
    runner = lambda payload, schema: calls.append(payload["section_id"]) or echo_runner(payload, schema)
    clean_job(self.paths, runner=runner, max_chars=40)
    clean_job(self.paths, runner=runner, max_chars=40)
    self.assertEqual(calls, [1, 2])
```

Add tests for stale sanitized text, wrong section IDs, missing sections, empty output, unexplained output below 65%, unresolved high-severity issues, and `--section` not assembling an incomplete book.

Run: `uv run python -m unittest tests.test_cleanup -v`

Expected: FAIL on missing orchestration.

- [ ] **Step 2: Implement the Codex schema and prompt**

Write `cleanup/codex-output.schema.json` with required fields `section_id`, `source_sha256`, `cleaned_text`, `changes`, and `unresolved`. Build a prompt that includes the exact contract from the approved spec and JSON payload containing prepared text, continuity excerpts, issues, and deterministic changes.

- [ ] **Step 3: Implement the local Codex runner**

Invoke:

```python
args = [
    command,
    "exec",
    "--ephemeral",
    "--sandbox", "read-only",
    "--color", "never",
    "--output-schema", str(schema_path),
    "--output-last-message", str(output_path),
    "-",
]
completed = subprocess.run(
    args,
    input=prompt,
    text=True,
    capture_output=True,
    cwd=project_root,
    check=False,
)
```

Raise `RuntimeError` with stderr when the exit code is nonzero. Parse only the schema-constrained output file; do not parse event logs.

- [ ] **Step 4: Implement resume and assembly validation**

Store inputs under `cleanup/input/NNN.json` and outputs under `cleanup/output/NNN.json`. Reuse an output only when its section ID and source digest match. Validate length ratio, reported risky conversions, issue disposition, UTF-8 text, and TTS blockers. Assemble only when every planned section passes.

Write `cleanup.json`, `cleanup.md`, `tts-validation.json`, and `cleaned.txt` atomically. Update manifest settings with `cleanup_mode="codex"` and the `clean` step with status `ok`.

- [ ] **Step 5: Wire the CLI**

Add parser options from the spec and call `clean_job`. Print section counts, reused counts, unresolved count, report paths, and `next: pdftoaudio chunk <book>`.

Catch `RuntimeError` in the CLI error tuple so Codex failures return exit code 1.

- [ ] **Step 6: Run tests and commit**

Run:

```bash
uv run python -m unittest tests.test_cleanup tests.test_cli -v
```

Expected: PASS without calling Codex.

Commit:

```bash
git add app/pdftoaudio_core/cleanup.py app/pdftoaudio_core/cli.py tests/test_cleanup.py tests/test_cli.py
git commit -m "Add resumable Codex audiobook cleanup"
```

---

### Task 6: Finalize ordered MP3 segments with FFmpeg

**Files:**
- Create: `app/pdftoaudio_core/finalize.py`
- Create: `tests/test_finalize.py`
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Produces: `CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]`
- Produces: `finalize_job(paths: JobPaths, force: bool = False, runner: CommandRunner | None = None) -> dict[str, Any]`
- Consumes: `reports/synthesize.json` and expected `audio/NNN.mp3` files

- [ ] **Step 1: Add failing finalization tests**

```python
def fake_runner(command):
    if command[0] == "ffmpeg":
        Path(command[-1]).write_bytes(b"ID3-final")
        return subprocess.CompletedProcess(command, 0, "", "")
    return subprocess.CompletedProcess(command, 0, '{"format":{"duration":"3.5","size":"9"}}', "")

def test_finalize_writes_verified_final_audio_and_report(self):
    report = finalize_job(self.paths, runner=fake_runner)
    self.assertEqual(self.paths.final_audio.read_bytes(), b"ID3-final")
    self.assertEqual(report["segments"], 2)
    self.assertEqual(report["duration_seconds"], 3.5)
```

Add missing report, missing/duplicate/empty MP3, overwrite, failed FFmpeg, and failed ffprobe tests.

Run: `uv run python -m unittest tests.test_finalize -v`

Expected: FAIL because the module does not exist.

- [ ] **Step 2: Implement ordered input validation and atomic finalization**

Read the synthesis report `chunks` in order. Include entries with status `created` or `skipped` and an existing nonempty audio path. Reject missing, duplicate, or empty files. Escape concat-list paths by replacing `'` with `'\\''`.

Run FFmpeg with:

```python
[
    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
    "-f", "concat", "-safe", "0", "-i", str(concat_path),
    "-c", "copy", str(tmp_output),
]
```

Run ffprobe with JSON output, validate positive duration and size, then rename the temporary file to `audio/final.mp3`. Write `finalize.json` and update the manifest.

- [ ] **Step 3: Wire `finalize` and `stitch` CLI aliases**

Create both subparsers with identical `book` and `--force` arguments. Route both names to `finalize_job`. Print output, segment count, duration, report, and completion.

- [ ] **Step 4: Run tests and commit**

Run:

```bash
uv run python -m unittest tests.test_finalize tests.test_cli tests.test_jobs -v
```

Expected: PASS.

Commit:

```bash
git add app/pdftoaudio_core/finalize.py app/pdftoaudio_core/cli.py tests/test_finalize.py tests/test_cli.py tests/test_jobs.py
git commit -m "Finalize audiobook segments with FFmpeg"
```

---

### Task 7: Update documentation and roadmap

**Files:**
- Modify: `README.md`
- Modify: `REQUIREMENTS.md`
- Modify: `TODO.md`

**Interfaces:**
- Documents: external credential path, cleanup/resume, validation, finalize/stitch, audit reports, and future work

- [ ] **Step 1: Replace `TODO.md` with an accurate checklist**

Use:

```markdown
# Roadmap

## Completed

- [x] Job-based init, extract, sanitize, and review workflow
- [x] Refined PDF extraction-damage detectors
- [x] Resumable Codex-assisted cleanup with audit reports
- [x] TTS-sensitive character and sentence validation
- [x] UTF-8 byte-safe chunking
- [x] Resumable Google TTS synthesis
- [x] FFmpeg finalization with `finalize` and `stitch`
- [x] External-only credentials under `$HOME/.keys`
- [x] uv-managed Python environment

## Future

- [ ] Benchmark MLX cleanup against Codex on fixed text slices
- [ ] Add optional AWS Polly and local TTS providers
- [ ] Add a `run` command after individual stage behavior stabilizes
- [ ] Retire the legacy Docker and shell-script workflow
- [ ] Evaluate an A2A cleanup adapter only if the filesystem contract becomes limiting
```

- [ ] **Step 2: Document the completed workflow**

Add `clean`, `finalize`, and `stitch` examples to README. Document cleanup files, resume behavior, code/table narration, validation warnings/blockers, and `audio/final.mp3`. Remove active repository-local secrets guidance.

Update REQUIREMENTS with installed `codex`, FFmpeg/ffprobe, external credentials, and a warning that Codex/Google calls can incur usage costs.

- [ ] **Step 3: Verify docs and commit**

Run:

```bash
rg -n 'clean|finalize|stitch|HOME/.keys|Codex|ffmpeg' README.md REQUIREMENTS.md TODO.md
rg -n 'secrets/key.json|workspace.*secrets|local secrets' README.md REQUIREMENTS.md app tests || true
git diff --check
```

Expected: completed workflow references exist; stale active credential/workspace references do not.

Commit:

```bash
git add README.md REQUIREMENTS.md TODO.md
git commit -m "Document complete audiobook workflow"
```

---

### Task 8: Full verification, real-book sample, graph refresh, and PR

**Files:**
- Generated ignored artifacts: `jobs/the-pragmatic-programmer/cleanup/`, `text/cleaned.txt`, and reports
- Generated ignored artifacts: `jobs/tts-smoke/audio/final.mp3`
- Refresh: `.codebase-graph/graph.sqlite`

**Interfaces:**
- Proves: all six gaps work through unit tests and representative real artifacts

- [ ] **Step 1: Run the complete automated suite**

Run:

```bash
uv lock --check
uv pip check
uv run python -m unittest discover -s tests -v
git diff --check
```

Expected: all checks pass.

- [ ] **Step 2: Re-run review on the real book**

Run:

```bash
uv run ./pdftoaudio review the-pragmatic-programmer --force
```

Verify readable curly punctuation no longer dominates findings and the new artifact codes appear.

- [ ] **Step 3: Run selected Codex cleanup sections**

Run sections containing ordinary prose, hyphen damage, a table, and a code listing:

```bash
uv run ./pdftoaudio clean the-pragmatic-programmer --mode codex --section 1
uv run ./pdftoaudio clean the-pragmatic-programmer --mode codex --section 20
uv run ./pdftoaudio clean the-pragmatic-programmer --mode codex --section 45
```

Inspect each output JSON for source digest, change records, spoken code/table conversions, and unresolved questions. Do not assemble or synthesize the full book during this task.

- [ ] **Step 4: Verify finalization with smoke MP3 segments**

Use the existing ignored `tts-smoke` job, duplicate its valid short MP3 as a second ordered test segment, create a matching synthesis report, then run:

```bash
uv run ./pdftoaudio finalize tts-smoke --force
ffprobe -v error -show_entries format=duration,size -of json jobs/tts-smoke/audio/final.mp3
```

Expected: `final.mp3` exists, has positive duration and size, and `reports/finalize.json` lists both inputs in order.

- [ ] **Step 5: Refresh graph and persistent memories**

Run:

```bash
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py index .
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py stats
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py memory update .
python3 /Users/patrick/.codex/skills/codebase-graph/scripts/codebase_graph/cli.py memory status .
```

Expected: local graph and branch memory are fresh.

- [ ] **Step 6: Push and create the detailed PR**

Run:

```bash
git push -u origin codex-audiobook-cleanup
gh pr create --base main --head codex-audiobook-cleanup
```

The PR title must name Codex cleanup and FFmpeg finalization. Its body must list all six completed gaps, test counts, selected real-book results, final MP3 verification, credential behavior, and remaining cost-gated work.
