# Audiobook Cleanup and Finalization Design

## Goal

Complete the job pipeline between PDF review and a finished audiobook. The CLI will use Codex to repair extraction damage, improve review findings, validate text for speech, concatenate MP3 segments, remove the obsolete repository credential workspace, and keep `TODO.md` accurate.

The finished workflow is:

```text
init -> extract -> sanitize -> review -> clean --mode codex
     -> chunk -> synthesize -> finalize
```

## Scope

This design implements six gaps:

1. Codex-assisted cleanup.
2. More accurate review detectors.
3. TTS-sensitive character validation.
4. Final MP3 assembly.
5. Removal of the repository-local `secrets/` workspace convention.
6. An accurate project roadmap in `TODO.md`.

MLX cleanup, A2A wrappers, additional speech providers, and a command that runs the entire pipeline remain later projects.

## Job Artifacts

Cleanup and finalization add these files:

```text
jobs/<book>/
  text/
    sanitized.txt
    cleaned.txt
  cleanup/
    sections.json
    input/001.json
    output/001.json
  reports/
    review.json
    cleanup.json
    cleanup.md
    tts-validation.json
    finalize.json
  audio/
    001.mp3
    002.mp3
    final.mp3
```

The manifest records `clean`, `tts_validation`, and `finalize` step state. Reports own detailed evidence.

## Review Detectors

`review` will distinguish readable Unicode from extraction damage. Curly quotation marks, curly apostrophes, en/em dashes, ellipses, accented letters, and common mathematical symbols will not produce a generic non-ASCII finding.

The review report will retain current findings and add:

- `repeated_page_furniture`: repeated short lines in similar page positions, including headers and footers.
- `watermark`: phrases such as `Prepared exclusively for ...` and common scan watermarks.
- `ocr_garbage`: symbol-heavy or replacement-character-heavy text that is unlikely to be prose or source code.
- `orphan_line`: short prose fragments surrounded by normal paragraphs.
- `irregular_spacing`: letter-spaced words, collapsed page references, and repeated internal spaces.
- `odd_unicode`: replacement characters, private-use characters, unassigned characters, and unsafe formatting characters.
- `tts_sensitive_character`: literal `<`, `>`, or `&` that deserves review before a future SSML mode.

Review remains read-only. Each issue includes line ranges, severity, an explanation, and a short excerpt.

## Codex Cleanup

### Command

```bash
pdftoaudio clean <book> --mode codex
```

Options:

- `--force`: replace existing cleanup sections and cleaned output.
- `--resume`: reuse valid section outputs and continue incomplete work. This is the default when cleanup metadata exists.
- `--section <number>`: process one section for testing or review.
- `--max-chars <number>`: set the approximate section size; default `12000` characters.
- `--codex-command <path>`: override the local `codex` executable for tests or unusual installations.

The command requires `text/sanitized.txt` and `reports/review.json`. It refuses to overwrite an unrelated cleanup run without `--force`.

### Stable Sections

The cleanup planner splits sanitized text at chapter, heading, and paragraph boundaries. Each section has:

- a sequential ID;
- source start and end lines;
- a SHA-256 digest of the source text;
- review issues that overlap the section;
- short read-only excerpts from the preceding and following sections for continuity.

Context excerpts do not appear in the requested output. This prevents duplicated prose when sections are assembled.

`cleanup/sections.json` records the source digest and ordered section list. A changed `sanitized.txt` invalidates the run.

### Deterministic Preparation

Before Codex sees a section, deterministic rules:

- remove page-number lines identified by review;
- remove confirmed repeated headers, footers, and watermarks;
- join ordinary PDF line wrapping inside paragraphs;
- repair clear hyphenated line breaks such as `photo-\ncopying`;
- normalize nonbreaking spaces, soft hyphens, and unsafe control characters;
- retain readable punctuation and Unicode.

Each automatic change records its source lines and rule code.

### Codex Contract

The default runner invokes the installed `codex exec` command once per section. Tests inject a fake runner and never call an external model.

Codex receives the prepared section, continuity excerpts, overlapping review issues, and these rules:

- preserve meaning, sequence, chapter structure, examples, and attribution;
- do not summarize ordinary prose;
- repair extraction artifacts and broken sentences;
- remove page furniture and watermarks;
- convert source-code listings and dense tables into concise spoken explanations that preserve technical meaning;
- retain short inline code when a listener needs the exact token or command;
- state uncertainty in the output report instead of inventing text;
- return only the target section, never the continuity excerpts.

Codex returns schema-validated JSON:

