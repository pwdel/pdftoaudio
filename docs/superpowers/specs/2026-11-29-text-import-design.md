# Text import

Add `pdftoaudio import-text <book> <file.txt>` for narration-ready UTF-8 text.
The command preserves the original bytes at `source/original.txt`, decodes with
UTF-8 BOM support, and writes `text/cleaned.txt` for the existing chapters,
chunk, synthesize, and finalize commands. No PDF, AI cleanup, or network call
is required during import. Existing TTS validation still runs before synthesis.

The manifest records `source_kind: text`, `source_text: source/original.txt`,
and a null `source_pdf`. Status skips PDF-specific steps for imported jobs and
reports the next audiobook step. If working text is missing, status reports
the error and identifies the preserved source for manual UTF-8 recovery.

Import rejects missing files, directories, invalid UTF-8, whitespace-only text,
invalid book names, and any existing job directory before writing job files.
There is no force option: use a new book name to avoid stale chunks or audio.
PDF initialization also refuses an imported-text job, even with `--force`.

Release as v0.3.0, synchronizing project, runtime, and lockfile versions. Verify
the full test suite and an offline text-to-MP3/M4B smoke test before merging
the feature PR to main, tagging, and publishing GitHub release notes.
