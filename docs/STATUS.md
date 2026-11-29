# Project status

**Final status (2026-11-29):** Live sandbox verification is closed. The capability table below records the verified scope; detailed evidence and earlier checkpoints follow.

- Final cleanup rerun: unit 143 passed, failure 21 passed, Ruff passed, strict mypy passed for 16 source files, and packaging built a 25-file ZIP (43,965 bytes). Raw output is in `docs/cleanup-checks/`; existing `docs/evidence/` files were not changed.
- Undo tested = yes: `flag.enable`, `flag.disable`, and `flag.update` when changing a value.
- Limits: the 10% segment rule was applied and read back, but identity share was not measured; segment-override cleanup deletes the override; its Undo tested status remains no. Approval and rejection are agent behavior covered only by eval prompts and the demo. The persistence observation was one check in Development. The all-flags evaluate shape was captured once.
- Full with/without evals were not run. The approximate character-count check is recorded in `evals/results/`.
- No GitHub repository was created or pushed.

## Capability status (final, 2026-11-29)

| ID | Built | Offline tests passing | Final live status |
|---|---|---|---|
| B1.1 Feature flags and remote values | yes: `references/feature-management.md`, router row, `snapshot.py`, `verify_change.py` | yes | Live list/get and state/value checks passed; M07 feature-get and M08 create remain Checked. |
| B1.2 Release and rollout | yes: `references/release-workflow.md` | yes | Live segment override apply/read-back and cleanup passed; identity share not measured. Enable, disable, and value restore passed. |
| B1.3 Incident response | yes: `references/incident-response.md`, `find_flag_references.py` | yes | Live incident scan/disable path passed. |
| B1.4 Evaluation and debugging | yes: `references/evaluation-debugging.md`, `evaluate.py` | yes | Named/default evaluation passed live; unresolved-name fallback unit/failure-tested, not live-tested. |
| B1.5 Maintenance and flag debt | yes: `references/flag-maintenance.md`, `generate_report.py` | yes | Live stale scan and archive/unarchive checks passed; GitHub PR creation not tested. |

Shared parts built: context resolver (`lib/context.py`, `preflight.py`), snapshot manager (`snapshot.py`, `restore.py`, `lib/store.py`),
approval plan block (`lib/output.py`), verification (`verify_change.py`), audit log (`lib/store.py`), redaction (`lib/redact.py`).
Packaging: `package_skill.py` builds `dist/flagsmith-operator.zip`. 16 evals written, none run.

Final offline results (see `docs/TEST_LOG.md`): unit 143 passed; failure 21 passed; Ruff and strict mypy passed. Live suites refuse on a mismatched project.


## Historical record: initial offline build and live sandbox verification

## Historical environment and initial offline build

The following entries record the initial offline build environment. The final Windows environment and T12 results appear in the final verification record.

Initial build sandbox (web code execution):

| Check | Result |
|---|---|
| Python | 3.12.3 |
| `pytest`, `ruff`, `mypy` | **not installable** (`pip install --break-system-packages` found no distribution: no network). Not run. |
| Network from the sandbox shell | **none**: github.com, docs.flagsmith.com, flagsmith.github.io, api.flagsmith.com all unreachable from bash |
| Flagsmith CLI v2 | **not downloadable** (no network), so `docs/samples/help/` is empty; no `--help` text was captured |
| Official docs | read through the web search/fetch tools instead (CLI reference, CLI docs page, CLI README via package docs, Agent Skills spec, hackathon page, segment docs, host-specific skills documentation) |
| git, node, npm | present; `gh` absent |

Initial build consequence: commands were at most **Checked**. T6 live results are recorded below; the CLI matrix now marks only the rows supported by those results.
Tests are `unittest.TestCase` classes, run here with `python -m unittest`; they are also valid pytest tests.


## Historical adapter assumptions recorded after T5

`adapter.ASSUMPTIONS` contains only these three items; all other captured shapes were narrowed to live output:

- Archive state: the captured feature JSON did not include an archived boolean, so `reader.read_feature` derives it from whether the feature appears in default `feature list` versus `feature list --include-archived`; B1.5 later verified this read-back live.
- Config API host: only a safe projection of `project.name` and `environment.name` was saved because raw config may include the environment key. Adapter falls back to the documented Cloud API host.
- Remote feature values: T4 showed null and string values, not integer or boolean values; the adapter's primitive type inference for those types is not live-confirmed.
- Evaluation variant: captures use `name`, `enabled`, `value`, and `reason`; no `variant` field was captured, so parsing remains optional and unverified.

Four documented `--jq` filters were run in T5: three succeeded; the flag-list interpolation filter failed because PowerShell split its embedded quotes. It was replaced with `map({feature: .feature, enabled: .enabled})`, which returns only the fields needed, and the corrected filter passed live. Evidence: `docs/evidence/2026-11-29_T5-jq-check.txt` and `docs/evidence/2026-11-29_T5-jq-corrected.txt`.

