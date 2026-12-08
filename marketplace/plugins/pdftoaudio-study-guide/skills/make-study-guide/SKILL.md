---
name: make-study-guide
description: "Use when creating a listening study course, certification-preparation podcast, or syllabus-based audio study guide."
---

# Make a listening study guide

Build a course around what the learner must be able to explain and do. Default to one conversational narrator and 20–30 minute lessons; adjust to the learner. Reuse the existing `./pdftoaudio` CLI for requested audio. This plugin works without the podcast plugin installed.

1. Establish the authoritative syllabus/exam, version or test date, prior experience, available study time, listening context, and requested scope: curriculum, manuscript, audio, or review. Infer settled choices. Ask only for missing information that changes the work; a diagnostic can replace an unknown experience level. Creating this plugin is not a request to produce a course.
2. Read [study records](references/study-records.md) when creating or resuming a course. Locate the learner's existing workspace before making another. Use [plan-curriculum](../plan-curriculum/SKILL.md) to produce the source baseline, objective map, prerequisite sequence, and runtime budget. An unverified syllabus yields a provisional plan, with its gaps visible.
3. Use [write-study-lesson](../write-study-lesson/SKILL.md) for the requested lessons, companion exercises, separate answers, and claim/source records. Include retrieval from earlier objectives and practical work where audio cannot show the necessary detail. Stop at the user's requested deliverable; a course outline alone does not complete a request for full lessons.
4. Review technical fidelity and question correctness separately from listening flow. Check every answer and distractor against its source and stated conditions. If independent agents are unavailable or unauthorized, perform these passes sequentially. Fix disputed material before treating it as assessed knowledge.
5. For learner answers or a returning session, use [review-study-progress](../review-study-progress/SKILL.md). Keep syllabus coverage separate from demonstrated learning. Present the next concrete task; update state only from observed or clearly attributed evidence.
6. For requested audio, read [audio production](references/audio-production.md). Deliver verified CLI outputs alongside the script and notes. Otherwise stop before provider calls.

**Done:** requested artifacts exist, sources and unresolved coverage are visible, estimates are labeled, and the next study action is specific. State is updated when this workflow runs; it does not monitor listening, send reminders, or run a background tutor.
