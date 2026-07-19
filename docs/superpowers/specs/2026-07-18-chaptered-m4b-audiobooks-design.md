# Chaptered M4B Audiobooks Design

## Objective

Extend the released v0.1.0 pipeline so every completed job can retain its universal MP3 and also publish an Apple-friendly, chaptered M4B audiobook. Chapter boundaries originate in cleaned text, survive chunking and synthesis, and become verified timestamps in the final container.

## User Experience

The primary workflow becomes:

```text
extract -> sanitize -> review -> clean -> chapters -> chunk -> synthesize -> finalize
```

`pdftoaudio chapters BOOK` analyzes `text/cleaned.txt` and creates two editable files:

- `jobs/BOOK/book.json`: title, authors, narrator, description, language, genre, and optional external cover path.
- `jobs/BOOK/chapters.json`: ordered chapter records with type, title, source range, inclusion state, and source digest.

Front matter is included by default as separately named chapters. `--exclude-front-matter` marks testimonials, copyright, dedication, contents, preface, acknowledgements, and introduction as excluded. Users may edit `included`, `title`, `type`, and book metadata before chunking. Source offsets and digests are generated data and must not be hand-edited.

`pdftoaudio finalize BOOK` continues to write `audio/final.mp3` and additionally writes `audio/final.m4b`. The M4B is the preferred Apple Books and BookPlayer artifact. MP3 remains the broad-compatibility fallback.

## Chapter Model

`chapters.json` has schema version 1 and contains:

```json
{
  "schema_version": 1,
  "book": "example",
  "source": "text/cleaned.txt",
  "source_sha256": "...",
  "chapters": [
    {
      "id": "001",
      "title": "Praise for the Book",
      "type": "testimonials",
      "included": true,
      "start_character": 0,
      "end_character": 2184,
      "source_sha256": "..."
    }
  ]
}
```

The chapter list must cover the entire cleaned text with contiguous, non-overlapping ranges. Every chapter must contain nonblank text and have a unique stable ID. Validation rejects gaps, overlaps, invalid types, stale digests, empty titles, and edited offsets.

Supported types are `testimonials`, `title`, `copyright`, `dedication`, `contents`, `preface`, `acknowledgements`, `introduction`, `chapter`, `appendix`, and `other`. The first eight plus `introduction` are considered front matter for the exclusion policy.

## Detection

Detection is deterministic and conservative. A heading candidate must be an isolated short line or a Markdown-style heading. High-confidence patterns include:

- praise/testimonial headings such as “What Others Say” and “Praise for”;
- copyright, dedication, contents, preface, foreword, acknowledgements, and introduction;
- `Chapter N`, `Chapter N: Title`, and numbered chapter headings;
- `Appendix A`, `Appendix A: Title`, and equivalent appendix headings.

When no heading is found at character zero, the leading range becomes an `other` chapter named “Opening.” Adjacent content is never discarded. Detection does not silently infer boundaries from TTS byte limits.

The command reports every boundary and permits manual correction before any paid synthesis. Re-running without `--force` refuses to overwrite edits.

## Chunk and Synthesis Handoff

When `chapters.json` exists, `chunk` validates it against cleaned text and processes included chapters independently. A TTS chunk may contain only one chapter. Each `reports/chunk.json` entry gains `chapter_id`, `chapter_title`, and `chapter_type`.

`synthesize` uses the chunk report as its ordering and chapter authority instead of reconstructing metadata from filenames. Each synthesis entry copies the chapter fields. Existing legacy jobs without `chapters.json` remain supported and produce unchaptered final audio.

Excluded chapters generate no chunks and therefore incur no TTS cost. Forced rechunking validates the complete chapter plan before replacing existing files.

## Timing and Finalization

Finalization first creates `final.mp3` exactly as v0.1.0 does. It probes every ordered segment for duration, groups consecutive segments by chapter ID, and calculates cumulative millisecond boundaries. The final chapter ends at the verified audiobook duration.