## Historical open questions and T4 dispositions

Resolved by captured evidence: CLI v2.0.0; field shapes for flag list/get, feature list/get and evaluation; `project.name` / `environment.name`; the 10% identity segment rule; evaluation `reason`/segment name; disabled evaluation can return `enabled=false`, `value=null`, `reason=STATIC`; Cloud `/version` returns `image_tag=2.295.2`; archive/unarchive print `Updated feature`.

Still unverified: error text when no context resolves; raw config API-host field; archive boolean in JSON; old-server and change-request workflow errors; combined enable+value update; and logged-out/API-key-only auth behavior. Dashboard persistence behavior has one single dashboard observation in Development; it is not a repeated or cross-environment test. See `docs/CLI_COMMAND_MATRIX.md` for per-command notes.

## Initial offline build constraints

- Run the real CLI, capture real JSON or `--help` text: no network in the sandbox, no live account (by design).
- Run `ruff`, `mypy --strict` and `pytest`: not installable offline. Substituted: `compileall` and a small AST check
  (unused imports, missing annotations, bare except). **The code is not claimed ruff-clean or mypy-strict-clean.**
- Mark any command Tested live or any undo as tested: these checks require live CLI evidence.
- Run evals or measure tokens: no agent runs in this sandbox. No token claims are made anywhere.
- Verify the skill triggers in a real host, or that host-specific installation steps work as written (checked against docs only).
- Test the `gh` PR step in B1.5 (`gh` absent; the playbook text only).

## Remaining manual steps

- Review the final capability limits and record the demo video using `docs/DEMO_SCRIPT.md`.
- Approve public GitHub repository creation and push separately; no remote repository was created or pushed.
- Run the full with/without eval suite in a supported skill host if desired; this was not run. The quick approximate character measurement is documented in `evals/results/`.
- Complete the remaining submission tasks from the project checklist. No live Flagsmith testing remains in this project checklist.

## Final verification record

### T0 baseline (2026-11-28)

- The required repository files were present at this checkpoint.
- Environment: Windows PowerShell, Python 3.11.9, Git available. The repository was on `main` at `90fe5e5` before the T0 checkpoint. `.venv` was created locally.
- The first `pip install pytest ruff mypy` attempt was blocked by network access (`WinError 10013`). After the user authorized the official CLI installation and network access was enabled, the packages installed in `.venv`.
- `pytest tests/unit tests/failure -q`: 156 passed. `ruff check .`: passed. `mypy --strict skill`: failed with four errors (unused `type: ignore` and `object` context-manager typing in `scripts/lib/context.py:88`; `Any` return in `scripts/restore.py:49`).
- `python package_skill.py` passed: 24 files, 41,312 bytes. No Flagsmith account was accessed; no live behavior is verified.
- Evidence: [initial T0 attempt](evidence/2026-11-28_T0.txt) and [T0 rerun](evidence/2026-11-28_T0-network-enabled.txt).
- T1 complete: installed official CLI v2.0.0 as a user-level install after reviewing the downloaded installer. `--version`, root `--help`, and all Batch 1 help captures succeeded. Help captures are in `docs/samples/help/`; the CLI help revealed and the matrix now records that feature description is optional and `flag delete` only removes segment/identity overrides.
- T1 evidence: [CLI install and help capture](evidence/2026-11-28_T1.txt). Matrix updated for M01, M08, M10, and M19. No login/auth command was run during T1.
- Next task: T2 (`flagsmith auth status`, then `preflight.py`). Stop after recording T2. No credentials have been displayed, logged, or stored.
- Latest checkpoint commits: `02da6b6` (`Record T0 baseline`) and `bc7fe60` (`Record T1 CLI prerequisite`).

### T2 result (2026-11-28)

- `flagsmith auth status`: exit 1, not logged in. No login or credential access was performed.
- `preflight.py`: `ready=false`, exit 3; CLI v2.0.0 detected, login failed, context and server checks skipped.
- `FLAGSMITH_SANDBOX` and `FLAGSMITH_SANDBOX_PROJECT` are unset in this shell. No project or environment was resolved, and no live command was run.
- Evidence: `docs/evidence/2026-11-28_T2.txt` (identity/token-like output scrubbed).
- T2 requires login and sandbox setup. T3 must wait until a fresh preflight confirms the expected sandbox project and environment.

### T2 retry after authenticated setup report (2026-11-28)

