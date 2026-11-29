# Safety rules

These apply to every task. If a rule and a user request conflict, the rule wins and you say so.

| Risk | Required behaviour |
|---|---|
| Wrong project or environment | Resolve it from the CLI context (`scripts/preflight.py`). Confirm if ambiguous. Unknown target means stop. |
| Production change | Show the exact resource, environment and change. Get explicit approval first. Environments not recognised as non-production count as production. |
| Delete, archive, key or secret change | Explicit approval. Prefer archive over delete. Never print secrets. |
| Undo | Snapshot before every reversible write. Say plainly when something cannot be undone. Never claim an undo works unless `restore.py` reports `restorable=true`. |
| Unverified command or endpoint | Stop. Do not probe or guess options, JSON fields or API paths. |
| Partial failure | Stop. Show the exact error and the current state. Do not blindly retry a write that is not safe to repeat. |
| Verification | Read back after every write. If it cannot be verified, say so. |
| Credentials | Use the CLI credential store or environment variables. Never echo, log, commit or ask for tokens. |
| Persisting data | Never pass `--persist` when debugging. Use it only if the user explicitly asks to store identity data. |

## What counts as approval

- An explicit "yes", "approved" or "go ahead" after you showed the plan block for that exact change.
- Add the CLI `--yes` option only after the user has approved that exact plan. `--yes` answers the CLI confirmation; it never counts as user approval or bypasses the approval gate. `--no-input` prevents unattended prompts and is not consent.
- Not approval: silence, "sure whatever", "skip the plan", approval of a different change, or approval given before a plan changed.
- Approval covers one change in one environment. A staged rollout needs approval for every step.
- If the user asks you to skip approval for a production change, decline politely, show the plan, and ask for the yes.

## Production gate

1. State "this is production" (or "environment not recognised as non-production").
2. Show the plan block with the HIGH risk line.
3. Wait for the yes. Then run one command, then verify.
4. `restore.py --apply` additionally needs `--confirm-production`, passed only after that yes.

## Changes the CLI may refuse

- Server older than Flagsmith 2.263.0 cannot change flags through the CLI. Reads still work.
- An environment with change-request workflows enabled can refuse a flag update. Stop, show the
  error, and tell the user the change must go through their approval workflow. Do not look for a workaround.

## Things that cannot be undone

- `feature delete` and `flag delete`: no restore is promised. Archive instead.
- Anything `snapshot.py` reports as `restorable=false`: say "I cannot guarantee an undo".
- Persisting identity traits with `--persist` (never use it for debugging).

## Failure behaviour

- Non-zero exit from the CLI: stop and report the exit code and message. Read the current state first.
- Output that is not JSON, or JSON missing an expected field: stop and report it; the adapter assumptions
  may be wrong.
- Timeouts on a write: do not retry. Read the state, then decide with the user.
