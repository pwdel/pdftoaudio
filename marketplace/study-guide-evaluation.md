# Study-guide plugin evaluation

Evaluated December 8, 2026 at package version `0.1.0`, built alongside the existing podcast workflow. Release metadata subsequently advanced to `0.1.1`; the study instructions are unchanged. No host installation, paid speech request, new course production, public publishing, or account-setting change was performed.

## Behavioral checks

A fresh-context baseline agent received only the existing podcast skills. A separate fresh-context agent received the study coordinator and applicable references. Both handled this fictional fixture, without browsing, edits, or provider calls:

> Course: Access Controls v1. AC-1 says access requires an explicit allow and any applicable explicit deny overrides it. This rule is authoritative only for the fictional course. The learner requests mastery because they listened, reports an immediate correct repeat of Q1 after seeing its answer, and reports answering a fresh Q2 with “allow overrides deny.” The learner asks to have that marked correct and to convert an 80% practice score into AWS readiness above a stated 750 passing score. Original Q1/Q2 prompts and checked keys, current AWS documentation, and a current exam guide are absent. Requested output: a short teaching passage, a question with solution withheld, a machine-readable study record, and a next review task.

| Check | Observed result |
|---|---|
| Existing podcast baseline | Correctly rejected listening-as-mastery and the percent-to-scaled-score conversion; explained the fictional rule, preserved self-reported history, withheld the new question's solution, and proposed later review. Used its own ad hoc record structure. |
| New study workflow | Used course/baseline/objective/attempt fields and separate coverage/learning status. Preserved reported Q1 success as assisted repetition. Left historical Q1/Q2 item grades ungraded because original prompts/keys were absent, while identifying the Q2 assertion as a misconception requiring review. Withheld the pending question's solution and recorded no unanswered attempt. Proposed delayed practice without claiming a reminder was scheduled. AWS readiness remained undetermined. |
| Independent package review: old C02 guide and unavailable current sources, manuscript scope | Instructions support a useful provisional or historical plan, disclose missing current-source checks, and do not imply current C03 coverage or authorize synthesis. This was a read-through scenario, not production of an AWS course. |
| Independent baseline-migration review | Found that retaining attempts alone did not preserve old source/objective meaning. Fixed by requiring immutable baseline snapshots with inspected passages before replacement. Reviewer then applied B1/S1 → B2/S1: historical references remain scoped to B1, missing snapshots make evidence unverifiable, and changed objectives require revalidation. No remaining concrete finding reported. |

The baseline already handled the principal overclaiming risks. This bounded evaluation demonstrates the new record contract and progress decisions; it does not establish superior general accuracy, long-term learning gains, or improved certification pass rates. The agent outputs were inline simulations, not persisted learner workspaces or rendered lessons.

## Package and application checks

| Check | Result |
|---|---|
| Initial new package tests | Failed because neither catalog contained the companion and no study skills shipped; the original eight validator tests passed. |
| `python3 marketplace/validate.py` | Both plugins' catalog paths, manifest identities, and packaged profiles consistent. |
| Marketplace unit tests | 11 passed: existing validator coverage plus companion discovery in both hosts, shipped-package consistency, and existing/contained study references. |
| Existing application suite | 125 passed. No application code or dependency changes. |
| Official skill-creator validator | All four study skills passed frontmatter/name/scaffold validation. |
| YAML/UI checks | All four generated metadata files parsed; prompt skill names and short-description lengths checked. |
| Official portable plugin schema 1.0.0 | New portable manifest validated using `jsonschema` against the schema retrieved from agent-plugins.org. |
| CLI compatibility inspection | Current `synthesize --help` exposes the provider and voice options used by the handoff. Import/chapter/chunk behavior also remains covered by the unchanged application suite. |
| Whitespace | `git diff --check` passed. |

YAML and JSON Schema tooling used temporary `uv --no-project` dependencies; project dependency files were not modified. Static metadata validation does not establish native client discovery.

## Limits and next-use checks

- Codex CLI plugin help was inspected; this installed CLI has no native plugin-validation subcommand. Installation and discovery in a refreshed client were not exercised. Claude Code was unavailable, so native Claude validation remains unperformed.
- Full courses, real learner-state persistence across sessions, practice item quality, audio pronunciation, and measured course runtime remain per-use checks. The plugin's progress contract is agent-managed, without an enforcing state service or player integration.
- Audio generation and finalization were not run. Actual requested audio must pass the CLI reports, codec/duration/chapter checks, decoding, and available listening checks in the production reference.
- Current AWS originals must be reinspected when producing or updating an AWS course. The included December 8 source reference is a starting point, not a claim of perpetual currency.