- Terminal setup output reports that `flagsmith init` wrote `flagsmith.json` and set `FLAGSMITH_SANDBOX=1` / `FLAGSMITH_SANDBOX_PROJECT=operator-sandbox` in the authenticated terminal.
- In the local command environment, with those two sandbox variables set for the check, `flagsmith auth status` still exits 1 (`not logged in`) and `preflight.py` returns `ready=false` (exit 3). The login/context checks cannot be confirmed from this process; it may not share the terminal's authentication store.
- No credentials were inspected, copied, or requested. No project or environment was resolved, and T3 was not run.
- Evidence: `docs/evidence/2026-11-28_T2-retry.txt`.
- Sanitized terminal output confirms `flagsmith auth status` succeeded and `preflight.py` returned `ready=true`: project `operator-sandbox`, environment `Development`, server `2.295.2`, writes supported, production=no. T2 is complete based on that user-terminal evidence.
- the local command environment still reports not logged in, so its keychain-backed auth context is not shared. T3 live writes require an authorized execution path. Credentials must not be requested or copied; authenticated terminal output is sufficient evidence for CLI checks run in the authenticated terminal.
- Evidence: `docs/evidence/2026-11-28_T2-human-terminal.txt` (email and token expiry details redacted), in addition to the local retry evidence above.
- T3 is complete. T4 is in progress; the percentage-split segment still needs to be located and captured as JSON. Do not mark anything Tested live until its evidence is saved.
- T3 prerequisite check: the local command ran the read-only `flagsmith flag list --json` from the repository after setting the reported sandbox variables; it exited 1 with `not logged in`. No feature was created or changed. Evidence: `docs/evidence/2026-11-28_T3-read-check.txt`.
- the local command cannot access the terminal keychain-backed login. Authenticated terminal captures document the T3 seed and targeting setup in the T3 evidence files.
- Authenticated terminal evidence confirms `new_checkout` (ID 308137) is off, `banner_text` (ID 308138) has value `Welcome` and is off, and `old_banner` (ID 308139) is on in Development. `feature list` and `flag list` show all three. T3 dashboard segment override is confirmed by evaluation output; see the T3 evaluation evidence.
- Seed evidence: `docs/evidence/2026-11-28_T3-seed.txt` (provided as terminal output; no credentials included).

- T3 complete from authenticated terminal evidence: in Development, `new_checkout` evaluates off by default (`STATIC`); `user-123` with trait `plan=premium` evaluates on (`TARGETING_MATCH; segment=premium-users`). This confirms the segment override. No `--persist` was used. Evidence: `docs/evidence/2026-11-28_T3-evaluation.txt`. T3 seed and targeting setup are complete. T4 is in progress; the command process still cannot access the terminal keychain-backed login.
- T4 partial result: `flagsmith segment list` in Development returned only `premium-users` (ID 1207948), with one condition. The JSON rule is `plan EQUAL premium`, so this is a trait-targeted segment, not the percentage-split segment required for B1.2. List evidence: `docs/evidence/2026-11-28_T4-segment-list.txt`; raw get evidence: `docs/evidence/2026-11-28_T4-segment-get.txt`; scrubbed JSON sample: `docs/samples/segment-premium-users.json`. At that time only `premium-users` existed; the separate percentage segment was created later after confirming the task assumption was absent.

