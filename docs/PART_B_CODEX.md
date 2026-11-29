# Flagsmith Operator, Part B: Machine Tasks for Codex

Give this document to a Codex agent on your own machine after Claude on the web has finished Part A and you have unzipped its repository. Codex does everything that needs a real CLI, a real Flagsmith sandbox, real test runs and git. Written 28 Nov 2026. Hackathon submissions close 29 Nov 2026, 8:00 PM IST.

## 0. How to use this document

1. Unzip `flagsmith-operator-repo.zip` from Part A into a folder, open a terminal there and run `git init` if there is no repository yet.
2. Save this document in the repo as `docs/PART_B_CODEX.md`.
3. Do the human setup in section 3. Codex must never handle your credentials.
4. Open Codex in the folder and send:

```
Read AGENTS.md, docs/STATUS.md, docs/CLI_COMMAND_MATRIX.md and docs/PART_B_CODEX.md completely. Run task T0 and report. Then work through the tasks in order, obeying the hard rules and stop conditions. Save the raw output of every test run in docs/evidence/, add a row to docs/TEST_LOG.md for each run, and keep docs/STATUS.md up to date. Do not mark anything Tested live without evidence.
```

## 1. Hard rules

1. Use ONLY the sandbox project named in `FLAGSMITH_SANDBOX_PROJECT`. Never touch another project or anything real. If the active project is different, stop.
2. Never read, print, log, store, commit or paste credentials or tokens. The human logs in. If a login is needed, stop and ask.
3. Never invent CLI commands, options, JSON fields or endpoints. The installed CLI's `--help` wins over the docs, and the docs win over Part A.
4. Never mark a command Tested live, or Undo tested, without the evidence in section 5.
5. Fix problems at the root: update the adapter, fixtures, filters, references and matrix together. Never weaken a test to make it pass.
6. Report failures plainly. A capability that fails is reported as failing.
7. Ask the human before: creating a GitHub repository, pushing, opening a PR on a real repository, installing software system-wide, or deleting anything outside the sandbox project and `.venv`.
8. Everything must work on Windows PowerShell.

## 2. Who does what

| Work | Claude web (Part A) | Codex (Part B) | Human |
| --- | --- | --- | --- |
| Write the skill, scripts, references, docs, README | yes | fixes only | reviews |
| Unit and offline failure tests | write and run | rerun and fix | confirms |
| Install the real CLI and capture its `--help` | tries | yes | none |
| Flagsmith login and sandbox project | no | no | yes |
| Capture real JSON, update adapter and fixtures | no | yes | none |
| CLI, e2e and failure tests on the sandbox | write only | run and fix | confirms |
| Undo tests and status updates | no | yes | confirms |
| Evals and token measurement | write prompts | run | confirms |
| Install in Codex and Claude Code | docs only | Codex yes, Claude Code if asked | confirms |
| Install in Claude.ai (ZIP upload) | no | no | yes |
| GitHub repo, CI, PR test | workflow file | run with approval | approves |
| Demo video and submission | script | dry run | records and submits |

## 3. Human setup before Codex starts

1. Have Python 3.10 or newer and Git. `gh` is optional but needed for the PR test.
2. Create a free Flagsmith Cloud account and a project named `operator-sandbox`, with two environments: `Development` and `Production`. The second is only a pretend production for testing the approval rule. It holds no real data.
3. Log in with the CLI's official method (for example `flagsmith login`) and check `flagsmith auth status`.
4. Set the sandbox variables with the exact project name:

```
$env:FLAGSMITH_SANDBOX='1'
$env:FLAGSMITH_SANDBOX_PROJECT='operator-sandbox'
```

`tests/cli` and `tests/e2e` refuse to run if either variable is missing or the active project differs.

## 4. What Part A should already contain

