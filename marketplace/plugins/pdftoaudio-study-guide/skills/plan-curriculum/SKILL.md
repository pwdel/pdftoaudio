---
name: plan-curriculum
description: "Use when mapping a certification exam or supplied syllabus into study objectives, prerequisite lessons, and a listening-course schedule."
---

# Plan a study curriculum

Read the [study record contract](../make-study-guide/references/study-records.md). For AWS Security Specialty, also read the [AWS source guide](references/aws-security-specialty.md). For another exam, retrieve its official current guide; for a private syllabus, record the supplied authority and its limits.

1. Inspect the authoritative outline and record version, effective dates, retrieval date, question formats, objective/task IDs, domain weights, prerequisites, and source URLs/passages. If the version for the learner's test date is unclear, flag that dependency. Keep inaccessible or incomplete sources provisional rather than substituting an old outline silently.
2. Establish the learner baseline using prior experience and, when useful, a short diagnostic. An unanswered diagnostic remains ungraded. Add foundation lessons only where needed; experienced learners can skip them after demonstrating the prerequisites.
3. Create a coverage row for every official objective, with prerequisite IDs, planned lesson IDs, practice/lab IDs, and source support. Preserve official IDs. An objective is planned, authored, source-checked, or assessed based on its actual artifacts. An exam guide can be non-exhaustive: complete mapping establishes outline coverage, not guaranteed exam completeness.
4. Sequence lessons by prerequisites and then by importance and learner gaps. Domain weights guide attention, not exact runtime or claims about likely exam questions. Interleave cumulative review and mixed scenarios; reserve reading/lab tasks for policies, diagrams, console work, and other visual detail.
5. Budget teaching, recall, answer explanations, recap, credits, and answer time. Use a labeled rough speech estimate of 140–160 words/minute until measured audio exists. A 16-hour example is 30 lessons at 25 minutes, six reviews at 15 minutes, and eight drills at 15 minutes. It is a planning option, not a required dose or passing guarantee. Practical work and replays are additional.

Write `course.json`, `curriculum.md`, `sources.md`, and initial `progress.json` under the course workspace. Include a recommended first lesson and a way to evaluate the pilot using fresh delayed questions. Store an agreed study schedule as a plan; create reminders only on a separate user request.

**Done:** every outline objective has an explicit coverage disposition, prerequisites and runtime reconcile, and missing sources or unknown learner needs are visible. A curriculum-only request stops here.