- T4 initial percentage rule captured: `rollout-10-percent` has operator `PERCENTAGE_SPLIT` and value `10`, but its property is `rollout-10-percent`. This does not confirm an identity-based split. Raw evidence: `docs/evidence/2026-11-28_T4-segment-rollout-initial.txt`; initial JSON: `docs/samples/segment-rollout-10-percent-initial.json`. Correct the property to Identifier and capture again before using it for B1.2.
- T4 corrected percentage rule captured: `rollout-10-percent` uses `$.identity.identifier` with `PERCENTAGE_SPLIT` value `10`. This is the real rule to use for the B1.2 rollout plan. Raw evidence: `docs/evidence/2026-11-28_T4-segment-rollout.txt`; sample: `docs/samples/segment-rollout-10-percent.json`.
- T4 flag-list capture: `flagsmith flag list --json` returned a JSON array of four entries. Observed fields include `feature` (name), boolean `enabled`, `value` (null/string), `type`, and override counts. Evidence: `docs/evidence/2026-11-28_T4-flag-list.txt`; sample: `docs/samples/flag-list.json`. Adapter assumptions are not updated until T5.
- T4 flag-get capture: `flagsmith flag get new_checkout --json` returned an object with `feature`, boolean `enabled`, `value` (`null` here), type and override counts, matching its flag-list row. Evidence: `docs/evidence/2026-11-28_T4-flag-get.txt`; sample: `docs/samples/flag-get-new-checkout.json`.
- T4 feature-list capture: `flagsmith feature list --json` returned four feature records with `id`, `name`, `type`, optional `description`, `default_value`, and boolean `enabled`. Evidence: `docs/evidence/2026-11-28_T4-feature-list.txt`; sample: `docs/samples/feature-list.json`.
- T4 feature-get capture: `flagsmith feature get new_checkout --json` returned an object with `id`, `name`, optional `description`, `type`, `default_value`, and `enabled`, matching the feature-list entry. Evidence: `docs/evidence/2026-11-28_T4-feature-get.txt`; sample: `docs/samples/feature-get-new-checkout.json`.
- T4 evaluation capture: `flagsmith evaluate new_checkout --identity user-123 --trait plan=premium --json` returned `name`, boolean `enabled`, `value`, and `reason`; the reason is `TARGETING_MATCH; segment=premium-users`. This confirms evaluation reports the matched segment. `--persist` was not used. Evidence: `docs/evidence/2026-11-28_T4-evaluate-premium.txt`; sample: `docs/samples/evaluate-new-checkout-premium.json`.
- T4 default evaluation capture: `flagsmith evaluate new_checkout --json` returned `name`, boolean `enabled=false`, `value=null`, and `reason=STATIC`, confirming the default state. Evidence: `docs/evidence/2026-11-28_T4-evaluate-default.txt`; sample: `docs/samples/evaluate-new-checkout-default.json`.
- T4 multivariate feature get: `flagsmith feature get show_demo_button --json` returned `id`, `name`, `type`, `default_value`, and `enabled`; it did not include variant options. Evidence: `docs/evidence/2026-11-28_T4-feature-get-multivariate.txt`; sample: `docs/samples/feature-get-show-demo-button.json`.
- T4 segment-list JSON: returned both `premium-users` and `rollout-10-percent`, with their rule trees. Evidence: `docs/evidence/2026-11-28_T4-segment-list-json.txt`; sample: `docs/samples/segment-list.json`.
- T4 config filter attempt failed in the CLI jq parser (`function not defined: url/0`) before returning any fields. No config values or credentials were emitted. Evidence: `docs/evidence/2026-11-28_T4-config-filter-error.txt`; retry with a simpler safe whitelist.
- T4 safe config context: filtered `flagsmith config` output confirms project `operator-sandbox` and environment `Development` without exposing an environment key. Evidence: `docs/evidence/2026-11-28_T4-config-context.txt`; filtered sample: `docs/samples/config-context-safe.json`.
- T4 server version: unauthenticated `https://api.flagsmith.com/version` returned `image_tag: 2.295.2`, SaaS metadata and commit SHA. Evidence: `docs/evidence/2026-11-28_T4-server-version.txt`. This confirms the `/version` path and current Cloud response shape.
- T4 multivariate evaluation: `flagsmith evaluate show_demo_button --identity user-123 --json` returned `name`, `enabled=false`, `value=control`, and `reason=STATIC`; no `variant` field was emitted. Evidence: `docs/evidence/2026-11-28_T4-evaluate-multivariate.txt`; sample: `docs/samples/evaluate-show-demo-button.json`. `--persist` was not used.
- T4 human-readable `feature get show_demo_button` omitted variant entries. Official installed CLI help provides `feature variant list`; captures are in `docs/samples/help/feature-variant-group.txt` and `feature-variant-list.txt`. Its live JSON returned an empty array, so a disposable probe was used for the weight write check.
- T4 variant list: `flagsmith feature variant list show_demo_button --json` returned `[]`. This multivariate feature has no variant entries to re-weight. Evidence: `docs/evidence/2026-11-29_T4-feature-variant-list.txt`; sample: `docs/samples/feature-variants-show-demo-button.json`.
- T4 disposable variant setup: created `t4_cli_probe` (feature ID 308543), added `t4_a` (38857) and `t4_b` (38858), and listed both at 50% each. Evidence: `docs/evidence/2026-11-29_T4-variant-setup.txt`; sample: `docs/samples/feature-variants-t4-probe.json`. The probe was deleted by the successful T4 write batch.
- T4 variant-weight scope check: `flag get t4_cli_probe` in Development returned 30/70, while `feature variant list --json` returned 50/50. The first reads the environment flag state; the latter reads feature-level variants. The scope difference explains the mismatch. Do not treat feature-level 50/50 as the Development rollout state. Evidence: `docs/evidence/2026-11-29_T4-variant-weight-update.txt`, `docs/evidence/2026-11-29_T4-script-first-attempt.txt`, and `docs/samples/feature-variants-t4-probe-after-update.json`.
- T4 preliminary secret scan: no candidate in committed history outside existing redaction test fixtures; one mixed-case alphanumeric candidate exists in local untracked `flagsmith.json`, which was not opened or staged. Candidate values were not printed. See `docs/evidence/2026-11-29_T4-key-scan.txt`; repeat after the remaining live checks and before the T4 commit.
- T4 remaining live write checks cannot be submitted from the local shell because the authenticated CLI keychain login is not available there. The first script attempt stopped after the CLI successfully enabled the probe because PowerShell treated the CLI's stderr success text as NativeCommandError. The script has been updated to capture both streams under ErrorActionPreference=Continue, judge success by `$LASTEXITCODE`, redact key-shaped parenthesized text before display or save, set UTF-8 output, and resume from completed steps. Do not call T4 complete or commit until sanitized rerun output is recorded.

### T4 result (2026-11-29)

