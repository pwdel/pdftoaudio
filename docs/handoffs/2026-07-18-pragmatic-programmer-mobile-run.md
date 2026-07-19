# Pragmatic Programmer Mobile/Remote Run Handoff

## Scope and provenance

This handoff records the verified repository and filesystem state from the July 18, 2026 audiobook run. It is reconstructed from Git history, job manifests, generated reports, and output files. It is not a verbatim export of the separate mobile ChatGPT transcript.

No credentials, API keys, or service-account contents are included. The Google Text-to-Speech service-account file remained outside the repository under `~/.keys/googletexttospeech/gen-lang-client.json`.

## Goal

Convert *The Pragmatic Programmer: From Journeyman to Master* by Andrew Hunt and David Thomas from PDF into a complete Apple-compatible M4B audiobook with embedded chapter markers, while retaining a universal MP3 output and keeping all source documents, generated media, and credentials out of Git.

## Repository work

The implementation was developed on `codex-chaptered-m4b` after PR #6 established the resumable cleanup and finalization pipeline. PR #7, **Publish chaptered M4B audiobooks for Apple devices**, adds:

- an editable `chapters` stage that produces `book.json` and `chapters.json`;
- whole-source and per-chapter digests to reject stale chapter offsets;
- chapter-aware chunking that never crosses a chapter boundary;
- chapter identity propagation through synthesis reports;
- verified AAC M4B output at 64 kbps while preserving `audio/final.mp3`;
- embedded book metadata, chapter timestamps, and optional cover art;
- CLI/status integration and documentation for Apple Books and other players.

PR: <https://github.com/pwdel/pdftoaudio/pull/7>

Branch commits, oldest first:

1. `ce6151d` Design chaptered M4B audiobook output
2. `a184c16` Plan chaptered M4B audiobook implementation
3. `7a96263` Add editable audiobook chapter plans
4. `86ed5a1` Preserve chapters through speech synthesis
5. `8245b94` Publish verified chaptered M4B audiobooks
6. `35675f2` Expose chaptered audiobook workflow
7. `2377d03` Document chaptered M4B audiobooks
8. `4c276b1` Detect numbered audiobook section headings
9. `a326167` Bind chapter offsets to source digests

## Pipeline and decisions

The verified workflow was:

1. Initialize a job with the ignored source PDF.
2. Extract and sanitize the PDF text.
3. Review the text for PDF artifacts and TTS hazards.
4. Run resumable Codex cleanup in small sections.
5. Validate and assemble the cleaned text.
6. Curate real chapter boundaries instead of accepting exercise numbers, lists, and index entries as chapters.
7. Chunk the text within chapter boundaries.
8. Synthesize each chunk with Google Text-to-Speech.
9. Resume synthesis after provider sentence-length errors, reusing already completed audio.
10. Finalize both MP3 and chaptered M4B outputs with FFmpeg and verify them with ffprobe.

Important operational decisions:

- Cleanup was split into 317 sections to stay within model response limits.
- When repeated model rewrites expanded code/table-heavy passages beyond safe validation ratios, the pipeline retained deterministic furniture cleanup and otherwise preserved the prepared source rather than accepting invented narration.
- Nine TTS-blocking long passages were repaired by adding spoken pause boundaries without dropping content.
- Automatic chapter detection over-segmented the book into 177 markers. The final plan uses 16 meaningful markers: front matter, eight major chapters, two appendices, and the index.
- Google rejected two dense requests despite local validation. Synthesis resumed from existing completed segments after adding stricter sentence boundaries to the remaining chunks.
- The audiobook has no embedded cover because no verified cover asset was supplied.

## Verified output

Job directory: `jobs/the-pragmatic-programmer/`

The job manifest records every stage as `ok`:

- `init`
- `extract`
- `sanitize`
- `review`
- `clean`
- `chapters`
- `chunk`
- `synthesize`
- `finalize`

Generated results:

- 317 validated cleanup sections
- 16 embedded audiobook chapter markers
- 130 text-to-speech chunks
- 130 completion markers
- 130 synthesized MP3 segments
- final duration: 37,497.384 seconds (10 hours, 24 minutes, 57.384 seconds)
- `jobs/the-pragmatic-programmer/audio/final.mp3`: 299,979,309 bytes
- `jobs/the-pragmatic-programmer/audio/final.m4b`: 298,595,078 bytes

The final M4B was probed successfully as AAC audio with all 16 chapter titles and contiguous timestamps.

## iCloud delivery

The M4B was manually copied, while connected to the Mac, from the ignored job output to the intended iCloud Drive destination:

`~/Library/Mobile Documents/com~apple~CloudDocs/Audiobooks/The Pragmatic Programmer.m4b`

This copy was an operational action, not yet a built-in pipeline stage. A future publishing feature should retain the project-local artifact, copy it to the expanded `~` iCloud path without hardcoding a username, verify the destination, and skip cleanly on systems without iCloud Drive.

## Security and Git boundaries

- Generated PDF, cleanup, chunk, audio, and book-job artifacts remain ignored.
- The service-account JSON remains under `~/.keys`; it is not copied or referenced by a username-specific repository path.
- No credentials are present in this handoff or PR.
- `.codebase-graph/` is a local working index and remains untracked.

## Follow-up work

1. Merge PR #7 into `main` after the full automated suite passes.
2. Refresh canonical codebase-graph memory after the merge.
3. Design and implement an explicit publish step that copies verified M4B output to the default iCloud Audiobooks directory on macOS, with an override for other destinations.
4. Consider strengthening chapter detection so exercises and numbered lists cannot be mistaken for chapters in future books.
5. Consider aligning local sentence validation with the stricter behavior of the selected Google voice.
