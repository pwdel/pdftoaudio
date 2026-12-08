# PDF to Audio marketplace

Reusable workflows for researched podcasts and listening study courses. Both render through **the existing `./pdftoaudio` CLI**; each plugin can be installed independently.

The packages ship instructions; the podcast plugin also includes focused agent roles. It does not provide another speech engine, an MCP server, hooks, credentials, or a cloud-storage connection. Creating this directory does not install the plugin or change account settings.

## Install from this checkout

Run these from the pdftoaudio repository root. `marketplace/` is the marketplace root; all catalog source paths resolve from there.

### Codex

```bash
codex plugin marketplace add ./marketplace
codex plugin add pdftoaudio-podcast@pdftoaudio-marketplace
# Install the companion study workflow when wanted:
codex plugin add pdftoaudio-study-guide@pdftoaudio-marketplace
```

Start a fresh chat or refresh the host's plugin view after installation. If the installed client exposes local installation only through its Plugins UI, add the marketplace and install there. Local-client availability varies; this package does not change the host's plugin settings itself.

Example invocation:

```text
Use $pdftoaudio-podcast:make-podcast to create a roughly 30-minute conversational,
single-narrator podcast about [topic]. Verify the supplied claims, attribute
evidence during the narration, review each source's reliability at the end,
and render it using my pdftoaudio CLI.
```

Codex's documented custom-agent discovery uses `.codex/agents/` or `~/.codex/agents/`, independently of plugin discovery. The portable skills work without custom-role installation: the coordinator can pass each role brief and skill path to a permitted worker, or review sequentially. For named project roles, inspect the three TOML files and optionally copy them, without replacing existing agents:

```bash
mkdir -p .codex/agents
cp -n marketplace/plugins/pdftoaudio-podcast/agents/codex/*.toml .codex/agents/
```

Use unique names if your project already has these roles. Start a new chat after registration. The profiles inherit the host's model and permissions; they do not override either. Their presence inside the package alone is not a claim that Codex auto-registers them.

### Claude Code

```bash
claude plugin validate ./marketplace
claude plugin validate ./marketplace/plugins/pdftoaudio-podcast
claude plugin validate ./marketplace/plugins/pdftoaudio-study-guide
claude plugin marketplace add ./marketplace
claude plugin install pdftoaudio-podcast@pdftoaudio-marketplace
# Install the companion study workflow when wanted:
claude plugin install pdftoaudio-study-guide@pdftoaudio-marketplace
```

Start a new session or reload plugins. Invoke `/pdftoaudio-podcast:make-podcast`. Claude discovers the three declared Markdown agents where the plugin is enabled. The shared skills contain the actual procedures; the agent files constrain role and handoff.

## Skills and agents

| Skill | When to use |
|---|---|
| `make-podcast` | Complete workflow, with scope-aware stopping for manuscript-only requests |
| `verify-evidence` | Original-source research, claim checks, source dependence and uncertainty |
| `write-conversational` | Relatable narration, examples, recaps, spoken attribution and source review |
| `produce-audio` | Fresh/revision jobs, CLI rendering, verification and delivery |

Agent roles: **evidence-researcher** researches assigned questions; **source-auditor** checks claims independently; **listening-editor** reviews listening flow. Delegation follows the host's availability and authorization. Sequential review remains supported.

Default to one narrator. Use the user's voice and duration preferences, retain source-specific uncertainty, and label hypothetical examples. A technical three-level explanation is optional when requested. A new script edition gets a new job slug to avoid the CLI's intentional reuse of completed MP3 chunks. The plugin keeps the complete numerical ledger even when a number-heavy manuscript becomes more conversational.

## Companion study-guide plugin

`pdftoaudio-study-guide` (version `0.1.1`) turns an official exam guide or supplied syllabus into a listening course. It owns curriculum, exercises, and learning records; audio still uses the same CLI. The podcast plugin is not a required installation dependency. The study plugin has four skills and no custom-agent registration step.

| Study skill | When to use |
|---|---|
| `make-study-guide` | Coordinate a course, lesson series, or certification-preparation request |
| `plan-curriculum` | Map official objectives, prerequisites, source versions, and runtime |
| `write-study-lesson` | Write narration, worked examples, exercises, and separate checked answers |
| `review-study-progress` | Grade actual responses, preserve evidence, and choose the next review |

