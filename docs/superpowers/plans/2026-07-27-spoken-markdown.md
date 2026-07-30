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

- [x] Add failing tests proving paired backticks are removed while enclosed tokens remain.
- [x] Add failing tests proving unpaired and fenced backticks block synthesis.
- [x] Add a provider-spy test proving invalid Markdown triggers no API call.
- [x] Run the focused tests and record the expected failures.
- [x] Capture the red-green cycle in this branch's implementation history.

### Task 2: Prevent and normalize Markdown

**Files:**
- Modify: `app/pdftoaudio_core/cleanup.py`
- Modify: `app/pdftoaudio_core/tts_validation.py`

- [x] Update the cleanup contract to prohibit Markdown delimiters and request audiobook-ready plain text.
- [x] Add a deterministic function that converts paired inline backticks to their enclosed text.
- [x] Report normalization counts in cleanup output.
- [x] Treat remaining ASCII backticks as blocking TTS findings.
- [x] Run `uv run python -m unittest tests.test_cleanup tests.test_tts_validation tests.test_synthesize -v`.
- [x] Include the implementation in the completed feature commit.

### Task 3: Add remediation and documentation

**Files:**
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `README.md`
- Test: `tests/test_cli.py`

- [x] Add a dry-run validation/remediation path for already-cleaned jobs.
- [x] Require explicit `--apply --force` before rewriting derived cleaned text and chunks.
- [x] Document that affected audio must be resynthesized and that Google may bill those requests again.
- [x] Run `uv run python -m unittest discover -s tests -v`.
- [x] Include documentation in the completed feature commit.

### Investigation Evidence

- The recent source and sanitized text contain zero ASCII backticks.
- Cleanup input JSON contains zero ASCII backticks.
- Cleanup output JSON contains 1,162 ASCII backticks.
- The assembled cleaned manuscript contains 976 ASCII backticks.
- Current plain-text synthesis forwards those characters directly to Google.