Task T0 checks this list: `AGENTS.md`, `README.md`, `pyproject.toml`, `package_skill.py`, `skill/flagsmith-operator/` (with `SKILL.md`, `references/`, `scripts/` and `scripts/lib/adapter.py`), `tests/` (`unit`, `failure`, `cli`, `e2e`, `fakes`, `fixtures`), `evals/batch1/`, and in `docs/`: `CLI_COMMAND_MATRIX.md`, `STATUS.md`, `TEST_LOG.md`, `TESTING.md`, `INSTALL.md`, `DEMO_SCRIPT.md`. If something is missing, list it and build it to the same standards: Python 3.10+, standard library only under `skill/`, `mypy --strict`, `ruff`, compact `key=value` output by default with `--json` optional, exit codes 0 success, 1 expected failure, 2 usage, 3 prerequisite missing, 4 CLI or network error.

## 5. Statuses and evidence

| Status | Meaning | Needs |
| --- | --- | --- |
| Unverified | Written from memory, notes or a guess | nothing |
| Checked | Found in the official reference or docs, or matches the installed CLI's `--help` | a source link or the saved help text |
| Tested live | Ran against the sandbox | the real output saved in `docs/samples/`, one failure case tried (bad name, wrong environment or not logged in), and the run saved in `docs/evidence/` with a row in `docs/TEST_LOG.md` |

**Undo tested** (for commands that change things): yes only when the previous state was restored through the skill's restore path and the read-back matched the original. Then, and only then, add that operation to `RESTORABLE_OPERATIONS` in `adapter.py`. A command with no native CLI route stays described in the Notes column ('needs API' or 'not supported').

Evidence convention: raw, scrubbed output of every test run goes in `docs/evidence/YYYY-MM-DD_<task>.txt`; real JSON outputs go in `docs/samples/`; every run gets one row in `docs/TEST_LOG.md` (date, who, what was run, result with counts, evidence file, notes). A reviewer must be able to open any status in the matrix, follow it to the sample and the evidence, and rerun the command.

## 6. Tasks

Do them in order. After each task save its evidence (section 5), add the row to `docs/TEST_LOG.md`, and update `docs/STATUS.md`. Do not move on until the exit criteria are met or you have escalated.

### T0. Check the repo and set a baseline

- Confirm the files in section 4 exist. Read `docs/STATUS.md`: note the ASSUMPTIONS list and the open questions.
- Create `.venv` and install `pytest`, `ruff` and `mypy`. Run `pytest tests/unit tests/failure -q`, `ruff check .`, `mypy --strict skill` and `python package_skill.py`.
- Exit: the baseline is recorded exactly. Differences from what Part A claimed are reported.

### T1. Install the Flagsmith CLI and capture its help

- Run `Get-Command flagsmith`. If it is missing, ask the human first, then use the official Windows installer from the CLI repository.
- Run `flagsmith --version` (it must be v2 or later) and `flagsmith --help`. Save the help text of every group and subcommand that Batch 1 uses in `docs/samples/help/`.
- Compare every command and option in the matrix with the help text. Fix any mismatch in the matrix, references, scripts and tests.
- Exit: every Batch 1 command is Checked, or its Notes say 'needs API' or 'not supported' with the reason.

### T2. Login and sandbox check (the human helps)

- Run `flagsmith auth status`, then `python skill/flagsmith-operator/scripts/preflight.py`.
- Exit: `ready=true`, the correct sandbox project and environment shown, and no token anywhere in the output.

### T3. Seed the sandbox

- Using only CLI commands, create in `Development`: `new_checkout` (off), `banner_text` (value `Welcome`) and `old_banner` (on). This also exercises the create commands.
- Ask the human to make one identity or segment override in the dashboard so that `user-123` with trait `plan=premium` evaluates differently from everyone else, unless the CLI can do it.
- Exit: the features are visible through the CLI. Note which steps needed the dashboard.

### T4. Capture real outputs and answer the open questions

