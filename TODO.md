# Roadmap

## Completed

- [x] Job-based init, extract, sanitize, and review workflow
- [x] Refined PDF extraction-damage detectors
- [x] Resumable Codex-assisted cleanup with audit reports
- [x] TTS-sensitive character and sentence validation
- [x] UTF-8 byte-safe chunking
- [x] Resumable Google TTS synthesis
- [x] FFmpeg finalization with `finalize` and `stitch`
- [x] Editable structure-aware chapter plans
- [x] Apple-compatible AAC M4B output with embedded chapters
- [x] Book metadata and optional cover artwork
- [x] MP3 compatibility output retained alongside M4B
- [x] External-only credentials under `$HOME/.keys`
- [x] uv-managed Python environment

## Future

- [ ] Benchmark MLX cleanup against Codex on fixed text slices
- [ ] Add optional AWS Polly and local TTS providers
- [ ] Add a `run` command after individual stage behavior stabilizes
- [ ] Retire the legacy Docker and shell-script workflow
- [ ] Evaluate an A2A cleanup adapter if the filesystem contract becomes limiting