```json
{
  "section_id": 1,
  "cleaned_text": "...",
  "changes": [
    {
      "kind": "joined_paragraph|repaired_word|removed_furniture|spoken_code|spoken_table|other",
      "source_lines": [10, 12],
      "summary": "...",
      "risk": "low|medium|high"
    }
  ],
  "unresolved": [
    {
      "source_lines": [20, 21],
      "question": "..."
    }
  ]
}
```

### Validation and Assembly

The cleanup validator requires:

- matching section IDs and source digests;
- every planned section exactly once and in order;
- nonempty output;
- valid UTF-8 without unsafe controls;
- output length between 65% and 125% of prepared input unless reported code/table conversions explain the difference;
- every medium/high-risk deletion or conversion in the change log;
- no unresolved high-severity review issue without an `unresolved` entry;
- no sentence at or above the configured TTS safety limit.

Validation failure preserves section outputs for review but does not write `text/cleaned.txt` or mark cleanup successful.

Successful assembly writes:

- `text/cleaned.txt` in section order;
- `reports/cleanup.json` with metrics, changes, unresolved questions, and section digests;
- `reports/cleanup.md` as a human-readable audit summary.

The CLI updates the manifest and prints `pdftoaudio chunk <book>` as the next command.

## TTS Validation

`validate_tts_text` checks cleaned text and returns structured findings for:

- unsafe control and formatting characters;
- Unicode replacement or private-use characters;
- literal `<`, `>`, and `&`;
- empty input;
- sentences at or above 500 characters.

The current Google integration uses `SynthesisInput(text=...)`, not SSML. The validator will not XML-escape or replace ordinary `<`, `>`, and `&` characters. It reports them for review. Unsafe controls, replacement characters, empty input, and overlong sentences block synthesis. Literal SSML-sensitive punctuation alone produces warnings.

`clean` writes `reports/tts-validation.json`. `synthesize` reruns the validator against every chunk so manually edited chunks cannot bypass safety checks.

## Final Audio

### Command

```bash
pdftoaudio finalize <book>
pdftoaudio stitch <book>
```

`stitch` is an alias for `finalize`. Both commands accept `--force`.

Finalization reads `reports/synthesize.json` as the expected segment order. It verifies:

- every nonempty source chunk has a corresponding MP3;
- MP3 filenames match the ordered chunk stems;
- no expected segment is missing, duplicated, or empty;
- `ffmpeg` and `ffprobe` are available.

The command writes an FFmpeg concat list in the job reports directory, creates a temporary MP3, verifies the result with `ffprobe`, and atomically renames it to `audio/final.mp3`. It records segment count, byte size, duration, command version, input paths, and output path in `reports/finalize.json`.

`status` includes the final MP3 and finalize report. After synthesis it recommends `pdftoaudio finalize <book>`. A finalized job has no next command.

## External Credentials and Workspace

`pdftoaudio workspace --fix` will create only `books/` and `jobs/`. Help text and tests will stop advertising a repository-local `secrets/` directory.

The `.gitignore` entry for `secrets/*` remains as a defense for legacy users. Runtime documentation points only to `$HOME/.keys/googletexttospeech/gen-lang-client.json` or another path outside a repository.

## Roadmap

`TODO.md` will become a checklist that records completed job stages and names remaining projects. After this implementation it will mark cleanup, review refinement, TTS validation, finalization, and external credential migration complete. It will retain MLX evaluation, additional speech providers, a chained `run` command, and legacy workflow retirement as future work.

## Error Handling and Resume Behavior

Commands use existing atomic-write helpers and manifest error state.

- `clean` records missing inputs, Codex command failures, schema errors, stale sections, and validation failures.
- A rerun reuses output only when the section ID and source digest match.
- `finalize` leaves an existing final MP3 untouched unless `--force` is present.
- Finalization failure leaves the temporary output out of `audio/final.mp3`.
- No command prints credential contents or copies credentials into the job.

## Tests

Unit tests will cover:

- section boundaries, digests, and overlap issue selection;
- deterministic page furniture, wrapping, and hyphen repair;
- fake Codex JSON validation, resume, stale input, loss thresholds, and ordered assembly;
- refined review detectors and readable Unicode exclusions;
- TTS warnings versus blocking findings;
- synthesis preflight failures;
- finalize ordering, missing/duplicate/empty MP3s, atomic output, and report metrics with fake subprocesses;
- workspace directories and credential documentation;
- status transitions through cleanup and finalization.

CLI tests will use fake Codex and FFmpeg runners. The full suite will not call Codex, Google, or FFmpeg unless a test injects a local fake.

Real-book verification will run review against *The Pragmatic Programmer*, clean selected representative sections, inspect their audit reports, chunk the validated sample, and finalize locally generated smoke-test segments. Full-book Codex cleanup and synthesis require a separate explicit cost approval.
