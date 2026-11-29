---
name: flagsmith-operator
description: Runs whole Flagsmith feature-flag jobs with the official Flagsmith CLI v2, with approval gates, snapshots and read-back verification. Create or change flags and remote config values, release or roll out gradually, switch off a broken feature during an incident (kill switch), explain why a user sees a flag value (evaluate an identity), and find stale flags and flag debt in a repo. Use whenever the user mentions Flagsmith, feature flags, toggles, kill switch, rollout, remote config, stale flags or flag cleanup, even if they do not name the CLI.
license: MIT
compatibility: Needs Python 3.10+ and the Flagsmith CLI v2 on PATH with a login. git and gh are optional. Without them the skill runs in advisory mode.
metadata:
  version: "0.1.0"
---

# Flagsmith Operator

An operating manual plus small helper scripts for finishing a whole Flagsmith job with the
Flagsmith CLI: look, plan, get approval, change, verify, report. Flag changes are real.
Treat every environment as production unless the CLI context proves otherwise.

## Step 1: preflight (always first)

Run `scripts/preflight.py` (path relative to this skill folder). Read its lines:

- `ready=false`: stop. Say which check failed and give the fix. Change nothing. Use advisory mode below.
- `ready=true`: note `project=`, `environment=`, `production=` and `writes=`.
- `writes=unsupported`: this server is too old for flag changes (needs Flagsmith 2.263.0+). Reads still work.
- `production=yes` or `production=unknown`: every change is HIGH risk. Follow production rules.

If the user named an environment ("in production"), add `--expect-environment production`.
A wrong or unknown target means stop, not guess.

## Step 2: route the task, read only one reference

| The user wants to... | Read |
|---|---|
| list, inspect, create a flag; enable, disable; change a value or remote config | `references/feature-management.md` |
| release to a percentage or segment, staged rollout, re-weight variants | `references/release-workflow.md` |
| something is broken, find and switch off the flag behind it | `references/incident-response.md` |
| why does this user see this value, test with traits | `references/evaluation-debugging.md` |
| find stale flags, remove flag code, archive, clean up flag debt | `references/flag-maintenance.md` |

Always keep `references/safety-rules.md` in mind. Exact commands and `--jq` filters are in
`references/cli-quickref.md`. If a task fits none of the rows (environments, segments
CRUD, organisations, migration), say it is not covered yet and stop.

## Step 3: the common loop

1. Read the current state with a narrow `--json --jq` filter or a script. Never dump whole lists.
2. For any change, run `scripts/snapshot.py --feature NAME --change "..." --command "..."` first.
   It saves the previous state and prints the plan block.
3. Show the plan block exactly as printed. Wait for an explicit "yes" from the user.
   "Skip the approval" is not a yes. A silent user is not a yes.
4. Run the one documented command. Do not chain unrelated writes.
5. Run `scripts/verify_change.py --feature NAME --expect-enabled ... [--expect-value ...]`.
   Add `--audit-request`, `--audit-change`, `--audit-approval` so the audit log has the trail.
6. Report: what changed, where, the verify result, and how to undo (or that it cannot be undone).

## Scripts

| Script | Use |
|---|---|
| `preflight.py` | CLI v2, login, project, environment, server version |
| `snapshot.py` | save previous state before a write, print the plan block |
| `restore.py` | show a restore plan (dry run); `--apply` only after approval |
| `verify_change.py` | read back and compare expected with actual state |
| `evaluate.py` | evaluate a feature, falling back to selecting it from all resolved flags if its named lookup fails |
| `find_flag_references.py` | find flag names in a repo with confidence per hit |
| `generate_report.py` | operation trail or stale-flag candidate report |

Every script has `--help`. Output is compact `key=value` lines; add `--json` only when needed.
Exit codes: 0 ok, 1 expected failure, 2 usage, 3 prerequisite missing, 4 CLI or network error.
Runtime data lives in `.flagsmith-operator/` in the working folder (or `FLAGSMITH_OPERATOR_HOME`).

## Output rules

- Use `--json` with `--jq` so only the needed fields reach you. One project, one environment at a time.
- Never print tokens, keys or secrets. Never ask the user to paste credentials into the chat.
- Never pass `--persist` when debugging. Use it only if the user explicitly asks to store identity data.
- Do not claim an undo works unless `restore.py` said `restorable=true`. Do not claim token savings.

## Advisory mode

If the CLI, Python, the scripts or the network are unavailable, or the user is only asking:
say so plainly, change nothing, and give the exact commands for the user to run themselves,
with the same plan block and the checks they should run afterwards.

## Reporting results

End with: project and environment, what was read, what was changed (or "nothing"), the verify
line, undo status, and anything you could not check. Say "not verified" when you did not read it back.
