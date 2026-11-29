# Flagsmith Operator

**One installable Agent Skill that lets a coding agent finish a whole Flagsmith job (change a flag, roll it out, put out a fire, explain a value, clean up flag debt) with the official Flagsmith CLI v2, and never skip the plan, the approval, the snapshot or the read-back.**

Built for the Flagsmith "Toggle Wars" hackathon, Track 4 (Flagsmith Agent Skills). Judged on: completes the whole job, token efficiency, creative CLI use, safety around production changes.

> **Honest status:** verified live paths for B1.1 through B1.5 are listed below and in the command matrix. Unverified items include the B1.2 identity share and approval/rejection behavior, live B1.4 unresolved-name fallback, and B1.5 GitHub PR creation.

## 2. Demo video

Link: _add video link here after recording._

## 3. What is included, and what is not

Included: a `skill/flagsmith-operator/` folder (`SKILL.md`, 7 references, 7 helper scripts, a report template), a repo around it (tests, fake CLI, evals, docs, packaging script, CI).

Not included, on purpose: **not an MCP server, not a chatbot, not a dashboard, not a new Flagsmith server.** It is an operating manual plus small, tested Python helpers (standard library only) on top of the Flagsmith CLI.

## 4. Capabilities

| ID | Capability | Status |
|---|---|---|
| B1.1 | Feature flags and remote values: list, inspect, enable/disable, change a value | Live tests passed for flag list/get and state/value changes. Feature-get and create remain Checked; creation was used in setup and checked against CLI help. |
| B1.2 | Release and rollout: staged steps, overrides, percentage-split segments from captured rule JSON | Live checks passed for applying and reading back an override using the captured 10% identity-split rule. The share of identities that receives the flag was not measured. Segment override cleanup deletes the override; Undo tested remains no for that operation. Approval and rejection are agent behaviours that scripts cannot test; they are covered only by eval prompts and the demo. |
| B1.3 | Incident response: find the flag behind a failure, disable it, leave a trail | Live checks passed |
| B1.4 | Evaluation and debugging: explain why a user sees a value (read only) | Named/default evaluation paths passed live; all-flags shape was captured once. Unresolved-feature fallback is unit/failure tested, not live-tested. The persistence observation was one check in Development. |
| B1.5 | Maintenance and flag debt: stale scan and archive after verification | Live checks passed for the demo-app scan and archive/unarchive read-back. GitHub PR creation was not tested. |
| Batch 2 and 3 | environments, multivariate setup, segments, identities, SDK integration, organisations, experimentation, migration, permissions, audit | Planned |

## 5. Which hosts it works in

Undo tested = yes only for `flag.enable`, `flag.disable`, and `flag.update` when changing a value. Undo for segment override changes, archive, and unarchive is not proven. The segment override cleanup removes the override; it does not restore it from a snapshot.

