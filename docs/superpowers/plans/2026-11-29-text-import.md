# Text Import Implementation Plan

> Execute inline with the test-first and verification skills. The user has authorized implementation, merge, and release.

**Goal:** Import narration-ready text into the existing audiobook pipeline.

**Architecture:** Add import setup in jobs.py, expose it through cli.py, and
make status source-aware. Reuse all downstream commands and dependencies.

**Tech Stack:** Python, unittest, uv, FFmpeg, Git, GitHub CLI.

## Constraints

- Preserve source text and reject existing jobs; import never contacts Google.
- Preserve the PDF workflow and existing pre-synthesis validation.
- Release version 0.3.0; annotated tag v0.3.0; normal published release.
- Exclude local books, credentials, audio, and .codebase-graph from commits.

## Steps

- [x] Add CLI integration tests for import, source-aware status, chapter/chunk/synthesis progression, invalid input, and overwrite protection in tests/test_import_text.py. Run `.venv/bin/python -m unittest tests.test_import_text` and confirm failure because import-text is missing.
- [x] Implement import_text_job(project_root: Path, book: str, source_text: Path) in app/pdftoaudio_core/jobs.py; wire import-text in cli.py. Update status and protect text jobs from PDF initialization. Run the targeted tests until green.
- [x] Document the text-only workflow in README.md and update all three active version declarations to 0.3.0. Run the full unittest suite, uv lock/dependency checks, diff checks, and an offline CLI-to-FFmpeg smoke test using synthetic fixture audio.
- [ ] Request a read-only code review, address findings, then commit and push the feature branch. Open and merge a PR; update local main. Create and push the annotated v0.3.0 tag, publish release notes, and verify the remote main/tag/release commit identities.