- Guarded batch output confirms the run in the authenticated terminal. It verified `operator-sandbox` / `Development`, recognized that `t4_cli_probe` was already enabled, and skipped that completed step. It then disabled the probe, changed its string value, created and read back a temporary segment from the captured 10% identity split rule, enabled and read back a segment override, deleted the override, archived and unarchived the probe, deleted the temporary segment, and deleted the probe. All CLI operations returned exit code 0. Sanitized output is in `docs/evidence/2026-11-29_T4-remaining-writes.txt`.
- The successful script output included mojibake checkmarks in that terminal session. The evidence file was normalized to UTF-8; the script now also selects code page 65001 and normalizes the two observed mojibake spellings before output or save. PowerShell syntax parsing passed after the change.
- Weight check: environment-level `flag get t4_cli_probe` showed 30/70; feature-level `feature variant list` showed 50/50. This is a scope difference, not a failed environment read-back. The B1.2 rollout plan will use the captured percentage-split segment rule and will not depend on variant weights.
- Open-question dispositions: the installed CLI is v2.0.0; captured JSON names/types, environment selection, the `$.identity.identifier` / `PERCENTAGE_SPLIT` rule, and evaluation reason fields are recorded above. Cloud `/version` was reachable and returned image tag 2.295.2. Archive and unarchive both returned `Updated feature`; `feature list --include-archived` included the feature, but its JSON did not expose an archive boolean. The minimum supported server version, self-hosted/latest `/version` values, old-server/workflow error text, logged-out/API-key-only auth behavior, whether a combined enable+value update succeeds, and `--persist` storage behavior were not proven in this sandbox and remain unverified (no old server/workflow or credential-only context was available; `--persist` was intentionally not used).
- The final key-shaped scan is recorded in `docs/evidence/2026-11-29_T4-key-scan-final.txt`. Contextual credential patterns in history matched only existing test fixtures; the broader heuristic also flagged opaque strings in old T0 evidence. The local untracked `flagsmith.json` remains a key-shaped candidate and was not opened, printed, staged, or committed.
- T4 is complete. T4 writes are evidenced, but the matrix remains at Checked until the capability-specific tests and failure cases in T6 provide the evidence required for Tested live. No credentials were committed.

### T5 result (2026-11-29)

