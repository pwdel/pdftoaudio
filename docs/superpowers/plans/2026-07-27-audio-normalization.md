# Audiobook Loudness Normalization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `$subagent-driven-development` (recommended, if installed) or `$executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Diagnose and, where appropriate, reduce inconsistent audiobook loudness without hiding synthesis defects or degrading speech quality.

**Architecture:** This plan is intentionally deferred until representative timestamps are supplied. First measure affected and healthy passages; then choose synthesis regularization, final-output normalization, targeted resynthesis, or a combination based on evidence. Finalization currently stream-copies MP3 segments and applies no audio filter.

**Tech Stack:** Python 3.14, uv, Google Cloud Text-to-Speech AudioConfig, FFmpeg/ffprobe.

## Global Constraints

- Do not treat crackle, distortion, or changed vocal performance as a volume-only problem.
- Preserve original segment audio until normalized output passes objective and listening checks.
- Make normalization opt-in until targets are validated on a complete audiobook.
- Apply equivalent processing to MP3 and M4B deliverables.
- Record FFmpeg commands and measured loudness in the finalization report.

---

### Task 1: Diagnose representative passages — deferred

**Files:**
- Create: `app/pdftoaudio_core/audio_analysis.py`
- Create: `tests/test_audio_analysis.py`

- [ ] Obtain at least two timestamps for weak/crackly narration and two nearby healthy controls.
- [ ] Measure integrated and short-term loudness, loudness range, true peak, codec, bitrate, and sample rate.
- [ ] Compare sentence-level variation within a segment against variation at segment boundaries.
- [ ] Determine whether the defect is amplitude variation, clipping/encoding damage, or voice-model performance.
- [ ] Commit the anonymized measurements with `test: characterize narration inconsistency`.

### Task 2: Regularize synthesis inputs

**Files:**
- Modify: `app/pdftoaudio_core/synthesize.py`
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `tests/test_synthesize.py`

- [ ] Add explicit, persisted AudioConfig values for speaking rate, pitch, volume gain, and optional device profile.
- [ ] Keep defaults neutral until listening tests establish better values.
- [ ] Record the complete non-secret synthesis configuration per report.
- [ ] Add a targeted resynthesis command for rejected segments.
- [ ] Run `uv run pytest tests/test_synthesize.py tests/test_cli.py -v`.
- [ ] Commit with `feat: persist deterministic synthesis settings`.

### Task 3: Add measured final-output normalization

**Files:**
- Modify: `app/pdftoaudio_core/finalize.py`
- Modify: `app/pdftoaudio_core/m4b.py`
- Modify: `tests/test_finalize.py`
- Modify: `tests/test_m4b.py`

- [ ] Write failing tests for opt-in normalization, command construction, atomic failure, and report measurements.
- [ ] Implement two-pass EBU R128 `loudnorm` using targets chosen from Task 1.
- [ ] Re-encode MP3 only when normalization is enabled; apply the same filter before AAC encoding for M4B.
- [ ] Probe the output and fail if measured loudness or true peak exceeds tolerance.
- [ ] Run the focused audio tests and then `uv run pytest`.
- [ ] Commit with `feat: normalize finalized audiobook loudness`.

### Task 4: Listening validation and rollout

**Files:**
- Modify: `README.md`
- Modify: `docs/audio-normalization.md`

- [ ] Compare unprocessed and normalized samples on headphones, phone speaker, and a quiet room playback device.
- [ ] Confirm weak passages improve without pumping, raised noise, clipping, or flattened emphasis.
- [ ] Document when to normalize versus resynthesize.
- [ ] Keep the feature opt-in if subjective validation is inconclusive.
- [ ] Commit with `docs: validate audiobook normalization`.