- Run every Batch 1 read command with `--json` and save the scrubbed output in `docs/samples/`. Run every write command once in the sandbox and capture its output.
- Answer each open question in `STATUS.md` with evidence: enable syntax, JSON field names and value types, how the environment is chosen, how a percentage rollout works and its exact rule JSON, what `evaluate` reports, whether `--persist` stores identity data, what archive and unarchive return, the minimum server version and how to detect it.
- Exit: every open question is answered, or recorded as unanswerable with the reason.

### T5. Make the code match reality

- Update `scripts/lib/adapter.py` to the real shapes. Delete a line from its ASSUMPTIONS list only when evidence proves it.
- Replace each `*.example.json` fixture with a scrubbed real capture and rename it without `.example`.
- Run every `--jq` filter in the references. Each must return only the fields needed. Fix the ones that do not.
- Update `references/cli-quickref.md` and the router in `SKILL.md` if commands changed. Keep `SKILL.md` under 150 lines and each reference under 200.
- Rerun unit, failure, lint and type checks.
- Exit: the ASSUMPTIONS list is empty, or each remaining item has a stated reason; unit tests pass.

### T6. Run the live tests, one capability at a time

Order: B1.1, B1.2, B1.3, B1.4, B1.5. For each, run its tests in `tests/cli`, `tests/e2e` and `tests/failure` with the sandbox variables set. Fix failures at the root. After each capability, commit with the message `B1.x live-tested` and update the matrix.

Behaviours to prove:

- **B1.1.** List and get return compact output. Create then get matches. Enable, disable and value change work and keep the value type. A missing feature gives a clear error. A snapshot of the previous state is written before each write.
- **B1.2.** The snapshot records the original state. The plan names the target environment. Approving applies the change and the read-back matches. Rejecting changes nothing. Restore returns the exact original state. A write against `Production` is never applied without approval.
- **B1.3.** The scan finds the planned flag in `tests/fixtures/demo-app`. A built-up name is reported with lower confidence. Disabling happens only after approval, recovery is verified, and the report separates findings from assumptions.
- **B1.4.** Evaluating `user-123` with traits returns the expected value. `--persist` is never passed and nothing is stored on the identity afterwards. An unknown identity returns the default and says so.
- **B1.5.** The scan reports used and unused flags correctly. Built-up names lower confidence. Nothing is deleted automatically. Archive is refused until removal is confirmed. Unarchive restores the flag. Run the PR step only against a throwaway repository the human approves.

Exit per capability: all its tests pass on the sandbox, or each failure is recorded with its root cause.

### T7. Cross-cutting failure tests

Run and record: not logged in (the human logs out), wrong environment, invalid feature name, CLI not found (clean `PATH`), CLI older than v2 (simulate with the fake), network failure, secret removal on every output, restore with a missing snapshot, ambiguous project. Exit: each gives a clear message, loses no data and shows no secret.

### T8. Update the statuses

Apply section 5 to every matrix row. Update the README capability table and `STATUS.md`. Nothing may be claimed beyond its evidence.

### T9. Evals and token measurement

- Run each prompt in `evals/batch1/`, with the skill and (where possible) without it. Use Codex itself with the skill installed the way Codex's current skills documentation says (check it first). If skills cannot load there, follow `SKILL.md` by hand and label the run `manual-follow`. If the human also runs the prompts in Claude Code, record those results separately.
- For each run record: whole job completed (yes or no), steps, tool calls, input tokens, output tokens, approval gates respected, notes. Take token numbers from the tool's own usage report. If none exists, record output character counts and label them APPROXIMATE.
- Save raw logs in `evals/results/` and the summary in `docs/TEST_LOG.md`. Report numbers exactly as measured, even if the skill is not better. Never claim a saving that was not measured.
- Exit: every Batch 1 prompt has at least one run with the skill, and at least one capability has a with and without comparison.

### T10. Packaging and install checks

