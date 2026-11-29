# Flagsmith Operator

**One installable Agent Skill that lets a coding agent finish a whole Flagsmith job (change a flag, roll it out, put out a fire, explain a value, clean up flag debt) with the official Flagsmith CLI v2, and never skip the plan, the approval, the snapshot or the read-back.**

Built for the Flagsmith "Toggle Wars" hackathon, Track 4 (Flagsmith Agent Skills). Judged on: completes the whole job, token efficiency, creative CLI use, safety around production changes.

> **Honest status:** live sandbox checks have passed for B1.1, B1.2, B1.3, and the tested B1.4 evaluation paths. The all-flags evaluation response shape is now captured live, and the unresolved-feature fallback has passing offline tests. Its unresolved-name branch has not yet been exercised live. See [Where to find test results](#14-where-to-find-test-results).

## 2. Demo video

Link: _placeholder, to be added after recording._ Script: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## 3. What is included, and what is not

Included: a `skill/flagsmith-operator/` folder (`SKILL.md`, 7 references, 7 helper scripts, a report template), a repo around it (tests, fake CLI, evals, docs, packaging script, CI).

Not included, on purpose: **not an MCP server, not a chatbot, not a dashboard, not a new Flagsmith server.** It is an operating manual plus small, tested Python helpers (standard library only) on top of the Flagsmith CLI.

## 4. Capabilities

| ID | Capability | Status |
|---|---|---|
| B1.1 | Feature flags and remote values: list, inspect, create, enable/disable, change a value | Live checks passed; see matrix for covered commands |
| B1.2 | Release and rollout: staged steps, overrides, variant weights; percentage-split segments only from real rule JSON | Partial live checks passed; approval flow and exact 10% distribution remain unverified |
| B1.3 | Incident response: find the flag behind a failure, disable it, leave a trail | Live checks passed |
| B1.4 | Evaluation and debugging: explain why a user sees a value (read only) | Partial live checks passed; unresolved-feature fallback passes offline tests, all-flags JSON capture pending |
| B1.5 | Maintenance and flag debt: stale-flag report, removal PR, archive after merge | Not yet tested live |
| Batch 2 and 3 | environments, multivariate setup, segments, identities, SDK integration, organisations, experimentation, migration, permissions, audit | Planned |

## 5. Which hosts it works in

Any [Agent Skills](https://agentskills.io/specification) host: **Claude Code** (folder copy), **Codex** (`.agents/skills`), **Claude.ai** (ZIP upload) and others. A skill does not give a host access to Flagsmith, so `SKILL.md` defines an **advisory mode**: if the CLI, Python, the scripts or the network are unavailable, the agent says so, changes nothing, and gives you the exact commands to run yourself. In the Claude.ai chat sandbox (normally no network) expect advisory mode.

## 6. Prerequisites

Python 3.10+ · Flagsmith CLI v2 · a Flagsmith Cloud account or self-hosted instance (flag changes need server **2.263.0+**) · `gh` (optional, for cleanup PRs) · `git` (optional).

## 7. Install

```bash
# Claude Code
mkdir -p ~/.claude/skills && cp -R skill/flagsmith-operator ~/.claude/skills/flagsmith-operator

# Codex
mkdir -p ~/.agents/skills && cp -R skill/flagsmith-operator ~/.agents/skills/flagsmith-operator

# Claude.ai: build the ZIP, then Customize > Skills > upload
python package_skill.py      # writes dist/flagsmith-operator.zip
```

Details, Windows commands and caveats: [docs/INSTALL.md](docs/INSTALL.md).

## 8. Authentication and credential safety

Use the CLI's own login (`flagsmith login` or `flagsmith init`) or its documented environment variables. The skill never asks for, prints, logs or stores tokens. Everything printed or written to disk passes through `scripts/lib/redact.py`. Packaging fails if it finds a secret or a `.env` file. Runtime data (snapshots, audit log) goes to `.flagsmith-operator/` in your working folder, never into the skill folder.

## 9. Example prompts

| Capability | Prompt |
|---|---|
| B1.1 | "Turn on new-checkout in dev." · "Change the banner-text value to 'Black Friday'." |
| B1.2 | "Release dark-mode to 10 percent in production, then we will go higher." |
| B1.3 | "Checkout has been throwing errors since this morning. Find the flag behind it and switch it off." |
| B1.4 | "Why does user-123 see max-items = 5 but my test account sees 10?" |
| B1.5 | "Which flags look stale? Prepare the cleanup PR for legacy-export." |

## 10. How a request flows

1. Classify the task and run `scripts/preflight.py` (CLI v2, login, project, environment, server version).
2. Load only the one reference file that matches the task.
3. Read the current state with a narrow `--json --jq` filter or a script.
4. `snapshot.py` saves the previous state and prints a **plan block** (project, environment, resource, change, risk, undo, exact commands).
5. The agent shows the plan and waits for an explicit **yes**. Production or unknown environments are HIGH risk.
6. Run one documented command.
7. `verify_change.py` reads it back and compares expected with actual.
8. Report what changed, where, the verify line and the honest undo status; the audit log keeps the trail.

## 11. Safety model

- **Approval:** no write before an explicit yes for that exact change; staged rollouts need a yes per step; skipping approval is declined.
- **Target resolution:** the environment comes from the CLI context. Unknown or mismatched means stop. Names not clearly non-production are treated as production.
- **Snapshots:** the previous state is saved before every reversible write.
- **Undo is earned:** `adapter.RESTORABLE_OPERATIONS` starts **empty**. `restore.py` refuses to apply until an operation's undo has passed a live test. Until then the skill says "I cannot guarantee an undo".
- **Cannot be undone:** `feature delete` and `flag delete` are never restorable; archive is preferred.
- **Verification:** every write is read back; if it cannot be verified the agent says so.
- **Stops on the unknown:** unverified commands, unexpected JSON, timeouts on writes, old servers and change-request-gated environments all stop the agent instead of guessing.
- **Persistence observation:** Observed in the dashboard: evaluating with a transient trait and without --persist did not create an identity in the sandbox; with --persist it did create the identity and store the trait. This was one observation on one environment (Development). Never pass `--persist` when debugging. Use it only if the user explicitly asks to store identity data.

## 12. Token efficiency

Method (no numbers claimed yet): `--json` with `--jq` so only needed fields reach the agent; scripts print compact `key=value` lines and parse CLI JSON locally; one project and one environment at a time; the agent loads one reference file per task; no whole-list dumps. **Measured numbers will be added here after Codex runs the evals with and without the skill** ([evals/README.md](evals/README.md)).

## 13. Repository layout

```
skill/flagsmith-operator/   THE PRODUCT (only this ships): SKILL.md, references/, scripts/, assets/
tests/                      unit/ failure/ (offline) · cli/ e2e/ (live sandbox) · fakes/ fixtures/
evals/                      schema.json, batch1/ prompts, results/
docs/                       CLI_COMMAND_MATRIX.md, STATUS.md, TEST_LOG.md, TESTING.md, INSTALL.md, DEMO_SCRIPT.md, samples/, evidence/, drafts/
package_skill.py            builds dist/flagsmith-operator.zip
```

## 14. Where to find test results

[docs/TEST_LOG.md](docs/TEST_LOG.md) (one row per run) and `docs/evidence/` (raw output). Offline checks and the B1.1–B1.4 sandbox runs are recorded there. B1.5 and the remaining B1.2 undo checks are pending.

## 15. How to run the tests and evals

See [docs/TESTING.md](docs/TESTING.md). Short version: `python -m unittest discover -s tests/unit -t .` and `-s tests/failure`; live tests need `FLAGSMITH_SANDBOX=1` and `FLAGSMITH_SANDBOX_PROJECT`. Evals: [evals/README.md](evals/README.md).

## 16. How to add a capability

There is only ever one skill. A new capability adds files and never restructures anything:

1. `references/<domain>.md` with the playbook.
2. A script in `scripts/` only if a deterministic helper is truly needed; reuse `lib/`, change it only additively with tests.
3. One new row in the router table in `SKILL.md`.
4. Tests named `test_<domain>_*.py` in each test folder, and prompts in `evals/batchN/`.
5. A new section in `docs/CLI_COMMAND_MATRIX.md` and a row in the capability table above.
6. List it as supported only when its matrix rows are **Tested live**.

## 17. Known limitations and roadmap

- The official CLI docs do not show JSON field names. All guesses are listed in `scripts/lib/adapter.py` (`ASSUMPTIONS`) and must be checked against real output.
- Percentage rollouts through segments need rule JSON that the CLI reference does not document; the skill refuses to invent it.
- Some `--jq` filters in the references are unverified for the same reason.
- No metrics, error-rate or experiment data is read; rollout "watch" steps rely on the user.
- Linting and type checks (`ruff`, `mypy --strict`) were **not** run by the author (not installable in the build sandbox); CI runs them.
- Roadmap: Batch 2 (environments, multivariate features, segments, identities and overrides, SDK integration) and Batch 3 (organisations and projects, experimentation, migration, permissions, audit).

## 18. License and credits

MIT, see [LICENSE](LICENSE). Built on the open [Agent Skills](https://agentskills.io) format and the [Flagsmith CLI](https://github.com/Flagsmith/flagsmith-cli). Not affiliated with Flagsmith; thanks to the Flagsmith team and WeMakeDevs.
