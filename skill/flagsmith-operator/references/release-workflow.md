# B1.2 Release and rollout

Goal: get a feature to more users in controlled steps, with a way back. Offer only the mechanisms below.

## Pick the mechanism (they are different things)

| Mechanism | What it is | CLI route |
|---|---|---|
| Environment default | on or off for everyone in one environment | `flag enable\|disable NAME` |
| Segment override | on only for users in a segment | `flag enable NAME --segment ID` |
| Variant weights | traffic split between variants of a **multivariate** flag | `flag update NAME --weight key=percent ...` |
| Percentage via segment | a segment whose rule is a percentage split | the segment rule JSON is **not documented** in the CLI reference (see below) |

Variant weights and a percentage-split segment are NOT the same. Do not describe one as the other.
"Release to 10 percent" on a plain on/off flag means a percentage-split segment (or a multivariate flag
with weights if the user already has one). Ask which they have if unclear.

## Percentage split via segment: what is known

- Flagsmith documents a `% Split` segment rule operator. It buckets an identity deterministically by its id.
  Raising the percentage keeps identities already included; lowering it removes some.
- The user must be identified in the SDK, or no segment override applies and they get the environment default.
- The exact rule JSON accepted by `segment create --rules` is not in the official CLI reference.
  Never hand-write it. Either (a) copy the shape from `flagsmith segment get EXISTING --json` of a segment
  that already uses a split, or (b) tell the user to create the split segment in the dashboard, then
  target it by id. If neither is possible, stop and say what is missing.

## Staged rollout loop (one approved step at a time)

1. Preflight. Production or unknown environment: say so and warn.
2. Read the state: `flag get NAME`, `flag list --feature NAME` (overrides in priority order).
3. Propose the steps, for example 10, 25, 50, 100 percent, and what to watch between steps (error rate,
   support tickets). Metrics are outside the CLI; the user decides when to continue.
4. For step N only:
   - `python scripts/snapshot.py --feature NAME --operation flag.update --segment ID --change "..." --command "..."`
   - show the plan block, wait for the yes
   - after approval, apply the one command (for a segment override: `flagsmith flag enable NAME --segment ID --yes`)
   - `python scripts/verify_change.py --feature NAME --segment ID --expect-enabled true ...`
5. Stop and report. Ask before the next step; the previous approval does not carry over.
6. After the user approves rollback, run `flagsmith flag disable NAME --yes` for the same target. Say whether
   `restore.py` can do it (`restorable=true`) or whether it is a manual command.

## Re-weight variants (multivariate only)

After approval: `flagsmith flag update NAME --weight hero=25 --weight sub=75 --yes` (by key or id; percentages should total 100).
Read the current weights first with `feature get NAME`. Add `--segment ID` to weight one segment's override.

## Segment priority

Segment overrides are evaluated top to bottom and the first match wins. `flag update NAME --segment ID --priority 0`
moves an override to the front. Show the order before and after with `flag list --feature NAME`.

## Gotchas

- Production gets the extra warning every step, not only the first.
- Do not create or edit segments without approval; a wrong rule can expose a feature to everyone.
- Never promise exact traffic numbers; percentage splits are statistical.
