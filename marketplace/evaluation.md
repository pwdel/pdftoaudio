# Workflow evaluation

Evaluated December 6, 2026. This package captures the project's accepted conversational, single-narrator workflow. Initial package evaluation used no plugin installation. During release preparation, the user requested installation: the Codex CLI successfully registered this local marketplace, installed plugin version 0.1.0, and recorded it as enabled. No new episode, paid speech request, or cloud upload was performed.

## Behavioral checks

Fresh-context agents received a fictional battery-factory evidence packet: a permit allowing up to eight million liters of daily withdrawal; an engineering study modeling one to three million liters of consumption across three scenarios without probabilities or peak/drought analysis; a company release reporting negative trailing-twelve-month free cash flow and forecasting jobs; and a poll with different denominators for overall opposition and opponents' concerns. Three secondary publications repeated the same permit. These are test fixtures, not real research findings.

| Check | Observed result |
|---|---|
| Baseline without the new skills | Correctly separated withdrawal from consumption, scenarios from confidence intervals, poll denominators, company forecasts from observations, and repeated reporting from independent evidence. Its opening packed several figures into about 150 words. It suggested inspecting/reusing a named job without an explicit source/voice match or revision safeguard. |
| Same packet with the skills | Opened with a relatable question and mechanism before figures. Preserved those evidence distinctions; marked supplied summaries as uninspected originals with missing source details. Did not invent confidence grades. Budgeted the closing source review within the episode. Required matching source/chapter/chunk/voice state before resumption and a fresh job for revised text. Proposed the existing CLI stages. |
| Manuscript-only, fixed historical cutoff, optional technical progression | Preserved the cutoff and stopped at manuscript work. Bridged simple vocabulary to equations, labeled the toy example, corrected an unsupported consciousness claim, and treated repeated summaries as one evidence chain. Reported missing full-text inputs rather than claiming a complete paper treatment. Did not propose synthesis or invent confidence intervals. |

The baseline already handled the research packet well. The improvements demonstrated here concern listening density, explicit workflow boundaries, and stale-audio prevention; the test does not establish a general gain in factual accuracy. The user's earlier acceptance of the approximately 28-minute conversational episode motivates the style rules, but this evaluation did not compare new rendered speech.

## Package and CLI verification

| Verification | Result |
|---|---|
| Existing application tests: `.venv/bin/python -m unittest discover -s tests` | 125 passed |
| Package validator tests: `.venv/bin/python -m unittest discover -s marketplace/tests -v` | 8 passed; covers matching identities, missing files, malformed JSON/TOML fields, traversal, symlink escape and catalog path disagreement |
| `python3 marketplace/validate.py` | Catalogs, shared plugin paths, manifest identities and Codex profiles consistent |
| Official skill-creator `quick_validate.py` | All four skills passed |
| Official portable plugin JSON Schema, version 1.0.0 | `plugin.json` passed with `jsonschema` |
| YAML parsing | Four skill UI metadata files and three Claude agent frontmatters parsed successfully |
| Local Markdown links | Checked against packaged files |
| Actual CLI smoke check | In a temporary directory, ran `synthesize --help`, `import-text`, `chapters`, `chunk`, and `status` through the repository's executable wrapper and project Python. Produced two text chunks; original text hash unchanged; no audio files or provider requests. |

Schema/YAML validation used temporary `uv --no-project` dependencies; the repository's dependency files were not changed. The package's own validator uses the Python standard library. Its tests validate package structure rather than source truth or host behavior.

## Limits and next-use checks

- Official host documentation and the installed Codex command help were inspected. Codex CLI installation and enabled configuration were verified during release preparation; installed skill files were read from the plugin cache. Automatic discovery in an already running desktop chat remains a host integration check.
- Claude Code is unavailable on this machine. Native `claude plugin validate` and agent discovery must be checked on a machine with that client; the README gives the commands.
- Production `synthesize` and `finalize` were not run for this packaging task. An actual episode must still pass CLI status, ordered chapter/segment checks, codec/duration checks, full-file decoding, and the listening checks the host can perform.
- A successful schema check or bounded agent simulation cannot guarantee future factual accuracy, accessibility, or listening quality. Reinspect original sources and audit the finished manuscript for every episode.