- Inspected the committed T0 evidence file and its history without printing candidate values. Reviewed 34 key-shaped occurrences across its single historical version: 29 were package/path output and 5 were other machine-output strings; none appeared in credential-labeled context. No real key/token was found. No redaction or history rewrite was needed. `flagsmith.json` was not opened or changed. Evidence: `docs/evidence/2026-11-29_T5-T0-evidence-audit.txt`.
- Reworked `adapter.py` to the T4 captured JSON: flag rows use `feature`/`enabled`/`value`, feature definitions use `id`/`name`/`default_value`/`enabled`, context names are under `project.name` and `environment.name`, and evaluation uses `name`/`enabled`/`value`/`reason`. Replaced the `.example.json` fixtures with scrubbed captures. Updated fake CLI scenario state to preserve unit-test behavior while using the captured flag field shape.
- Archive state is absent from captured feature JSON. `reader.read_feature` now infers archive state by comparing the regular feature list with `--include-archived`; this read-back behavior remains for B1.5 to verify live.
- Updated the documented list jq paths for `flag list` (`feature`) and feature lists (`name`). Four live filter results were recorded: three passed; the interpolation filter failed under PowerShell parsing. The corrected `map({feature: .feature, enabled: .enabled})` projection returns only required fields; a live rerun remains pending.
- Fixed the two pre-existing strict-mypy issues in context handling and archive restore verification. Final offline checks: unit 136 passed; failure 20 passed; Ruff passed; strict mypy passed (15 source files); packaging passed. Raw output and one TEST_LOG row per final check are saved under `docs/evidence/`.
- T5 implementation is complete and the final verification rerun passed: unit 136, failure 20, Ruff, strict mypy (15 source files), and packaging. Evidence: `docs/evidence/2026-11-29_T5-unit-verified.txt`, `T5-failure-verified.txt`, `T5-ruff-verified.txt`, `T5-mypy-verified.txt`, and `T5-package-verified.txt`.
- T5 `--jq` evidence is recorded: the corrected flag-list filter passed live; the earlier interpolation expression failed under PowerShell argument parsing. No capability is marked Tested live.
- Guarded Windows PowerShell runners are prepared for B1.1 through B1.5. They verify the exact sandbox project and Development environment using a safe config projection; sanitize captured output before display or save; use `$LASTEXITCODE`; resume completed test selectors; and run `tests/failure`. B1.2 verifies the captured `rollout-10-percent` identity split and sets it for its test. Parser evidence: `docs/evidence/2026-11-29_T6-runner-parse.txt`. B1.1 has been attempted but has not passed.
- B1.1 first runner attempt: safe context guard passed; `test_flag_get_matches_adapter` and `test_flag_list_and_feature_list_shapes` passed. `test_enable_disable_and_value_roundtrip` initially failed on its first enable with return code 2. Root cause: live test writes omitted `--yes`, while `cli.run` adds `--no-input`; installed help says `--yes` answers confirmations and `--no-input` fails when required input is missing. Help does not define exit code 2, and the old assertion omitted the CLI message. Evidence: `docs/evidence/2026-11-29_T6-yes-no-input-help.txt` and `docs/evidence/2026-11-29_B1.1-live.txt`.
- Added explicit `--yes` to approved writes in live tests and references. `LiveCase.write_cli` now reports CLI stderr on failure; the CLI redactor also masks environment keys shown in parentheses, with a unit test.
- Offline verification after the changes: unit 137 passed; failure 20 passed; Ruff passed; strict mypy passed (15 source files). Evidence: `docs/evidence/2026-11-29_T6-unit-final.txt`, `T6-failure-final.txt`, `T6-ruff-final.txt`, and `T6-mypy-final.txt`. The initial unit run had one packaging-boundary failure because the quickref referenced a docs path; fixed before the passing rerun.
- **B1.1 passed (2026-11-29):** all 5 CLI selectors passed across the failed-only retry and completion run; 1 e2e snapshot/change/verify workflow passed; all 20 failure tests passed. The completion run skipped three selectors already passed earlier. Sanitized evidence includes the first failure, successful retry, and completion run at `docs/evidence/2026-11-29_B1.1-live.txt`. Matrix rows M04, M05, M06, M09, M10, and M11 are marked Tested live; M07 and M08 remain Checked because this B1.1 run did not exercise feature-get or prove the create-then-get behavior.
- B1.1's initial failure was resolved by adding `--yes` to the approved live write calls. The failed-only retry passed; the normal runner then passed the remaining CLI and e2e selectors plus the failure suite. No tests were weakened.
- **B1.3 passed (2026-11-29):** the unknown-feature CLI failure check, incident-response e2e workflow, and all 20 failure tests passed. Safe context was operator-sandbox / Development. Evidence: `docs/evidence/2026-11-29_B1.3-live.txt`. M05, M09, and M10 now also cite this B1.3 evidence.
- **B1.2 runner cleanup correction (2026-11-29):** the original segment workflow enabled and verified the 10 percent override, then disabled it, which left a disabled override behind. The workflow now deletes that temporary override in a `finally` cleanup. The exact B1.2 runner must pass again before cleanup is considered live-verified. Existing evidence: `docs/evidence/2026-11-29_B1.2-live.txt`; T4 already proved `flag delete ... --segment ...` and read back zero overrides in `docs/evidence/2026-11-29_T4-remaining-writes.txt`.
- The 10 percent segment guard confirmed the captured rule `$.identity.identifier` / `PERCENTAGE_SPLIT` / string `10`; the workflow applied and read back an override targeting that segment. This proves CLI targeting/read-back against the segment. It does not measure that exactly 10 percent of identities receive the flag, test representative identities, or test the B1.2 approval/rejection plan flow. The latter behaviors remain unverified.
- Offline checks after B1.2: unit 137 passed; failure 20 passed; Ruff passed; strict mypy passed (15 source files). Evidence: `docs/evidence/2026-11-29_B1.2-offline-unit.txt`, `B1.2-offline-failure.txt`, `B1.2-offline-ruff.txt`, and `B1.2-offline-mypy.txt`. One initial unit failure was an outdated assertion expecting `RESTORABLE_OPERATIONS` to be empty; updated it to assert only the live-proven `flag.enable` operation.
- **B1.4 first attempt failed (2026-11-29):** the CLI evaluation test attempted to evaluate a newly created, disabled feature that was not in the environment's resolved flag set. CLI returned `no flag named ... was resolved`; the e2e and failure suites did not run. The test did not pass `--persist`, but the failed call does not prove identity persistence behavior. Evidence: `docs/evidence/2026-11-29_B1.4-live.txt`. The test now enables the sandbox feature before evaluation; rerun B1.4 before recording a capability result. M15 remains Checked.
- **B1.4 adapter fix (2026-11-29):** the retry returned a JSON object with `name`, `enabled`, `value`, and `reason`; the adapter incorrectly reused `parse_flag`, which requires `feature`. Earlier T4 samples already showed `name`, so assumption A8 was inconsistent with the captures. Installed CLI help confirms `evaluate [feature]` and shows both named-feature and all-flags use; parser and unit tests cover one object and a list. The disabled capture shows `enabled=false`, `value=null`, `reason=STATIC`. Offline suites pass; live B1.4 still needs rerunning. Neither live attempt passed `--persist`, so neither proves identity persistence behavior. Evidence: `docs/evidence/2026-11-29_B1.4-live.txt`, `docs/evidence/2026-11-29_B1.4-evaluate-help.txt`; sample: `docs/samples/evaluate.json`. M15 remains Checked pending a passing live rerun.
- **B1.4 latest retry (2026-11-29):** the CLI evaluation selector was skipped as previously completed. The failed e2e selector then errored before receiving an evaluation: the newly created random feature was not in the environment's resolved flags (`no flag named ... was resolved`). This is a test setup/readiness issue and does not indicate a segment or identity override. The e2e check now uses seeded `old_banner`, verifies it has zero segment and identity overrides, then compares its evaluation enabled state and `STATIC` reason with the environment default. The CLI test now includes a redacted diagnostic if evaluation cannot resolve its temporary feature. B1.4 remains unverified until a guarded rerun passes. Evidence: `docs/evidence/2026-11-29_B1.4-live.txt`.
- **B1.4 passed for the checked paths (2026-11-29):** the named-feature CLI test had passed in the prior run and was skipped as completed; the e2e evaluation of `old_banner` passed with zero segment/identity overrides, matching the environment default and `reason=STATIC`; all 20 failure tests passed. M15 is now Tested live. This does not prove identity traits are stored or not stored: the test does not read identity data and never passes `--persist`. The separate T3 capture for `user-123` / `plan=premium` showed `new_checkout` enabled with `TARGETING_MATCH; segment=premium-users`; that result is due to the segment override. At this checkpoint the unresolved-feature fallback was not implemented, and the dashboard persistence check had not yet been supplied. Evidence: `docs/evidence/2026-11-29_B1.4-live.txt`.
- **Manual persistence check (2026-11-29):** Observed in the dashboard: evaluating with a transient trait and without --persist did not create an identity in the sandbox; with --persist it did create the identity and store the trait. This was one observation on one environment (Development). Added to M15, README, and the manual-check log; do not generalize beyond this observation. Evidence: `docs/evidence/2026-11-29_B1.4-persist-dashboard.txt`.
- Added `scripts/evaluate.py`: it retries a named evaluation with the all-flags CLI form only after the captured "no flag named NAME was resolved" error, then selects the exact feature name. If absent, it runs read-only `flag get` and reports enabled/value as environment state, labeled not resolved by evaluate. The fallback has passing unit and failure tests; all-flags JSON shape still needs the read-only terminal capture and is not live-verified.
- Read-only all-flags shape capture requested from the authenticated terminal: `flagsmith evaluate --identity eval-shape-check --trait plan=premium --json` (no `--persist`). Do not treat the assumed array shape as live-confirmed until the scrubbed output is saved to `docs/samples/`.
- B1.5 runner inspection: `run_live_B1_5.ps1` delegates to the shared runner and tests that call Flagsmith CLI and local scripts only. It does not invoke `gh`, `git push`, or create a PR.
- Added sandbox-only, explicit candidate restore validation so B1.2 can exercise disable and value restore through `restore.py` without adding them to `RESTORABLE_OPERATIONS` or marking matrix undo before live evidence. The candidate is accepted only when `FLAGSMITH_SANDBOX=1`, the configured sandbox project matches the active project, and the environment is Development. New selectors test snapshot, change, restore, and exact read-back comparison for disabling an enabled flag and changing a value. These operations remain unproven until the runner passes.
- **All-flags evaluation capture (2026-11-29):** the CLI returns a schema envelope with a `flags` object keyed by feature name; each value carries `name`, `enabled`, `value`, and `reason`. The scrubbed sample retains the seeded `banner_text`, `new_checkout`, `old_banner`, and `show_demo_button` results and omits unrelated temporary `fo-test-*` entries. Parser and fallback now support this exact envelope, and unit tests prove exact feature selection, absent-feature `flag get` fallback, and non-retry for other CLI errors. This confirms the response shape, not a live run of the unresolved-name fallback branch. Sample: `docs/samples/evaluate-all-flags.json`; evidence: `docs/evidence/2026-11-29_B1.4-evaluate-all-flags-capture.txt`.
- The evaluate adapter now unwraps the live `{ "$schema": ..., "flags": { ... } }` form while retaining support for the previously captured single-object and list forms. The `flag get` fallback reports enabled state/value as environment state and labels the feature `not-resolved-by-evaluate`; it does not substitute the environment state as an evaluation result. Evaluation debugging and CLI quick reference now describe these fields and the sample.
- Final offline verification for this change: unit 141 passed; failure 21 passed; Ruff passed; strict mypy passed (16 source files). Evidence and individual test-log rows are under `docs/evidence/` and in `docs/TEST_LOG.md`.
- B1.2 runner readiness: its selectors include the segment rollout/cleanup plus enabled-state and value restore checks. The local progress file already marks `test_b12_segment_rollout_step` complete from the earlier pre-cleanup version; remove only that selector's completion marker before the next run if the updated cleanup is to be exercised. B1.5 runner is ready with no prior progress entries; it runs archive/unarchive and local e2e checks only and does not call `gh`, `git push`, or create a PR.
- **B1.2 rerun passed (2026-11-29):** the refreshed `test_b12_segment_rollout_step` passed using the captured `rollout-10-percent` identity segment and its override cleanup. The restore checks for disabling an enabled flag and changing a value both passed exact read-back comparisons. Two previously completed selectors (flag get and the original restore roundtrip) were skipped; the failure suite was already recorded complete by the runner and was not rerun in this invocation. Evidence: `docs/evidence/2026-11-29_B1.2-live.txt`. Added `flag.disable` and `flag.update` to `RESTORABLE_OPERATIONS`; M10 and M11 now have Undo tested = yes. M12 remains no because cleanup was deletion, not snapshot restoration.
- **B1.5 first attempt failed (2026-11-29):** `test_archive_unarchive_and_include_archived` asserted that `parse_features()` returned an archive boolean from `feature list --include-archived`, but the live CLI JSON has no such field, so it correctly returned `None`. The existing `reader.read_feature()` derives archive state by comparing regular and include-archived lists. The live test bypassed that read path. The temporary feature was left archived by its `finally` cleanup. Evidence: `docs/evidence/2026-11-29_B1.5-live.txt`.
- Corrected the B1.5 live test to use `reader.read_feature()` for inferred archive state, assert the archived feature is absent from the normal list, then unarchive it and verify both active-list visibility and `archived=False`. Added unit coverage for archive-state inference from the two CLI lists. The corrected B1.5 live selector later passed; see the final freeze and `docs/evidence/2026-11-29_B1.5-live.txt`.
- Offline checks after recording B1.2 restore proof and fixing archive inference: unit 143 passed; failure 21 passed; Ruff passed; strict mypy passed (16 source files). An initial unit run surfaced stale expectations that `flag.update` was unproven; those tests now use an unproven archive operation for negative cases and assert the proven update is restorable. Evidence is logged in `docs/TEST_LOG.md`.

