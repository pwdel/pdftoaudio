---
name: make-podcast
description: "Use when making an evidence-based, conversational podcast from a topic, supplied claims, research papers, PDFs, or an existing script with pdftoaudio."
---

# Make a grounded, conversational podcast

Coordinate research, listening-focused writing and the user's existing CLI. Read the stage skill when reaching that stage; it is the source of detailed instructions.

1. Establish topic/questions, intended audience, target runtime, research cutoff, voice and requested deliverables. Infer settled preferences from the session. Ask only for missing decisions that materially affect the result; continue independent research while awaiting a necessary answer. The workflow defaults to one conversational narrator. Do not add a second speaker, publishing step or account connection.
2. Use [verify-evidence](../verify-evidence/SKILL.md) to turn supplied assertions and original sources into a claim/source ledger. Completion requires supported wording or an explicit limitation for every material claim, including items omitted from narration. Keep source-dependent uncertainty and evidence dependence visible.
3. Use [write-conversational](../write-conversational/SKILL.md) for the full manuscript and companion notes. Budget the closing source-specific reliability review inside the requested length. Explain the mechanism before numbers, use labeled examples, and add short recaps. Preserve the ledger's scope and caveats when simplifying.
4. Review factual fidelity against the ledger separately from listening flow. When delegation is permitted, use the evidence-researcher for independent topics, source-auditor for claims, and listening-editor for attention/pacing. Pass the relevant skill and minimum artifacts into each context, with explicit output boundaries. Workers do not authorize synthesis. Without agents, perform the same reviews sequentially. Fix unsupported implications and report unresolved checks.
5. For an audio request, use [produce-audio](../produce-audio/SKILL.md). It requires the existing `./pdftoaudio` CLI for every audio-creation stage. Preserve prior editions and stop at manuscript-only scope when requested. Estimate runtime before rendering, then report measured duration after verification.

Keep episode work in ignored `books/<episode>/` and `jobs/<job>/` rather than plugin files. The useful handoff consists of a manuscript, evidence ledger/claim map, unresolved questions and, when requested, verified CLI outputs. Never let a polished story turn a forecast into an observation or an attributed tracker count into an independently verified census.

**Done:** requested artifacts are concrete and reviewable; every audio success claim has CLI/report and file verification; access limitations and manual upload steps remain explicit. Return the files and relevant caveats rather than stopping after an outline or offering to do already-authorized production later.
