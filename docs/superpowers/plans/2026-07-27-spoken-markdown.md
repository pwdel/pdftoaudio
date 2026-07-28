# Spoken Markdown Prevention Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `$subagent-driven-development` (recommended, if installed) or `$executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prevent Markdown backticks introduced during cleanup from being pronounced as “backquote” in future audiobooks.

**Architecture:** Prevent Markdown at generation time, normalize safe paired inline-code delimiters at the cleanup boundary, and block unsafe residual delimiters before any paid synthesis request. Preserve the text enclosed by paired backticks.

**Tech Stack:** Python 3.14, uv, existing cleanup and TTS validation pipeline.

## Global Constraints

- Never alter apostrophes or typographic quotation marks.
- Preserve the token enclosed by paired ASCII backticks.
- No invalid text may reach the Google API.
- Existing cleaned jobs remain reproducible; remediation is explicit.

---

### Task 1: Capture the regression

**Files:**
- Modify: `tests/test_cleanup.py`
- Modify: `tests/test_tts_validation.py`
- Test: `tests/test_synthesize.py`

- [ ] Add failing tests proving paired backticks are removed while enclosed tokens remain.
- [ ] Add failing tests proving unpaired and fenced backticks block synthesis.
- [ ] Add a provider-spy test proving invalid Markdown triggers no API call.
- [ ] Run the focused tests and record the expected failures.
- [ ] Commit with `test: reproduce spoken backquote regression`.

### Task 2: Prevent and normalize Markdown

**Files:**
- Modify: `app/pdftoaudio_core/cleanup.py`
- Modify: `app/pdftoaudio_core/tts_validation.py`

- [ ] Update the cleanup contract to prohibit Markdown delimiters and request audiobook-ready plain text.
- [ ] Add a deterministic function that converts paired inline backticks to their enclosed text.
- [ ] Report normalization counts in cleanup output.
- [ ] Treat remaining ASCII backticks as blocking TTS findings.
- [ ] Run `uv run pytest tests/test_cleanup.py tests/test_tts_validation.py tests/test_synthesize.py -v`.
- [ ] Commit with `fix: prevent spoken Markdown delimiters`.

### Task 3: Add remediation and documentation

**Files:**
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `README.md`
- Test: `tests/test_cli.py`

- [ ] Add a dry-run validation/remediation path for already-cleaned jobs.
- [ ] Require explicit force/confirmation before rewriting derived cleaned text and chunks.
- [ ] Document that affected audio must be resynthesized and that Google may bill those requests again.
- [ ] Run `uv run pytest`.
- [ ] Commit with `docs: explain spoken Markdown remediation`.

### Investigation Evidence

- The recent source and sanitized text contain zero ASCII backticks.
- Cleanup input JSON contains zero ASCII backticks.
- Cleanup output JSON contains 1,162 ASCII backticks.
- The assembled cleaned manuscript contains 976 ASCII backticks.
- Current plain-text synthesis forwards those characters directly to Google.