## Final freeze (2026-11-29)

Live testing is closed. The final live capability evidence is:

- B1.1: live tests passed for flag list/get and state/value changes. Feature creation was used during sandbox setup and checked against the CLI, but the matrix leaves M08 as Checked.
- B1.2: the captured 10 percent identity-split rule was applied as an override and read back; cleanup deleted that temporary override and passed. The share of identities that receives the flag was not measured. The disable and value snapshot/restore checks passed. Undo tested = yes for `flag.enable`, `flag.disable`, and `flag.update` when changing a value; no for segment override changes, archive, or unarchive.
- B1.3: the incident scan/disable path passed its live test.
- B1.4: named/default evaluation paths passed live. The all-flags JSON shape was captured once. The unresolved-name fallback is unit/failure tested but was not exercised live. The dashboard persistence observation was one check in Development.
- B1.5: the demo-app scan, archive/unarchive CLI test, and archive-after-verification e2e check passed live. GitHub PR creation was not tested.

Limits: approval and rejection are agent behaviours that scripts cannot test; they are covered only by eval prompts and the demo. The all-flags shape capture and identity persistence observation each happened once. The 10 percent identity share was not measured. No capability claim extends beyond the matrix and linked evidence.

Packaging: `python package_skill.py` built `dist/flagsmith-operator.zip` with 25 files. ZIP inspection confirmed `flagsmith-operator/SKILL.md` at the root, no tests/docs/evals, `.env`, PowerShell scripts, or `flagsmith.json`, matching `name`, and a 548-character description. The official `skills-ref` validator install was blocked because github.com:443 was unreachable; no validator result is claimed. Evidence: `docs/evidence/2026-11-29_PACKAGE-build.txt`, `PACKAGE-archive-check.txt`, and `PACKAGE-skills-ref.txt`.

