# Repeatable Podcast Plugin Implementation Plan

**Goal:** Package the verified-source, conversational single-narrator workflow as an installable Codex/Claude Code marketplace in `marketplace/`.

**Architecture:** One shared plugin with four portable skills; thin Claude agents and optional project-installable Codex TOML roles refer to the skills. Host-specific catalogs reference the same package. Research artifacts stay in ignored `books/` and `jobs/`. All audio creation uses the existing `./pdftoaudio` CLI.

**Constraints:** No SDK-based speech pipeline, custom audio stitching, automatic cloud uploads, new account settings, credentials, generated episodes, or changes to the application's runtime. Publishing and installing into a user's profile are separate from preparing this package. Claude CLI is absent here, so distinguish static validation from a native Claude installation test.

## Tasks

- [x] Check official marketplace and agent formats; record sources in marketplace documentation.
- [x] Run a fresh-context baseline using a synthetic evidence packet, capturing evidence handling, listening density and unsafe job-reuse suggestions.
- [x] Add a standard-library package validator with tests for broken references, identity mismatch, traversal and malformed agent definitions.
- [x] Create `make-podcast`, `verify-evidence`, `write-conversational`, and `produce-audio` skills, shared ledger guidance, Claude agents and optional Codex profiles.
- [x] Forward-test the skills on the same fictional packet without API calls, uploads or paid synthesis. Test manuscript-only and CLI production boundaries.
- [x] Validate skill metadata, manifests, paths, and actual CLI text preparation in an isolated temporary fixture; run the repository tests.
- [x] Document installation, invocation, optional Codex role registration and verification limits. Link from the project README.

## Observed baseline

A fresh-context simulation correctly distinguished permit limits from consumption, scenario ranges from confidence intervals, correlated reporting, poll denominators, and quarterly versus trailing cash flow. Preserve these strengths rather than claiming a baseline research failure. Its 150-word opening introduced several quantities before explaining relevance; the user already rejected that report-like density in a real episode. It also suggested reusing a named job without an explicit source-digest/collision safeguard. Instructions should address those demonstrated gaps and retain the successful source-audit method.

## Verification scope

Behavioral tests are bounded examples, not a guarantee of factual correctness or listening quality. Packaging checks establish file structure, not successful discovery in every host version. No real TTS requests are necessary for this packaging change.
