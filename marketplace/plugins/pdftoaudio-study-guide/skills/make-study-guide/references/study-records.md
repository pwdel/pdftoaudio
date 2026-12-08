# Course and learning records

Read this when creating, resuming, authoring, or reviewing a course. These are interoperable artifact contracts for the agent, not an installed tracking service or a claim of automatic schema enforcement. Use UTF-8 Markdown and JSON, with JSON `null` for unknown values. Keep learner data outside the plugin.

## Workspace and identity

Use ignored `books/<course-id>/` with `course.json`, `curriculum.md`, `sources.md`, `progress.json`, `review.md`, and `lessons/<lesson-id>/<edition>/`. Audio uses a fresh ignored `jobs/<course-id>-<lesson-id>-<edition>/`. Choose stable IDs; retain old editions and attempts. Locate an existing course before starting another. Never store credentials here.

`course.json` contains:

- `schema_version`: `1`; `course_id`; `title`; `baseline_id`: stable identifier for a syllabus/source snapshot.
- `authority`: `title`, `version`, `url` (nullable for a private syllabus), `retrieved_on`, `effective_from`, `effective_to`, and `verification` (`verified`, `provisional`, or `supplied`). Unknown dates are null. Record the learner's intended test date separately if known.
- `learner`: stated experience, goals, time budget, time zone (nullable when unknown).
- `objectives`: records with `id`, `description`, `domain_id`, `prerequisites`, `lesson_ids`, `practice_ids`, and `source_ids`. Preserve official objective IDs; distinguish locally added foundation objectives.
- `lessons`: records with `id`, `objective_ids`, `edition`, `estimated_minutes`, and relative artifact paths.
- `learning_rule`: the course's explicit evidence rule and its status as a study heuristic.

`curriculum.md` is the readable objective/lesson/practice map and schedule. Domain weights and estimated minutes must reconcile. Mark excluded, deferred, or unsupported objectives explicitly. `sources.md` records each source's ID, original title/URL, version/date, retrieved date, exact inspected section, supported objectives, and access/scope limitations. An exam outline establishes scope; it is not sufficient evidence for every service-behavior claim.

## Immutable baselines

Before lessons or attempts reference a baseline, save `baselines/<baseline-id>/course.json`, `curriculum.md`, and `sources.md` as an immutable snapshot of the authority, objective definitions, learning rule, and evidence map. Source records include the inspected supporting passages, not only links to pages that may change. Top-level files represent the active plan; the snapshot preserves what its baseline meant. Learner progress remains in the top-level progress file.

A material change to authority, objective meaning, or source evidence creates a new baseline ID and snapshot. Keep every referenced snapshot. Resolve historical objectives and source IDs within the attempt/question's baseline, using `(baseline_id, source_id)` as the source identity. A corrected historical grade can reference both its original baseline and an explicitly identified correcting baseline; append the regrade and its rationale. If an old snapshot is missing, mark its evidence unverifiable until recovered rather than reconstructing it from current documentation.

## Lesson artifacts

Each edition contains `script.txt`, `notes.md`, `questions.json`, `answers.json`, and `claims.md`.

- `questions.json`: array of `id`, `revision`, `baseline_id`, `objective_ids`, `prompt`, `options` (optional), `response_type`, and `freshness_group`. The same underlying problem retains its freshness group across cosmetic rewrites. Do not include solutions in this learner-facing file.
- `answers.json`: array keyed by question `id` and `revision`, with `correct_response`, `reasoning`, `distractor_explanations`, `source_ids`, `source_passages`, and `verification` (`checked`, `disputed`, or `unverified`). Only checked items are gradable.
- `claims.md`: material factual claims and answer/distractor reasoning mapped to exact sources and script passages; status and unresolved qualifications remain explicit.
- `notes.md`: full references, visual/policy examples, practical instructions, answer-file location, and known limits. Label fictional examples. For live quizzes, keep answer-file contents out of the prompt shown to the learner.

## Progress

`progress.json` contains `schema_version: 1`, `course_id`, `baseline_id`, `updated_on`, `objectives`, `attempts`, `exposures`, and `next_review`.

For each objective, maintain two independent fields:

| Field | Values and evidence |
|---|---|
| `coverage` | `planned`, `authored`, `source_checked`, `assessed`; advance only when mapped artifacts/checks/gradable attempts actually exist |
| `learning` | `unassessed`, `practiced`, `needs_review`, `demonstrated`; derive from the attempts below |

Store `evidence_attempt_ids` and any baseline revalidation flag. Exposure alone leaves learning unassessed. A reviewed misconception sets needs_review. Correct assisted/immediate/repeated answers can establish practiced but cannot clear an unresolved misconception by themselves.

A configurable starting rule for demonstrated learning is two correct, fresh, unassisted applications with reasoning, with at least one on a later occasion at least 24 hours after teaching or answer exposure, and no unresolved later incorrect response. These numbers are a local planning heuristic, not a scientifically validated cutoff or pass guarantee. Record the chosen rule in `course.json`; never invent missing timing or evidence to satisfy it. Unknown freshness or assistance cannot establish demonstrated status.

Each attempt contains `id`, `question_id`, `question_revision`, `baseline_id`, `objective_ids`, `responded_at` (nullable ISO timestamp), `answer`, `reasoning` (nullable), `grade` (`correct`, `incorrect`, `ungraded`, `disputed`), `provenance` (`observed` or `self_reported`), `assisted` (nullable boolean), `repeated` (nullable boolean), `delay_hours` (nullable number), `grading_basis`, and `supersedes_attempt_id` (nullable). Store source/key references in grading_basis. Preserve the original response even when incorrect. A historical report lacking the question/key remains ungraded, with its reported outcome in grading_basis. Append regrades; never erase the original attempt.

Exposures record lesson/edition or question/freshness group, date if known, and whether the record was observed or self-reported. Merely placing an answer in a separate file does not prove that the learner read it; ask if needed before using freshness as evidence. `next_review` contains objective IDs, proposed local date (nullable), a specific task, and its rationale. It is a plan, not a scheduled reminder.

## Updates and revisions

Read existing records first; preserve unrelated objectives, history, and metadata. Check references between IDs, question revisions, source baselines, and artifact paths. Before replacing active baseline files, verify that the old immutable snapshot exists and create the new snapshot. Retain historical attempts and flag affected learning evidence for revalidation. Map retired/replaced IDs explicitly in the curriculum; never transfer demonstrated status silently. Resolve conflicting grades or concurrent file changes before replacing progress. Report state limitations if only a partial history was supplied.