Example curriculum request in Codex:

```text
Use $pdftoaudio-study-guide:make-study-guide to plan an AWS Certified Security
Specialty listening course. Verify the exam version for my intended test date.
Start with a diagnostic if my AWS background is unclear. Plan lessons of about
25 minutes with cumulative review, original practice, and hands-on companions.
Create the curriculum and study records only; do not render audio yet.
```

For a supplied syllabus, replace the exam request with the syllabus and its authority. In Claude Code, invoke `/pdftoaudio-study-guide:make-study-guide`. Once a course exists:

```text
Use $pdftoaudio-study-guide:write-study-lesson to write the next planned lesson
from my course workspace. Include the narration, exercises, separate answers,
and source checks. Keep this manuscript-only.
```

```text
Use $pdftoaudio-study-guide:review-study-progress to review these answers
against my existing course records, explain mistakes, and choose my next task.
```

The [record contract](plugins/pdftoaudio-study-guide/skills/make-study-guide/references/study-records.md) defines `course.json`, objective coverage, and `progress.json`. Keep personal courses in ignored `books/<course-id>/` and generated audio in ignored `jobs/`. Records update when invoked; this package supplies no background monitoring, player integration, or scheduled reminders. Listening, repeated practice, and fresh delayed application are distinct evidence. The proposed demonstrated-learning rule is configurable and is not a validated passing threshold.

The [AWS reference](plugins/pdftoaudio-study-guide/skills/plan-curriculum/references/aws-security-specialty.md) is a dated starting point requiring official-source checks at course creation. Detailed policies, diagrams, and labs accompany the audio. Quiz results do not convert into AWS scaled exam scores. The 16-hour course example is an adjustable audio budget; practice, labs, and replays are additional.

Precise silent answer gaps are not supported by the current plain-text TTS path. Lessons invite the listener to pause; requested audio follows the [existing CLI handoff](plugins/pdftoaudio-study-guide/skills/make-study-guide/references/audio-production.md). See [study-guide evaluation](study-guide-evaluation.md) for checks and limitations.

## Production boundary

All audio generation/regeneration must use the user's CLI in their pdftoaudio checkout. Read that checkout's README, requirements and actual command help. The production skill shows the `import-text → chapters → chunk → synthesize → finalize → status` route. An already prepared manuscript uses text import; a source PDF uses the CLI's documented PDF preparation stages. It is not necessary to modify the application to use this plugin.

Only synthesis contacts Google in the text route. Credentials remain external. Rendering is authorized by an audio-creation request, not by a manuscript-only request. Report estimated usage and measured output length. Cloud upload and public sharing remain separate actions, with destination verification and the host's normal permission rules.

Keep transcripts, source PDFs, evidence ledgers and audio under ignored `books/`/`jobs/`. Do not package personal episodes, source records or credentials with the plugin.

## Validate the package

```bash
python3 marketplace/validate.py
python3 -m unittest discover -s marketplace/tests -v
```

The standard-library validator checks local paths (including traversal/symlink escape), matching host identities and parseable Codex role profiles. It is a consistency check, not full host-schema or behavioral validation. The test scenarios and actual results are recorded in [evaluation.md](evaluation.md).

Run the skill-creator `quick_validate.py` for each skill when available, and use native host validation/installation to verify discovery on your client version. A successful static check does not establish source accuracy, speech quality, or installation in a running host.

## Format references

Checked December 6, 2026:

- [OpenAI plugin packaging and marketplace paths](https://developers.openai.com/plugins/build/plugins): portable `plugin.json`, `skills/`, and `.agents/plugins/marketplace.json`.
- [Codex custom-agent discovery](https://learn.chatgpt.com/docs/agent-configuration/subagents): standalone TOML roles in project/personal `.codex/agents/`.
- [Claude marketplace creation](https://code.claude.com/docs/en/plugins/create-marketplace): `.claude-plugin/marketplace.json` and source paths relative to its root.
- [Claude plugin reference](https://code.claude.com/docs/en/plugins-reference) and [subagents](https://code.claude.com/docs/en/sub-agents): default skills discovery and declared Markdown agent files.

The two catalog files reference the same two plugin directories. Each plugin has a canonical portable manifest for Codex and a Claude compatibility manifest preserving the same identity/version. Future host-format changes should update these small adapters rather than duplicate the editorial workflow.
