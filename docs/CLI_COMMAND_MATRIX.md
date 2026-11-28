# CLI command matrix

- CLI version installed: **v2.0.0** (`flagsmith --version`, captured in `docs/samples/help/version.txt`)
- Flagsmith instance tested: **none** (Part A has no live account)
- Last checked: **2026-11-28**, by Codex against the installed v2.0.0 help text and official pages
- Statuses: `Unverified` = not found in an official source; `Checked` = found in the official reference or README; `Tested live` = Codex only.
  **No row is Tested live yet.** "Undo tested" is `yes` only after Codex restores a state through the skill and the read-back matches.

Sources: [CLI reference](https://flagsmith.github.io/flagsmith-cli/) (R), [CLI docs page](https://docs.flagsmith.com/integrating-with-flagsmith/CLI) (D), [CLI README](https://github.com/Flagsmith/flagsmith-cli/blob/main/README.md) (M).

## Table

| ID | Capability | User asks | Exact command | Kind | Status | Undo tested | Notes |
|---|---|---|---|---|---|---|---|
| M01 | all | "which version / is the CLI v2?" | `flagsmith --version` | read | Checked (installed CLI) | n/a | Saved output: `docs/samples/help/version.txt` (`flagsmith version v2.0.0`). |
| M02 | all | "am I logged in?" | `flagsmith auth status` | read | Checked (R) | n/a | Shows identity, organisation, credential source. Exit code on logged-out is assumed non-zero (A10). |
| M03 | all | "which project and environment?" | `flagsmith config --json` | read | Checked (R) | n/a | "Shows the resolved context and where each value comes from." JSON field names not documented (A7). |
| M04 | B1.1 | list flags in this environment | `flagsmith flag list` | read | Checked (R) | n/a | `--feature NAME` lists that feature's segment overrides in priority order; add `--identities` for identity overrides; `--segment ID`. |
| M05 | B1.1, B1.3 | one flag's state | `flagsmith flag get NAME` | read | Checked (R) | n/a | `--segment ID` or `--identifier ID` shows an override. |
| M06 | B1.1 | list features | `flagsmith feature list` | read | Checked (R) | n/a | `--include-archived` includes archived features. |
| M07 | B1.1 | one feature and variants | `flagsmith feature get NAME` | read | Checked (R) | n/a | "Show a feature and its variants." |
| M08 | B1.1 | create a flag | `flagsmith feature create NAME [--description D] [--value V] [--enabled] [--variants @file]` | write | Checked (installed CLI) | no | `--description` is optional. Off by default. Creates the definition; environment state is per `flag` commands. |
| M09 | B1.1, B1.3 | turn a flag on | `flagsmith flag enable NAME` | write | Checked (R) | no | Documented as shorthand for `flag update --enable`. Both forms exist. Accepts `--segment`, `--identifier`. |
| M10 | B1.1, B1.3 | turn a flag off | `flagsmith flag disable NAME` | write | Checked (installed CLI) | no | Shorthand for `flag update --disable`; `--segment ID` and `--identifier ID` target overrides. |
| M11 | B1.1 | change a value | `flagsmith flag update NAME --value V [--type string\|integer\|boolean]` | write | Checked (R) | no | Type inferred unless `--type` is given. |
| M12 | B1.2 | override for one segment/identity | `flagsmith flag update NAME --enable --segment ID` / `--identifier ID` | write | Checked (R) | no | Targets the override instead of the environment default. `--priority N` moves a segment override (0 first). |
| M13 | B1.2 | re-weight variants | `flagsmith flag update NAME --weight key=PERCENT ...` | write | Checked (R) | no | Multivariate flags only; repeatable or comma-separated. |
| M14 | B1.2 | percentage-split segment | `flagsmith segment create NAME --rules @rules.json [--feature NAME]` | write | Checked (R), rule JSON Unverified | no | Reference shows `--rules` takes a file, `-` or inline JSON but not the rule tree shape. Never hand-write; see release-workflow.md. |
| M15 | B1.4 | evaluate as a user | `flagsmith evaluate [NAME] --identity ID [--trait k=v] ` | read | Checked (R) | n/a | Overlay traits are not persisted unless `--persist`. `--test` fails when the named flag is disabled. Alias `eval`. |
| M16 | B1.5 | archive a feature | `flagsmith feature update NAME --archive` | write | Checked (R) | no | `--unarchive` restores. Return value not documented. |
| M17 | B1.5 | unarchive | `flagsmith feature update NAME --unarchive` | write | Checked (R) | no | Candidate undo for M16 only after live test. |
| M18 | B1.5 | delete a feature | `flagsmith feature delete NAME` | delete | Checked (R) | no (never promised) | No undo promised, ever. |
| M19 | B1.1 | delete a segment or identity override | `flagsmith flag delete NAME (--segment ID | --identifier ID)` | delete | Checked (installed CLI) | no (never promised) | The CLI cannot delete the environment default flag state with this command; it only deletes an override. Not used by any workflow. |
| M20 | all | server too old? | GET `<api-url>/version` (unauthenticated) | read | Checked (package docs) | n/a | The CLI's source docs say it reads `/version`; the value may be a tag like `latest`, which means *unknown*, not old. |

## Questions the matrix had to settle

| Question | Answer from sources | Still open for Codex |
|---|---|---|
| `flag enable NAME` or `flag update NAME --enable`, or both? | Both. `enable` is documented as shorthand for `update --enable`; `disable` likewise. | Confirm identical results live. |
| Exact JSON field names for feature and flag state, value and value type? | **Not documented** in the reference or README. | Capture real output (`docs/samples/`) and fix `adapter.py` ASSUMPTIONS A1-A8, A12. |
| How are project and environment chosen, and what if none is set? | Options `-p/--project`, `-e/--environment` (the environment is given as its **client-side SDK key**), env vars `FLAGSMITH_PROJECT` / `FLAGSMITH_ENVIRONMENT`, `flagsmith.json` from `flagsmith init`, or `-c` for its path. `flagsmith config` shows the resolved values and their source. `--no-input` makes missing input fail. | Exact message when nothing resolves. |
| How does a percentage rollout work: variant weights or segment rules? | Two different things. Weights: `flag update --weight` on multivariate flags. Percentage targeting: Flagsmith's `% Split` segment operator (concept docs) used in a segment override. | The exact rule JSON for `segment create --rules`. |
| Does `evaluate` accept a feature name, and what does it report about segments and overrides? | Yes: `evaluate [feature]`. Resolved "for one user: segment overrides applied, variants allocated". v2.0.0 release notes: "Add reason, variant to eval output". | Real field names for reason and variant; whether it names the matching segment. |
| Does `--persist` store identity data? | Yes: "persist the identity and its traits instead of evaluating transiently". | none |
| What do archive and unarchive return? | Not documented. | Capture output. |
| Minimum server version for flag changes, and how detected? | **2.263.0** for `flag update`, `enable/disable`, `reorder`, `delete` (CLI README). Detected from the unauthenticated `/version` endpoint; unparseable values (e.g. `latest`) mean unknown. | Exact path and response body on cloud and self-hosted. |
| Change-request workflows? | The CLI source has a distinct error for an environment with change-request workflows enabled (flag update refused). | Exact message and exit code. |

## Command blocks

Each block: syntax, required inputs, options, output shape, `--jq` filter, verify command, undo, link. "Output shape: not seen yet" means no official source shows it.

### M05 `flag get`
- Syntax: `flagsmith flag get <feature> [--segment ID] [--identifier ID]`; required: feature name.
- Output shape: not seen yet (adapter assumes `name`/`feature.name`, `enabled`, `value`).
- `--jq`: `'{enabled, value}'` (Unverified). Verify with itself. Undo: n/a. [reference](https://flagsmith.github.io/flagsmith-cli/flag/get/)

### M04 `flag list`
- Syntax: `flagsmith flag list [--feature NAME [--identities]] [--segment ID]`.
- Output shape: not seen yet. `--jq`: `'(.results? // .)[] | "\(.name) \(.enabled)"'` (Unverified).
- Verify: n/a. Undo: n/a. [reference](https://flagsmith.github.io/flagsmith-cli/flag/list/)

### M09/M10/M11/M12/M13 `flag enable | disable | update`
- Syntax: `flagsmith flag enable <feature> [--segment ID | --identifier ID]`; `flagsmith flag update <feature> [--enable|--disable] [--value V] [--type T] [--segment ID] [--identifier ID] [--priority N] [--weight k=p]...`.
- Output shape: not seen yet. No `--jq` needed.
- Verify: `scripts/verify_change.py --feature NAME --expect-enabled ... [--expect-value ...]`. Undo: `flag enable|disable` + `flag update --value` back to the snapshot (not tested). Requires server >= 2.263.0. [update](https://flagsmith.github.io/flagsmith-cli/flag/update/), [enable](https://flagsmith.github.io/flagsmith-cli/flag/enable/)

### M06/M07/M08 `feature list | get | create`
- Syntax: see table. Output shape: not seen yet. `--jq`: `'(.results? // .)[] | .name'` (Unverified).
- Verify: `feature get NAME`, `flag get NAME`. Undo for create: `feature update NAME --archive` (not tested). [create](https://flagsmith.github.io/flagsmith-cli/feature/create/), [list](https://flagsmith.github.io/flagsmith-cli/feature/list/), [get](https://flagsmith.github.io/flagsmith-cli/feature/get/)

### M16/M17/M18 `feature update --archive | --unarchive`, `feature delete`
- Syntax: `flagsmith feature update <feature> --archive`; `flagsmith feature delete <feature>`.
- Output shape: not seen yet. Verify: `scripts/verify_change.py --kind feature --feature NAME --expect-archived true`.
- Undo: archive -> `--unarchive` (not tested). Delete: none. [update](https://flagsmith.github.io/flagsmith-cli/feature/update/), [delete](https://flagsmith.github.io/flagsmith-cli/feature/delete/)

### M15 `evaluate`
- Syntax: `flagsmith evaluate [feature] [--identity ID] [--trait k=v]... [--test] [--js] [--persist]`.
- Documented `--jq`: `.value` (single feature). Output shape beyond that: not seen yet.
- Verify: compare with `flag get`. Undo: n/a (read only without `--persist`). [reference](https://flagsmith.github.io/flagsmith-cli/evaluate/)

### M02/M03 `auth status`, `config`
- Syntax: no inputs. Output shape: not seen yet. Used by `scripts/preflight.py`. [auth status](https://flagsmith.github.io/flagsmith-cli/auth/status/), [config](https://flagsmith.github.io/flagsmith-cli/config/)

### M14 `segment create`
- Syntax: `flagsmith segment create <name> [--rules @file|-|JSON] [--description D] [--feature NAME]`.
- Output shape and rule tree: not seen yet. Not used by any script. Verify: `segment get NAME --json`. Undo: `segment delete` (not covered). [reference](https://flagsmith.github.io/flagsmith-cli/segment/create/)