The README contains the verified capability table, these limits, install/use instructions, safety model, test commands, and evidence locations. A quick APPROXIMATE character-count comparison is recorded at `evals/results/2026-11-29-quick-character-counts.md`; full with/without evals were not run.

### T12 final completion (2026-11-29)

- Final offline verification: unit 143 passed; failure 21 passed; Ruff passed; strict mypy passed (16 source files); packaging passed.
- Final ZIP inspection: 25 entries, only `flagsmith-operator/` at the root; `flagsmith-operator/SKILL.md` present; no tests, docs, evals, `.env`, PowerShell scripts, or `flagsmith.json`; skill name matches folder; description is 548 characters.
- `skills-ref validate` was not run because installing the validator was blocked by unavailable network access to github.com:443; see `docs/evidence/2026-11-29_PACKAGE-skills-ref.txt`.
- The safety scan found no known token-format or named credential-assignment match in scanned working files or Git history. It reported only a generic key-shape candidate in the redaction test fixture. Local `flagsmith.json` content was not read or scanned, per the no-touch instruction; `.gitignore` confirms it is ignored. `.flagsmith-operator/` is ignored and was scanned. Details: `docs/evidence/2026-11-29_T12-safety-scan.txt`.
- Final run outputs are in `docs/evidence/2026-11-29_T12-*.txt`; each run is listed in `docs/TEST_LOG.md`. No live tests were rerun in T12.
- Remaining steps: approve GitHub creation/push, record and submit the demo, and complete any host-specific Claude.ai upload check. No repository was created or pushed.
