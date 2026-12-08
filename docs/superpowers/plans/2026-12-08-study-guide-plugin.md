# Companion Study-Guide Plugin Implementation Plan

> **For agentic workers:** Use `$executing-plans` to implement this plan inline. Independent behavioral evaluators are used only for skill validation.

**Goal:** Package an independently installable study-guide workflow alongside the podcast plugin.

**Architecture:** Four skills share one course/progress reference, with conditional AWS and audio references. Both host catalogs point to the same plugin directory. The existing audio CLI remains the sole renderer.

**Tech Stack:** Markdown skills, JSON plugin manifests, YAML UI metadata, Python standard-library package tests.

## Global Constraints

- Plugin name: `pdftoaudio-study-guide`; initial version: `0.1.0`.
- Keep existing podcast behavior and application dependencies unchanged.
- Personal artifacts stay under ignored `books/` and `jobs/`.
- Preserve attempt evidence; listening is not mastery; raw percentages are not scaled AWS scores.
- No provider requests, public publishing, or host installation during package creation.

## Task 1: Establish the package contract

Files: `marketplace/tests/test_study_package.py`, both marketplace catalogs, and both new plugin manifests.

- [x] Run a fresh-context baseline using the existing podcast instructions and a fictional access-control syllabus.
- [x] Add integration tests requiring discovery by both hosts, valid packaged references, and coherent shipped manifests.
- [x] Run `python3 -m unittest discover -s marketplace/tests -v`; confirm the absent companion package fails the new tests.
- [x] Add the companion manifests and matching catalog entries using the existing package format.

## Task 2: Implement the study workflow

Files under `marketplace/plugins/pdftoaudio-study-guide/skills/`: four `SKILL.md` entrypoints and four `agents/openai.yaml` files; `make-study-guide/references/study-records.md`; `make-study-guide/references/audio-production.md`; `plan-curriculum/references/aws-security-specialty.md`.

- [x] Write the coordinator, curriculum, lesson, and progress skills with explicit completion artifacts.
- [x] Define stable objective/question IDs, source baselines, append-only attempts, and separate coverage/learning fields in the shared record contract.
- [x] Add a dated AWS starting reference and require official-source rechecks at use time.
- [x] Document the CLI handoff and verification for requested audio, with no timed-pause promise.
- [x] Generate consistent UI metadata; run the official skill frontmatter validator on all four folders.

## Task 3: Validate and document usage

Files: `marketplace/README.md`, root `README.md`, `marketplace/study-guide-evaluation.md`.

- [x] Run a fresh-context evaluation with the new skills against the same fictional learner scenario; inspect outputs and fix demonstrated gaps.
- [x] Independently review a realistic curriculum/lesson case with unavailable current sources and manuscript-only scope.
- [x] Add installation commands, invocation examples, state/artifact boundaries, and validation limitations.
- [x] Run `python3 marketplace/validate.py`, marketplace unit tests, application unit tests, skill validation, and `git diff --check`.
- [x] Record exact results and distinguish static, behavioral, and unperformed host/audio checks.