It writes `reports/finalize-chapters.ffmetadata` containing global metadata and `[CHAPTER]` sections. FFmpeg then reads the ordered MP3 concat list and metadata, encodes the audio to AAC at 64 kbps, and writes an atomic temporary M4B. If a cover is configured, FFmpeg embeds JPEG or PNG artwork as an attached picture. No cover is required.

FFprobe must prove that `final.m4b` has:

- positive duration and size;
- an AAC audio stream;
- the expected number, order, titles, and monotonic timestamps of chapters;
- an attached-picture stream when a cover was requested.

Only after verification are temporary files renamed. A failure preserves an existing good MP3 and removes only incomplete M4B output.

`reports/finalize.json` advances to schema version 2 and records both outputs, codecs, sizes, durations, source segments, embedded chapters, cover state, and the exact FFmpeg commands.

## Book Metadata

`book.json` has schema version 1:

```json
{
  "schema_version": 1,
  "title": "The Pragmatic Programmer",
  "authors": ["Andrew Hunt", "David Thomas"],
  "narrator": "Google en-US-Casual-K",
  "description": "",
  "language": "en-US",
  "genre": "Audiobook",
  "cover": null
}
```

The initial title is derived from the job name. Authors and description remain blank unless detected with high confidence or supplied by the user. Cover paths are expanded from `$HOME` and must resolve outside or inside the job without being copied into Git. Supported formats are JPEG and PNG.

M4B tags map title to `title`, joined authors to `artist` and `album_artist`, narrator to `composer`, description to `comment` and `description`, genre to `genre`, and language to `language`.

## CLI and Status

New command:

```text
pdftoaudio chapters BOOK [--force] [--exclude-front-matter]
```

`chunk` automatically consumes a present valid chapter plan. `finalize` and its `stitch` alias gain `--no-m4b` for legacy-only output and `--cover PATH` as a one-run override. Default finalization creates both formats.

Status includes `book.json`, `chapters.json`, and `audio/final.m4b`, recommends `chapters` after cleanup, and considers a modern job complete only after both final formats exist. Legacy jobs finalized with `--no-m4b` record that policy in the manifest and remain complete.

## Player Guidance

Documentation recommends:

- Apple Books as the default Apple ecosystem player and Finder/iCloud for transfer;
- BookPlayer as the free, open-source iPhone import alternative;
- VLC as a cross-platform compatibility player;
- Audiobookshelf as an optional self-hosted library for users who need cross-device progress.

Apple Podcasts is not recommended for direct local audiobook files because its primary distribution model is podcast feeds.

## Compatibility and Migration

No new Python package is required. FFmpeg and ffprobe remain the only media dependencies. Existing jobs without chapter metadata retain their current behavior and can be upgraded by running `chapters`, then force-rechunking and re-synthesizing so chapter IDs are present.

The v0.1.0 MP3 output path and report keys remain available. M4B creation necessarily transcodes MP3 to AAC; source segments remain untouched.

## Testing

Unit tests cover heading classification, contiguous ranges, front-matter policy, digest validation, manual title/inclusion edits, no cross-chapter chunks, synthesis metadata propagation, FFmetadata escaping, cumulative timestamps, cover/no-cover commands, atomic failure behavior, ffprobe validation, status, and CLI help.

Integration verification uses the existing ten-page ignored job. It must generate testimonials and contents chapters, retain them by default, create two or more chapter-aware chunks, reuse or synthesize audio as needed, produce both final formats, and confirm embedded chapters through real ffprobe output. A second run with front matter excluded proves those chapters generate no chunks.

## Non-Goals

- Hosting or publishing a podcast feed.
- DRM or Audible AAX output.
- Automatic online cover or bibliographic lookup.
- Cross-device progress synchronization within this CLI.
- Replacing dedicated audiobook player applications.
