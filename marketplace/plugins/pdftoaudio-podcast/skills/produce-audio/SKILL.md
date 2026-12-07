---
name: produce-audio
description: "Use when rendering, revising, resuming, verifying, or packaging a podcast with the existing pdftoaudio CLI."
---

# Produce audio through pdftoaudio

**All audio creation and regeneration use the user's existing `./pdftoaudio` CLI.** This skill is an editorial/production workflow, not a second speech engine. Do not call a speech SDK/API directly, write a replacement renderer, or concatenate/encode delivery audio outside the CLI. FFprobe and FFmpeg may inspect/decode existing outputs for verification only.

## Locate and prepare

Work from the pdftoaudio checkout containing its executable wrapper, README and `pyproject.toml`, not from an installed plugin cache. Read repository guidance, `README.md`, `REQUIREMENTS.md` and actual CLI help. Use the configured environment, typically `uv run ./pdftoaudio ...`; the examples below use that prefix. If the CLI or a required feature is unavailable, report the specific prerequisite instead of implementing a parallel pipeline.

Confirm the manuscript, source ledger, intended runtime, metadata and single voice. Carry forward the user's voice preference; this project's accepted example used `en-US-Chirp3-HD-Charon`, whereas the CLI may have a different default. A script-only or preview-only request does not authorize paid full synthesis. A request to make the audio normally does; do not ask for the same authorization at each stage. Estimate usage from included text and current provider pricing when available, and disclose assumptions/allowances rather than promise a bill.

Keep credentials outside the repository and use the configured environment or an existing external credentials path. Source text, ledgers and generated episodes belong under ignored `books/` or `jobs/`, never in the plugin package. Inspect existing jobs. **A revised script gets a new job slug** such as `topic-conversational-v2`; retain prior audio. Resume an existing job only after confirming source, chapter plan, chunk text and voice match. Synthesis can skip existing MP3s, so editing text then resuming blindly can deliver stale speech. Never use `--force` to bypass this check.

## Run the CLI stages

The following sequence illustrates the existing text workflow; verify options against the installed help. Substitute a fresh job and prepared UTF-8 manuscript path.

```bash
uv run ./pdftoaudio import-text topic-conversational-v2 books/topic/script.txt
uv run ./pdftoaudio chapters topic-conversational-v2
uv run ./pdftoaudio chunk topic-conversational-v2
uv run ./pdftoaudio synthesize topic-conversational-v2 --provider google --voice en-US-Chirp3-HD-Charon
uv run ./pdftoaudio finalize topic-conversational-v2
uv run ./pdftoaudio status topic-conversational-v2
```

Before synthesis, inspect the actual `book.json`, chapter inclusion/ranges, chunk report, full included text and TTS hazards. Apply the repo's metadata conventions. A new `import-text` job intentionally bypasses PDF cleanup for an already edited script. When starting from a PDF, use the CLI's documented init/extract/sanitize/review/clean stages before editorial work; do not narrate extraction damage or treat a PDF as a request for an unedited full reading.

`synthesize` contacts the provider; import/chapter/chunk stages do not. If a stage fails, report the error and check status before continuing. Address text failures before another request. Resume unchanged completed chunks after a transient provider failure; stop repeated identical failures and identify what needs intervention. New paid requests, network denials and account access remain subject to the host's actual permissions.

## Verify and deliver

Inspect the successful CLI reports and expected ordered segments. Check final MP3 and M4B codecs/duration, chapter count/titles, increasing contiguous timestamps and completion through the file's end. Decode both files to detect corrupt audio:

```bash
ffprobe -v error -show_format -show_streams -show_chapters -of json jobs/topic-conversational-v2/audio/final.m4b
ffmpeg -hide_banner -v error -i jobs/topic-conversational-v2/audio/final.mp3 -f null -
ffmpeg -hide_banner -v error -i jobs/topic-conversational-v2/audio/final.m4b -f null -
```

Measure actual duration and the start of the source-review chapter. If runtime misses an agreed tolerance materially, discuss or edit the manuscript and render a new revision through the CLI; don't silently time-stretch or add filler. Technical checks do not prove speech quality or source truth. Verify a listening sample when an audio-inspection capability exists; otherwise disclose the checks actually run.

Create a clearly named `jobs/<job>/delivery/` containing copies of both outputs, script and source ledger. Verify copy hashes and record a small verification report under the job's `reports/`. Deliver exact duration, chapter/source-review location, file links and an easy way to find the folder. Claim upload/sync only after destination verification. A local file, cloud-storage folder and public link have different access scopes; uploading or public sharing is a separate authorized step. Respect manual handoff and blocked file pickers instead of claiming success or bypassing a denial.
