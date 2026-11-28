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
| `--yes` | answer confirmations affirmatively; never add it without approval |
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
| `feature create <name> [--description] [--value] [--enabled] [--variants]` | create |
| `feature update <name> [--description] [--archive\|--unarchive]` | edit or archive |
| `feature delete <name>` | delete (cannot be undone) |

## Flags (state and value, per environment)

| Command | Use |
|---|---|
| `flag list [--feature NAME [--identities]] [--segment ID]` | flags; with `--feature`, its overrides in priority order |
| `flag get <name> [--segment ID] [--identifier ID]` | one flag or one override |
| `flag enable <name>` / `flag disable <name>` | shorthand for `flag update --enable` / `--disable` |
| `flag update <name> [--enable\|--disable] [--value V] [--type string\|integer\|boolean]` | change state or value |
| `flag update <name> --weight key=percent ...` | re-weight multivariate variants |
| `flag update <name> --priority N --segment ID` | move a segment override (0 is evaluated first) |

`--segment ID` or `--identifier ID` on enable, disable, update and get targets an override instead of the environment default.

## Evaluate

`flagsmith evaluate [feature] [--identity ID] [--trait k=v ...] [--test] [--js]` (alias `eval`).
The `--persist` option stores the identity and its traits: never use it for debugging.

## Narrow reads (jq filters)

Documented: `flagsmith eval NAME --identity ID --jq .value`.

The JSON field names of other commands are not in the official reference, so these filters are
**Unverified**. If one prints `null` or an error, run the same command once with `--json`, read the real
shape, tell the user, and do not guess again.

```
flagsmith flag list --jq '(.results? // .)[] | "\(.name) \(.enabled)"'
flagsmith flag get NAME --jq '{enabled, value}'
flagsmith feature list --include-archived --jq '(.results? // .)[] | .name'
```

Prefer the scripts for reads that feed a change: `snapshot.py` and `verify_change.py` already parse
the output in one place (`scripts/lib/adapter.py`).
