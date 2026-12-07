# PDF to Audio marketplace

Reusable workflow for the result developed in this project: verify sources, write an approachable single-narrator episode, keep a reviewable evidence ledger, and render through **the existing `./pdftoaudio` CLI**.

The plugin ships instructions and focused agent roles. It does not provide another speech engine, an MCP server, hooks, credentials, or a cloud-storage connection. Creating this directory does not install the plugin or change account settings.

## Install from this checkout

Run these from the pdftoaudio repository root. `marketplace/` is the marketplace root; all catalog source paths resolve from there.

### Codex

```bash
codex plugin marketplace add ./marketplace
codex plugin add pdftoaudio-podcast@pdftoaudio-marketplace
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
claude plugin marketplace add ./marketplace
claude plugin install pdftoaudio-podcast@pdftoaudio-marketplace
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

The two catalog files reference one shared plugin; its portable manifest is canonical for Codex, and its Claude compatibility manifest preserves the same identity/version. Future host-format changes should update these small adapters rather than duplicate the editorial workflow.