- Run `python package_skill.py`. List the ZIP and confirm `flagsmith-operator/SKILL.md` is at the root and that no tests, docs, evals, `.env`, `__pycache__` or secrets are inside.
- Try the Agent Skills reference validator, `skills-ref validate` (https://github.com/agentskills/agentskills/tree/main/skills-ref). If it cannot be installed, say so.
- Install the skill folder into Codex per its current docs and confirm it loads. Copy it to `$HOME/.claude/skills/flagsmith-operator` only if the human wants that, and never overwrite an existing folder.
- Check that `name` in the frontmatter equals the folder name and the description is at most 1024 characters.
- Exit: the ZIP is valid and the checks are recorded. The Claude.ai upload test is the human's.

### T11. Demo dry run

Follow `docs/DEMO_SCRIPT.md` step by step on the sandbox. Note every place where the demo would show a secret, a long dump, the wrong environment or a confusing step, and fix the skill or the script. Give the final prompt list and the expected dashboard state at each step. Exit: the whole story runs end to end once with no intervention except approvals.

### T12. Final checks and GitHub

- Search the working tree and the git history for token-like strings, `.env` files and local paths that reveal personal data. Fix anything found. If something leaked, tell the human at once.
- Rerun everything: `pytest -q` (unit and failure always; the sandbox suites with the variables set), `ruff check .`, `mypy --strict skill`, and the packaging check. Confirm `.gitignore` covers `.flagsmith-operator/`, `dist/`, `.venv/`, `.env` and `__pycache__/`.
- With the human's approval, create the public repository and push. CI (`.github/workflows/ci.yml`) must pass.
- Add section 7, 'Done by Codex', to `docs/STATUS.md`: tasks completed, results by capability, test counts, the status of every matrix row, token numbers and method, remaining assumptions, known limitations, and the manual steps left for the human.

## 7. Official sources (check before trusting anything)

| Source | URL |
| --- | --- |
| Installed CLI | `flagsmith ... --help` and `flagsmith --version` |
| Generated CLI reference | https://flagsmith.github.io/flagsmith-cli/ |
| CLI documentation | https://docs.flagsmith.com/integrating-with-flagsmith/CLI |
| CLI repository and releases | https://github.com/Flagsmith/flagsmith-cli |
| Management API Swagger (API fallback only) | https://api.flagsmith.com/api/v1/docs/ |
| Agent Skills specification | https://agentskills.io/specification |
| Hackathon page and rules | https://www.wemakedevs.org/hackathons/flagsmith |

Where sources disagree: installed CLI first, then the generated reference, then the docs. Record the disagreement in the matrix.

## 8. What is left for the human

- Log in to Flagsmith and create the sandbox project.
- Upload `dist/flagsmith-operator.zip` to Claude.ai, enable it, and run the host test and capability prompts from the Tester Guide. Record Full mode or Advisory mode honestly in `docs/TEST_LOG.md`.
- Test the install in Claude Code if wanted.
- Approve GitHub creation and pushes.
- Record the demo video, make sure no secret or token is visible, and submit before 29 Nov 2026, 8:00 PM IST.

## 9. Stop and ask the human when

- Any command would act on a project other than the named sandbox.
- A credential or token would have to pass through Codex.
- A needed CLI command does not exist and no documented API route is found.
- A test would delete or change data outside the sandbox.
- The same failure survives three honest fix attempts. Report the root cause and options instead of weakening tests.
- Time is short. Report which capabilities are fully verified; submit only those, and list the rest in the README as roadmap.

## 10. Definition of done for this phase

- Every Batch 1 capability is either fully verified (live tests green on the sandbox, matrix rows Tested live, undo proven or documented as not undoable) or listed as not verified with the reasons.
- The ASSUMPTIONS list in `adapter.py` is empty, or each remaining item has a stated reason.
- Lint, type, unit and packaging checks pass.
- No secrets in the tree or the git history.
- The ZIP builds and passes its checks.
- The README, matrix, `docs/TEST_LOG.md`, `docs/evidence/` and `docs/STATUS.md` all tell the same honest story.
