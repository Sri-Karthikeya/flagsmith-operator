# CLI command matrix

- CLI version installed: **v2.0.0** (`flagsmith --version`, captured in `docs/samples/help/version.txt`)
- Flagsmith instance captured: **operator-sandbox / Development** (human-authenticated terminal captures; Codex process has no keychain login)
- Last checked: **2026-11-29**, installed CLI v2.0.0 help plus scrubbed T4/T5 live captures
- Statuses: `Unverified` = not found in an official source; `Checked` = found in an official source; `Tested live` = run against the named sandbox with saved, sanitized evidence (including human-terminal runs supplied to Codex).
  "Undo tested" is `yes` only after the skill restores a state and the read-back matches.

Sources: [CLI reference](https://flagsmith.github.io/flagsmith-cli/) (R), [CLI docs page](https://docs.flagsmith.com/integrating-with-flagsmith/CLI) (D), [CLI README](https://github.com/Flagsmith/flagsmith-cli/blob/main/README.md) (M).

## Table

| ID | Capability | User asks | Exact command | Kind | Status | Undo tested | Notes |
|---|---|---|---|---|---|---|---|
| M01 | all | "which version / is the CLI v2?" | `flagsmith --version` | read | Checked (installed CLI) | n/a | Saved output: `docs/samples/help/version.txt` (`flagsmith version v2.0.0`). |
| M02 | all | "am I logged in?" | `flagsmith auth status` | read | Checked (R) | n/a | Shows identity, organisation, credential source. Exit code on logged-out is assumed non-zero (A10). |
| M03 | all | "which project and environment?" | `flagsmith config --json` | read | Checked (R + live filtered capture) | n/a | Safe capture resolves `project.name=operator-sandbox`, `environment.name=Development`; raw config was not saved because it may include the environment key. API URL omitted; documented Cloud default is used. |
| M04 | B1.1 | list flags in this environment | `flagsmith flag list` | read | Tested live (B1.1) | n/a | JSON is an array; rows use `feature` (string), `enabled` (boolean), `value` (null/string), `type`, and override counts. PowerShell-safe jq projection live-tested: `map({feature: .feature, enabled: .enabled})`. Sample: `docs/samples/flag-list.json`; live test evidence: `docs/evidence/2026-11-29_B1.1-live.txt`. |
| M05 | B1.1, B1.3 | one flag's state | `flagsmith flag get NAME` | read | Tested live (B1.1, B1.3) | n/a | JSON object uses `feature`, `enabled`, `value`; sample: `docs/samples/flag-get-new-checkout.json`. `--segment ID` or `--identifier ID` shows an override. Evidence: `docs/evidence/2026-11-29_B1.1-live.txt`, `docs/evidence/2026-11-29_B1.3-live.txt`. |
| M06 | B1.1, B1.5 | list features | `flagsmith feature list` | read | Tested live (B1.1, B1.5) | n/a | JSON array uses `id`, `name`, `type`, optional `description`, `default_value`, `enabled`. Archive state is derived by comparing default and `--include-archived` lists; B1.5 verified this inference. Sample: `docs/samples/feature-list.json`; live evidence: `docs/evidence/2026-11-29_B1.1-live.txt`, `docs/evidence/2026-11-29_B1.5-live.txt`. |
| M07 | B1.1 | one feature and variants | `flagsmith feature get NAME` | read | Checked (R + live capture) | n/a | Live get returned `id`, `name`, `type`, optional `description`, `default_value`, `enabled`. Variant listing is a separate `feature variant list`. |
| M08 | B1.1 | create a flag | `flagsmith feature create NAME [--description D] [--value V] [--enabled] [--variants @file]` | write | Checked (installed CLI) | no | `--description` is optional. Off by default. Creates the definition; environment state is per `flag` commands. |
| M09 | B1.1, B1.2, B1.3 | turn a flag on | `flagsmith flag enable NAME` | write | Tested live (B1.1, B1.2, B1.3) | yes | Documented as shorthand for `flag update --enable`. Both forms exist. Accepts `--segment`, `--identifier`. B1.2 snapshot/change/restore/read-back verified restoration of `flag.enable` to the original disabled state; evidence: `docs/evidence/2026-11-29_B1.2-live.txt`. |
| M10 | B1.1, B1.3 | turn a flag off | `flagsmith flag disable NAME` | write | Tested live (B1.1, B1.3) | yes | Shorthand for `flag update --disable`; `--segment ID` and `--identifier ID` target overrides. B1.2 snapshot, disable, restore, and read-back confirmed restoration to enabled; evidence: `docs/evidence/2026-11-29_B1.2-live.txt`. |
| M11 | B1.1 | change a value | `flagsmith flag update NAME --value V [--type string\|integer\|boolean]` | write | Tested live (B1.1) | yes | Type inferred unless `--type` is given. B1.1 roundtrip and B1.2 snapshot, value change, restore, and exact read-back passed; evidence: `docs/evidence/2026-11-29_B1.1-live.txt`, `docs/evidence/2026-11-29_B1.2-live.txt`. |
| M12 | B1.2 | override for one segment/identity | `flagsmith flag update NAME --enable --segment ID` / `--identifier ID` | write | Tested live (B1.2) | no | Targets the override instead of the environment default. `--priority N` moves a segment override (0 first). B1.2 applied the captured 10% segment rule and passed the updated cleanup test, which deletes the temporary override and verifies cleanup. Evidence: `docs/evidence/2026-11-29_B1.2-live.txt`; the test proves cleanup, not snapshot-based restoration. |
| M13 | B1.2 | re-weight variants | `flagsmith flag update NAME --weight key=PERCENT ...` | write | Checked (R) | no | Multivariate flags only; repeatable or comma-separated. |
| M14 | B1.2 | percentage-split segment | `flagsmith segment create NAME --rules @rules.json [--feature NAME]` | write | Checked (R + live rule capture) | no | Captured `rollout-10-percent` rule is `$.identity.identifier` / `PERCENTAGE_SPLIT` / string `10`: `docs/samples/segment-rollout-10-percent.json`. B1.2 applied an override targeting this segment and read it back; the share of identities receiving the flag was not measured. |
| M15 | B1.4 | evaluate as a user | `python scripts/evaluate.py --feature NAME --identity ID [--trait k=v]` | read | Tested live (B1.4 CLI behavior) | n/a | The CLI named evaluation and no-override default evaluation passed live. The unresolved-name fallback handles the live-captured all-flags envelope (`$schema` plus `flags`, a feature-name keyed object) and selects the exact feature. Scrubbed capture: `docs/samples/evaluate-all-flags.json`; parser/fallback are unit-tested, but the unresolved-name branch itself has not been exercised live. If absent from all-flags results, the helper reads `flag get` and reports enabled/value as environment state, clearly marked not resolved by evaluate. E2E verified `old_banner` had zero segment/identity overrides and returned the environment default with `reason=STATIC`; evidence: `docs/evidence/2026-11-29_B1.4-live.txt`. Separate T3 capture for `new_checkout` returned `TARGETING_MATCH; segment=premium-users` for `user-123` with `plan=premium`. Observed in the dashboard: evaluating with a transient trait and without --persist did not create an identity in the sandbox; with --persist it did create the identity and store the trait. This was one observation on one environment (Development), not a broader guarantee. No `variant` field was captured. |
| M16 | B1.5 | archive a feature | `flagsmith feature update NAME --archive` | write | Tested live (B1.5) | no | CLI and e2e checks passed. Read-back infers archived state from absence in the default list and presence with `--include-archived`; evidence: `docs/evidence/2026-11-29_B1.5-live.txt`. Archive has no tested snapshot restore. |
| M17 | B1.5 | unarchive | `flagsmith feature update NAME --unarchive` | write | Tested live (B1.5) | no | CLI check passed; after unarchive the feature reappeared in the default list and read-back inferred `archived=false`; evidence: `docs/evidence/2026-11-29_B1.5-live.txt`. Unarchive has no tested snapshot restore. |
| M18 | B1.5 | delete a feature | `flagsmith feature delete NAME` | delete | Checked (R) | no (never promised) | No undo promised, ever. |
| M19 | B1.1, B1.2 | delete a segment or identity override | `flagsmith flag delete NAME (--segment ID | --identifier ID)` | delete | Tested live (T4, B1.2) | no (never promised) | T4 created/deleted a temporary segment override; the B1.2 rollout test passed its deletion cleanup and read-back. Evidence: `docs/evidence/2026-11-29_T4-remaining-writes.txt`, `docs/evidence/2026-11-29_B1.2-live.txt`. The command cannot delete environment default state. |
| M20 | all | server too old? | GET `<api-url>/version` (unauthenticated) | read | Checked (docs + live Cloud response) | n/a | Cloud `/version` returned `image_tag=2.295.2`; evidence `docs/evidence/2026-11-28_T4-server-version.txt`. Other deployment response shapes remain unverified; unparseable means *unknown*, not old. |

## Questions the matrix had to settle

| Question | Answer from sources | Still open for Codex |
|---|---|---|
| `flag enable NAME` or `flag update NAME --enable`, or both? | Both. `enable` is documented as shorthand for `update --enable`; `disable` likewise. | Confirm identical results live. |
| Exact JSON field names for feature and flag state, value and value type? | Captured in T4: flag name is `feature`, feature-definition name is `name`, observed values are null/string. | Integer/boolean remote values and an archived boolean remain unverified; see `adapter.ASSUMPTIONS`. |
| How are project and environment chosen, and what if none is set? | Options `-p/--project`, `-e/--environment` (the environment is given as its **client-side SDK key**), env vars `FLAGSMITH_PROJECT` / `FLAGSMITH_ENVIRONMENT`, `flagsmith.json` from `flagsmith init`, or `-c` for its path. `flagsmith config` shows the resolved values and their source. `--no-input` makes missing input fail. | Exact message when nothing resolves. |
| How does a percentage rollout work: variant weights or segment rules? | They are different. A real `rollout-10-percent` segment uses `$.identity.identifier`, `PERCENTAGE_SPLIT`, value string `10`; see sample `docs/samples/segment-rollout-10-percent.json`. B1.2 applied and read back an override targeting it. | The percentage of identities receiving the flag was not measured. Approval/rejection handling is agent behaviour covered only by eval prompts and the demo. |
| Does `evaluate` accept a feature name, and what does it report about segments and overrides? | Yes. Captured output has `name`, `enabled`, `value`, `reason`; reason names `TARGETING_MATCH; segment=premium-users`. One all-flags envelope capture is saved. The unresolved-name retry and `flag get` fallback are unit/failure tested. | Unresolved-name branch not live-tested. No `variant` field appeared in captures. |
| Does `--persist` store identity data? | Observed in the dashboard: evaluating with a transient trait and without --persist did not create an identity in the sandbox; with --persist it did create the identity and store the trait. One observation on one environment (Development), supplied by the human. | Repeatability across identities/environments is not established; never use `--persist` when debugging. |
| What do archive and unarchive return? | Human's T4 capture says both returned `Updated feature`. Include-archived list returned the feature but no archive boolean in JSON. | Exact archive-state field remains unverified. |
| Minimum server version for flag changes, and how detected? | CLI README says **2.263.0**. Cloud's unauthenticated `/version` returned `image_tag=2.295.2`. | Self-hosted/latest response shapes and old-server rejection remain unverified. |
| Change-request workflows? | The CLI source has a distinct error for an environment with change-request workflows enabled (flag update refused). | Exact message and exit code. |

## Command blocks

Each block records syntax, required inputs, options, captured output shape where available, `--jq` filter, verify command, undo and source.

### M05 `flag get`
- Syntax: `flagsmith flag get <feature> [--segment ID] [--identifier ID]`; required: feature name.
- Output shape: captured object uses `feature` (string), `enabled`, `value`; sample `docs/samples/flag-get-new-checkout.json`.
- `--jq`: `'{enabled, value}'` (field paths match live sample; CLI invocation unavailable in Codex's unlogged-in context). Undo: n/a. [reference](https://flagsmith.github.io/flagsmith-cli/flag/get/)

### M04 `flag list`
- Syntax: `flagsmith flag list [--feature NAME [--identities]] [--segment ID]`.
- Output shape: captured array rows use `feature`, `enabled`, `value`; sample `docs/samples/flag-list.json`. PowerShell-safe `--jq`: `'map({feature: .feature, enabled: .enabled})'` returns only the needed fields and passed live in T5; evidence: `docs/evidence/2026-11-29_T5-jq-corrected.txt`. The previous interpolation filter was split by PowerShell and failed.
- Verify: n/a. Undo: n/a. [reference](https://flagsmith.github.io/flagsmith-cli/flag/list/)

### M09/M10/M11/M12/M13 `flag enable | disable | update`
- Syntax: `flagsmith flag enable <feature> [--segment ID | --identifier ID]`; `flagsmith flag update <feature> [--enable|--disable] [--value V] [--type T] [--segment ID] [--identifier ID] [--priority N] [--weight k=p]...`.
- Write response details are in the T4 human-terminal evidence. No `--jq` needed.
- Verify: `scripts/verify_change.py --feature NAME --expect-enabled ... [--expect-value ...]`. Undo: `flag enable|disable` + `flag update --value` back to the snapshot (not tested). Requires server >= 2.263.0. [update](https://flagsmith.github.io/flagsmith-cli/flag/update/), [enable](https://flagsmith.github.io/flagsmith-cli/flag/enable/)

### M06/M07/M08 `feature list | get | create`
- Syntax: see table. Captured list uses an array with `name`, `default_value`, `enabled`; sample `docs/samples/feature-list.json`. `--jq`: `'(.[] | .name)'` (field path matches sample; CLI invocation unavailable in Codex's unlogged-in context).
- Verify: `feature get NAME`, `flag get NAME`. Undo for create: `feature update NAME --archive` (not tested). [create](https://flagsmith.github.io/flagsmith-cli/feature/create/), [list](https://flagsmith.github.io/flagsmith-cli/feature/list/), [get](https://flagsmith.github.io/flagsmith-cli/feature/get/)

### M16/M17/M18 `feature update --archive | --unarchive`, `feature delete`
- Syntax: `flagsmith feature update <feature> --archive`; `flagsmith feature delete <feature>`.
- Archive/unarchive returned `Updated feature` in T4. Verification compares default `feature list` with `--include-archived`; T6 B1.5 will confirm the inferred state on the sandbox.
- Undo: archive -> `--unarchive` (not tested). Delete: none. [update](https://flagsmith.github.io/flagsmith-cli/feature/update/), [delete](https://flagsmith.github.io/flagsmith-cli/feature/delete/)

### M15 `evaluate`
- CLI syntax: `flagsmith evaluate [feature] [--identity ID] [--trait k=v]... [--test] [--js] [--persist]`. Skill helper: `python scripts/evaluate.py --feature NAME --identity ID [--trait k=v]`.
- The helper retries all-flags evaluation only for the CLI's recognized named-feature resolution error, then selects the exact name. If absent, it returns an unresolved result without substituting the environment default. Implemented; not yet unit-tested or run live.
- Documented `--jq`: `.value` (single feature). Live capture fields: `name`, `enabled`, `value`, `reason`; see `docs/samples/evaluate-new-checkout-premium.json`.
- Verify: compare with `flag get`. Undo: n/a (read only without `--persist`). [reference](https://flagsmith.github.io/flagsmith-cli/evaluate/)

### M02/M03 `auth status`, `config`
- Syntax: no inputs. `config` safe project/environment projection is in `docs/samples/config-context-safe.json`; raw context is intentionally not stored. Used by `scripts/preflight.py`. [auth status](https://flagsmith.github.io/flagsmith-cli/auth/status/), [config](https://flagsmith.github.io/flagsmith-cli/config/)

### M14 `segment create`
- Syntax: `flagsmith segment create <name> [--rules @file|-|JSON] [--description D] [--feature NAME]`.
- Rule tree captured in `docs/samples/segment-rollout-10-percent.json` and round-tripped by the T4 script. Not used by any script. Verify: `segment get NAME --json`. Undo: `segment delete` (not covered). [reference](https://flagsmith.github.io/flagsmith-cli/segment/create/)
