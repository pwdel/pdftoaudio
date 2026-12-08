---
name: review-study-progress
description: "Use when grading a learner's study answers, recording course progress, choosing spaced review, or assessing certification preparation gaps."
---

# Review evidence of learning

Read the [study record contract](../make-study-guide/references/study-records.md), current course baseline, question/answer files, and existing attempts before editing state.

1. Match the learner's answer to the exact question revision and objective IDs. Grade against the checked answer and source conditions. Record the response, assistance, repetition, timing, provenance, and reasoning. If the prompt, key, or needed source is unavailable, preserve the response as ungraded. Self-reported results remain attributed. An unanswered question is pending, not wrong.
2. Explain the governing mechanism and the decisive scenario condition. Separate a wrong answer from a disputed or ambiguous item. Recheck the source on a substantive challenge; correct the key if warranted and append a regrade linked to the original attempt. Preserve history.
3. Update coverage and learning separately using the contract's evidence rules. Listening records exposure. Immediate answer repetition records practice. Fresh delayed application supports demonstrated learning. A new misconception returns the objective to review even if older attempts were correct. Do not invent answers, timestamps, confidence, or a complete prior history.
4. Choose the next task from unresolved misconceptions, prerequisite gaps, and due review, while retaining mixed practice across domains. Offer a short correction now, then a fresh delayed problem on another occasion. Use the learner's time zone for explicit review dates. Store the plan without scheduling a notification. If dates or delays are unknown, say so rather than claiming a timed review occurred.
5. Report specific evidence and missing evidence for readiness. Fresh external practice assessments and practical work provide checks beyond this workflow's own questions. A raw practice percentage has no supplied conversion to an AWS scaled score. A locally defined demonstrated status is a study heuristic, not certification of mastery or a pass prediction.

Write updated `progress.json` and a concise `review.md` naming errors, what changed, and the next concrete task. Preserve unrelated records. On a source/exam-baseline change, retain old attempts under their old baseline and flag affected objectives for revalidation. If concurrent edits are detected, reconcile against the latest file instead of overwriting it.

**Done:** actual responses are accounted for, grades are explainable, unresolved items remain visible, and the learner has one actionable next review. An interactive quiz pauses for the learner's response without filling in an answer.
