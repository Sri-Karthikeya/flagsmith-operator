# B1.1 Feature flags and remote values

Two layers. Do not mix them up when you explain:

- **Feature** = the definition, shared by the whole project (name, description, archived or not, variants). Commands: `feature ...`.
- **Flag** = that feature's state and value in ONE environment (on or off, value). Commands: `flag ...`.

Creating a feature does not decide what production sees. State and value are set per environment with `flag ...`.

## Read (no approval needed)

```
flagsmith flag list --jq 'map({feature: .feature, enabled: .enabled})'
flagsmith flag get NAME --jq '{enabled, value}'
flagsmith feature get NAME
flagsmith feature list --include-archived --jq '(.[] | .name)'
```

Filters are Unverified (see cli-quickref.md). Say which environment you read from. Show only the rows asked for.

## Create a feature

1. Run preflight. Confirm the project.
2. Check the name is free: `feature list --include-archived` (archived names still exist).
3. Plan (approval needed; creating is low impact but still a write):
   `flagsmith feature create NAME --description "..." [--value "..."] [--enabled] --yes`
   Default is off. Do not pass `--enabled` unless the user asked.
4. Verify: `feature get NAME`, then `flag get NAME` in the target environment.
5. Report. Undo: archive with `feature update NAME --archive` (the CLI documents it; undo is not live-tested).

## Enable, disable or change a value

1. Preflight, with `--expect-environment` if the user named one.
2. Read the current state: `flag get NAME`.
3. Snapshot and plan in one step:
   `python scripts/snapshot.py --feature NAME --operation flag.disable --change "disable NAME" --command "flagsmith flag disable NAME --yes"`
4. Show the plan block. Wait for the explicit yes.
5. Apply exactly one command:
   - `flagsmith flag enable NAME --yes` or `flagsmith flag disable NAME --yes`
   - `flagsmith flag update NAME --value "text" --yes` (type is inferred)
   - `flagsmith flag update NAME --value 10 --type integer --yes` (force `string`, `integer` or `boolean`)
6. Verify: `python scripts/verify_change.py --feature NAME --expect-enabled false --audit-request "..." --audit-change "..." --audit-approval "explicit yes"`
   For a value use `--expect-value 10`.
7. Report using the format in SKILL.md.

## Overrides

Add `--segment ID` or `--identifier ID` to target an override instead of the environment default
(`flag enable|disable|update|get`). Add CLI `--yes` only after approval; pass the same target option
to `snapshot.py` and `verify_change.py`.
List a feature's overrides with `flag list --feature NAME` (segment overrides in priority order)
or `flag list --feature NAME --identities`. Identity overrides win over segment overrides, which win over the
environment default.

## Gotchas

- Setting a value does not turn the flag on. Enabled and value are independent.
- A value change for a flag the app reads as a boolean can break the app. Ask what type the app expects.
- Remote config values are strings unless typed; use `--type` when the type matters.
- If the CLI says the instance is too old or the environment needs change requests, stop (safety-rules.md).
