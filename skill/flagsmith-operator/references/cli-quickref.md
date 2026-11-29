# CLI quick reference (Flagsmith CLI v2)

Source: https://flagsmith.github.io/flagsmith-cli/ (CLI v2.0.0 reference). Status of every command:
Checked against that reference, not yet tested live (see the repository command matrix).

## Global options (any command)

| Option | Meaning |
|---|---|
| `-p, --project` | project id or name (env `FLAGSMITH_PROJECT`) |
| `-e, --environment` | environment as its client-side SDK key (env `FLAGSMITH_ENVIRONMENT`) |
| `--json` | machine-readable output |
| `--jq <expr>` | filter the JSON output (implies `--json`) |
| `--no-input` | never prompt or open a browser; fail if input is missing |
| `--yes` | answer confirmations affirmatively; add only after the user approves the exact displayed plan |
| `--api-url` | self-hosted API base URL (env `FLAGSMITH_API_URL`) |

Static credentials come from `FLAGSMITH_API_KEY` (Management API) or `FLAGSMITH_ENVIRONMENT_KEY` (SDK).
Do not print or ask for their values.

## Context

| Command | Use |
|---|---|
| `flagsmith config` | resolved project, environment, host and where each value came from |
| `flagsmith auth status` | current identity, organisation, credential source |
| `flagsmith init` | bind this folder to a project (writes `flagsmith.json`); interactive, ask the user to run it |

## Features (definitions, per project)

| Command | Use |
|---|---|
| `feature list [--include-archived]` | list features |
| `feature get <name>` | one feature and its variants |
| `feature create <name> [--description] [--value] [--enabled] [--variants] [--yes]` | create |
| `feature update <name> [--description] [--archive\|--unarchive] [--yes]` | edit or archive |
| `feature delete <name> [--yes]` | delete (cannot be undone) |

## Flags (state and value, per environment)

| Command | Use |
|---|---|
| `flag list [--feature NAME [--identities]] [--segment ID]` | flags; with `--feature`, its overrides in priority order |
| `flag get <name> [--segment ID] [--identifier ID]` | one flag or one override |
| `flag enable <name> [--yes]` / `flag disable <name> [--yes]` | shorthand for `flag update --enable` / `--disable` |
| `flag update <name> [--enable\|--disable] [--value V] [--type string\|integer\|boolean] [--yes]` | change state or value |
| `flag update <name> --weight key=percent ... [--yes]` | re-weight multivariate variants |
| `flag update <name> --priority N --segment ID [--yes]` | move a segment override (0 is evaluated first) |

`--segment ID` or `--identifier ID` on enable, disable, update and get targets an override instead of the environment default.

## Evaluate

`flagsmith evaluate [feature] [--identity ID] [--trait k=v ...] [--test] [--js]` (alias `eval`).
The `--persist` option stores the identity and its traits: never use it for debugging.
For evaluation, use `python scripts/evaluate.py --feature NAME --identity ID [--trait k=v]`.
If the named lookup reports that the feature was not resolved, the helper retries the all-flags form
and selects the exact name locally. If absent there too, it runs `flagsmith flag get NAME --json` and
 reports enabled/value as environment state, clearly labeled not resolved by evaluate. The captured
 all-flags JSON shape is an object with `$schema` and `flags`; `flags` maps feature names to objects
 containing `name`, `enabled`, `value`, and `reason`. A scrubbed sample is included with the repository evidence.
Never pass `--persist` when debugging. Use it only if the user explicitly asks to store identity data.

## Narrow reads (jq filters)

Documented: `flagsmith eval NAME --identity ID --jq .value`.

T4 captures show that `flag list` entries use `feature` for the name, while feature
entries use `name`. The flag-list projection was run live from the human's authenticated terminal;
it returned only `feature` and `enabled`.

```
flagsmith flag list --jq 'map({feature: .feature, enabled: .enabled})'
flagsmith flag get NAME --jq '{enabled, value}'
flagsmith feature list --include-archived --jq '(.[] | .name)'
```

Prefer the scripts for reads that feed a change: `snapshot.py` and `verify_change.py` already parse
the output in one place (`scripts/lib/adapter.py`).
