# Companion study-guide plugin

Approved direction: the user selected the companion plugin proposed in this chat.

## Outcome

Add `pdftoaudio-study-guide` to the existing Codex and Claude marketplace. It creates listening-first study courses from an authoritative syllabus, with objective coverage, original practice questions, companion exercises, and evidence-based review. The AWS Security Specialty exam is an initial supported example; the workflow remains usable for other certifications and supplied syllabi.

## Boundaries

Four skills: `make-study-guide` coordinates the request, `plan-curriculum` maps objectives and sources, `write-study-lesson` produces narration and separate exercises/answers, and `review-study-progress` records attempts and chooses review. References define the common course/progress contract, production handoff, and AWS-specific source checking. Each plugin is independently installable. This companion reuses the existing `./pdftoaudio` CLI directly; it requires neither the podcast plugin nor another speech implementation.

Learner records live under ignored `books/<course>/`; audio jobs use ignored `jobs/<course>-<lesson>-<edition>/`. Personal artifacts never enter the package. This is an agent workflow: state is updated when invoked, with no background tracker, scheduler, quiz application, or automatic player integration.

## Learning contract

Separate syllabus coverage from learning evidence. Listening cannot establish mastery. Preserve each answer and assistance/repetition context; fresh delayed application provides stronger evidence than immediate recognition. Store review dates explicitly without creating reminders. Missing answers remain ungraded. Correct answers and distractors receive a separate source-based review before use. Retired objectives and changed source baselines preserve historical attempts and immutable authority/objective/source snapshots, and trigger revalidation rather than silent migration.

Teach one practical question per lesson, generally 20–30 minutes, with recall, worked examples, questions before solutions, recap, and a practical follow-up. JSON policies and diagrams stay in notes. Runtime estimates include all narration and question time; 16 hours is an optional planning example, never a completion or passing requirement.

## Sources and readiness

Pin syllabus/exam version, effective date, retrieval date, objective IDs, and source passages. Verify unstable provider facts against current primary documentation. Clearly distinguish fictional teaching examples from provider claims. The AWS reference is a dated starting point and requires rechecking. Avoid exam dumps, unsupported exam-frequency claims, and raw-percent conversions to scaled exam scores. Readiness is a qualified judgment based on fresh external assessments and practical work, not generated questions alone.

## Production and validation

Manuscript requests stop before synthesis. Audio requests run the existing CLI after text review, with a fresh edition for revised text. Plain-text speech has no guaranteed timed pauses. Validate package identity and contained references, all skill frontmatter/UI metadata, existing application tests, and bounded baseline/with-skill learner scenarios. Static checks do not establish installation, future source correctness, or improved exam outcomes.
