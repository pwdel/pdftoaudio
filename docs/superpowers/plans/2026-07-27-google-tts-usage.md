# Google TTS Monthly Usage Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `$subagent-driven-development` (recommended, if installed) or `$executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only command that reports Google Text-to-Speech month-to-date character usage, the applicable monthly free allowance, percentage consumed, remaining characters, and estimated overage.

**Architecture:** Keep Google-derived usage separate from the repository's local synthesis history. A focused usage module will query an authoritative Google source, classify the configured voice into a documented pricing tier, and return a typed report consumed by the CLI. Local report totals may be shown as explicitly labeled supplementary data, never as account truth.

**Tech Stack:** Python 3.14, uv, Google Cloud APIs, existing JSON report and CLI conventions.

## Global Constraints

- Credentials remain external under `~/.keys`; never copy, log, or commit credential contents.
- The operation is read-only.
- Pricing limits must be configurable and traceable to current official Google documentation.
- API permission or export-configuration failures must produce actionable errors, not fabricated zero usage.
- Do not count skipped local chunks as new API usage.

---

### Task 1: Confirm the authoritative Google data source

**Files:**
- Create: `docs/google-tts-usage.md`
- Modify: `pyproject.toml`
- Test: `tests/test_tts_usage.py`

- [ ] Verify whether Cloud Monitoring exposes billed synthesized characters for the project and selected voice tier.
- [ ] If it does not, define the Billing Export/BigQuery query contract, required environment variables, APIs, and least-privilege IAM roles.
- [ ] Record data latency and distinguish calendar-month usage from invoice-month cost data.
- [ ] Add only the Google client dependency required by the selected source using `uv add`; run `uv lock --check`.
- [ ] Commit with `docs: define Google TTS usage source`.

### Task 2: Implement usage and pricing calculations with tests

**Files:**
- Create: `app/pdftoaudio_core/tts_usage.py`
- Create: `tests/test_tts_usage.py`

- [ ] Write failing tests for tier classification, free-limit percentage, remaining characters, overage, month boundaries, unknown voices, and unavailable Google data.
- [ ] Implement pure calculation functions independently of the Google client.
- [ ] Add an injectable Google usage reader returning billed characters and source metadata.
- [ ] Ensure the report carries `period_start`, `period_end`, `characters`, `free_limit`, `percent_used`, `remaining`, `overage`, `voice`, `tier`, `source`, and `retrieved_at`.
- [ ] Run `uv run pytest tests/test_tts_usage.py -v`.
- [ ] Commit with `feat: calculate Google TTS monthly usage`.

### Task 3: Add the read-only CLI report

**Files:**
- Modify: `app/pdftoaudio_core/cli.py`
- Modify: `app/pdftoaudio_core/jobs.py`
- Modify: `README.md`
- Test: `tests/test_cli.py`

- [ ] Write a failing CLI test for `pdftoaudio usage BOOK --month YYYY-MM`.
- [ ] Add text and `--json` output without exposing credential paths or tokens.
- [ ] Save an optional job-scoped `reports/usage.json` using the existing atomic report convention.
- [ ] Document setup, IAM requirements, source latency, tier assumptions, and failure behavior.
- [ ] Run `uv run pytest`.
- [ ] Commit with `feat: report Google TTS monthly usage`.

### Task 4: Validate against the real account

**Files:**
- Modify: `docs/google-tts-usage.md`

- [ ] Run the command with the external service account and compare it with the Google Cloud console for the same month.
- [ ] Confirm the configured `en-US-Casual-K` voice maps to the correct current pricing tier before displaying a free-tier percentage.
- [ ] Record the comparison procedure without account IDs, billing IDs, or credentials.
- [ ] Commit with `docs: verify Google TTS usage reporting`.