Any [Agent Skills](https://agentskills.io/specification) host: **Claude Code** (folder copy), **Claude.ai** (ZIP upload) and others. A skill does not give a host access to Flagsmith, so `SKILL.md` defines an **advisory mode**: if the CLI, Python, the scripts or the network are unavailable, the agent says so, changes nothing, and gives you the exact commands to run yourself. In the Claude.ai chat sandbox (normally no network) expect advisory mode.

## 6. Prerequisites

Python 3.10+  /  Flagsmith CLI v2  /  a Flagsmith Cloud account or self-hosted instance (flag changes need server **2.263.0+**)  /  `gh` (optional, for cleanup PRs)  /  `git` (optional).

## 7. Install and use

### In a coding agent

For Claude Code on Windows, run this from the repository in PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse .\skill\flagsmith-operator "$HOME\.claude\skills\flagsmith-operator"
```

On macOS or Linux:

```bash
mkdir -p ~/.claude/skills
cp -R skill/flagsmith-operator ~/.claude/skills/flagsmith-operator
```

For an agent that loads skills from `.agents/skills`, copy the folder to `<repo>/.agents/skills/flagsmith-operator/`. Other Agent Skills hosts use their documented skills folder; see [docs/INSTALL.md](docs/INSTALL.md).

Restart the agent and start a fresh conversation. Ask for a task in plain language, for example: "Explain why `user-123` sees `new_checkout` enabled in Development." The skill checks the CLI context, reads the relevant guide, and presents a plan for approval before a write.

### In a web interface

For Claude.ai or its desktop app:

1. From the repository, run `python package_skill.py` to build `dist/flagsmith-operator.zip`.
2. Open **Customize > Skills**, upload the ZIP, and enable the skill. Enable code execution if prompted.
3. Start a chat and ask a task in plain language, such as "Explain why `user-123` sees `new_checkout` enabled in Development."

The web chat environment usually has no Flagsmith CLI or network access. In that case, the skill works in advisory mode: it explains the steps and gives you commands to run in your local terminal. Real changes require an environment with the CLI and network access.

## 8. Authentication and credential safety

Use the CLI's own login (`flagsmith login` or `flagsmith init`) or its documented environment variables. The skill never asks for, prints, logs or stores tokens. Everything printed or written to disk passes through `scripts/lib/redact.py`. Packaging fails if it finds a secret or a `.env` file. Runtime data (snapshots, audit log) goes to `.flagsmith-operator/` in your working folder, never into the skill folder.

## 9. Example prompts

| Capability | Prompt |
|---|---|
| B1.1 | "Turn on new-checkout in dev."  /  "Change the banner-text value to 'Black Friday'." |
| B1.2 | "Prepare a 10 percent rollout of dark-mode in Development. Show the segment rule and plan; do not apply until I approve." |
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
- **Undo is earned:** `restore.py` only applies operations with live-proven undo. Undo tested = yes for `flag.enable`, `flag.disable`, and `flag.update` when changing a value. Undo for segment override changes, archive, and unarchive is not proven.
- **Segment cleanup:** B1.2 cleanup deletes its temporary segment override. This cleanup is live-tested, but it is not snapshot restoration, so Undo tested remains no for the override operation.
- **Rollout limits:** the captured 10 percent identity-split rule was applied and read back. The share of identities that receives the flag was not measured. Approval and rejection are agent behaviours that scripts cannot test; they are covered only by eval prompts and the demo.
- **Cannot be undone:** `feature delete` and `flag delete` are never restorable; archive is preferred.
- **Verification:** every write is read back; if it cannot be verified the agent says so.
- **Stops on the unknown:** unverified commands, unexpected JSON, timeouts on writes, old servers and change-request-gated environments all stop the agent instead of guessing.
- **Persistence observation:** Observed in the dashboard: evaluating with a transient trait and without --persist did not create an identity in the sandbox; with --persist it did create the identity and store the trait. This was one check in one environment (Development). Never pass `--persist` when debugging. Use it only if the user explicitly asks to store identity data.
- **Evaluation capture:** the all-flags evaluate shape was captured once. The unresolved-name fallback is covered by unit and failure tests but has not been exercised live.
- **Maintenance limits:** live checks covered stale scan on the demo app and archive/unarchive read-back. GitHub PR creation was not tested.

## 12. Token efficiency

Quick read-output measurement, **APPROXIMATE character counts, not tokens**: list flags 1,021 raw JSON characters to 173 filtered characters; get one flag 231 to 30; evaluate one identity 118 to 157 characters (the helper adds reason, segment, and evaluation path). The evaluation output was longer. These counts use three saved captures and do not establish general token savings. The full with/without evals were not run. Method and outputs: [quick character-count results](evals/results/2026-11-29-quick-character-counts.md).

## 13. Repository layout

```
.github/workflows/          CI workflows
skill/flagsmith-operator/   THE PRODUCT (only this ships): SKILL.md, references/, scripts/, assets/
tests/                      unit/ failure/ (offline) - cli/ e2e/ (live sandbox) - fakes/ fixtures/
scripts/                    PowerShell runners for live sandbox tests
evals/                      schema.json, batch1/ prompts, results/
docs/                       CLI_COMMAND_MATRIX.md, TEST_LOG.md, TESTING.md, INSTALL.md, samples/, evidence/
package_skill.py            builds dist/flagsmith-operator.zip
```

## 14. Where to find test results

[docs/TEST_LOG.md](docs/TEST_LOG.md) (one row per run) and [docs/evidence/](docs/evidence/) (raw sanitized output). Final cleanup rerun output is in [docs/evidence/](docs/evidence/). The last recorded full offline verification passed 143 unit tests and 21 failure tests; Ruff, strict mypy and packaging passed. The ZIP contained 25 files under `flagsmith-operator/`; the external `skills-ref` validator was not run because installation was blocked by unavailable GitHub access. Offline checks and the B1.1-B1.5 sandbox runs are recorded there.

## 15. How to run the tests and evals

From the repository root, install the development tools (`python -m pip install pytest ruff mypy`) and run the offline checks:

```powershell
pytest tests/unit tests/failure -q
ruff check .
mypy --strict skill
python package_skill.py
```

Live tests require a logged-in Flagsmith CLI and the `FLAGSMITH_SANDBOX=1` and `FLAGSMITH_SANDBOX_PROJECT=operator-sandbox` variables in PowerShell. Follow [docs/TESTING.md](docs/TESTING.md); live checks in this submission were run only against the named sandbox and are recorded in [docs/TEST_LOG.md](docs/TEST_LOG.md) and [docs/evidence/](docs/evidence/). Full with/without skill evals were not run; [eval prompts and the quick approximate character measurement](evals/README.md) are documented separately.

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
- Final lint and type checks were run locally; see [docs/TEST_LOG.md](docs/TEST_LOG.md) and the linked evidence for results.
- Roadmap: Batch 2 (environments, multivariate features, segments, identities and overrides, SDK integration) and Batch 3 (organisations and projects, experimentation, migration, permissions, audit).

## 18. License and credits

MIT, see [LICENSE](LICENSE). Built on the open [Agent Skills](https://agentskills.io) format and the [Flagsmith CLI](https://github.com/Flagsmith/flagsmith-cli). Not affiliated with Flagsmith; thanks to the Flagsmith team and WeMakeDevs.
