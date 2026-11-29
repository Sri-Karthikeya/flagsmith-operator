# Demo script (about 5 minutes)

## Before recording

- Use only the `operator-sandbox` project and `Development` environment. Do not open Production.
- Use a throwaway local checkout with `tests/fixtures/demo-app`; its checkout source references `new-checkout`.
- Confirm `new-checkout` is absent from the project before the demo. Have an unused sandbox feature named `legacy-export` available for the final stale-candidate review. Both are sandbox data.
- Log in before recording. Do not show `flagsmith.json`, environment variables, config output containing keys, credential storage, or the browser address bar. Keep the terminal cropped to sanitized agent output and the Flagsmith dashboard. Never run with `--persist`.
- The create command was used during sandbox setup, but matrix row M08 remains **Checked**, not **Tested live**. Say so if asked.

The demo follows one incident from creation to follow-up. It uses `new-checkout` as the Development flag. The released state is the environment default; this is not the 10 percent segment experiment.

| Step | Exact prompt to the agent | What should appear | Dashboard state to show |
|---|---|---|---|
| 1. Create | “In operator-sandbox / Development, create the `new-checkout` feature flag, off by default, with description `Demo checkout`. Show me the plan and wait for my approval before writing.” | Safe preflight context, planned create command, explicit approval pause, then a successful read-back showing disabled. Do not expose config or keys. | `new-checkout` exists in Development and is off. |
| 2. Release | “Release `new-checkout` in Development. Snapshot its current state, show the exact plan, and wait for my approval.” | Snapshot and plan, approval pause, one enable command, then read-back showing enabled. | `new-checkout` is on in Development. |
| 3. Find the break | “Checkout is failing after the release. Scan the demo app for `new-checkout`, inspect its Development state, and report evidence separately from assumptions. Do not change anything yet.” | Scanner points to `tests/fixtures/demo-app/src/checkout.js`; agent reports that the flag is used and enabled. It labels the flag as a candidate, not proven cause. No write occurs. | `new-checkout` remains on. |
| 4. Kill switch | “Prepare a plan to disable `new-checkout` in Development as an incident mitigation. Show the snapshot and exact command, then wait for my approval.” After reviewing the plan, reply: “Yes, disable `new-checkout` in Development.” | Agent waits for the exact yes, disables once, verifies off, and reports that the symptom still needs a human check. | `new-checkout` is off. |
| 5. Restore | “Restore the snapshot from immediately before the disable of `new-checkout`. Show the restore plan and wait for approval.” After reviewing it, reply: “Yes, apply that restore in Development.” | Restore is applied only after approval; read-back confirms the original enabled state. The demo shows the proven `flag.disable` restore path. | `new-checkout` is on again. |
| 6. Evaluate | “Evaluate `new-checkout` for identity `demo-user-1` with transient trait `plan=premium`. Explain enabled, value, reason, and any segment name. Do not persist identity data.” | Read-only evaluation with no `--persist`; plain-language explanation uses the evaluation reason. This flag has no targeting override, so expect the static Development state. | Flag remains on. Do not claim an identity record was stored. |
| 7. Stale-flag cleanup review | “Scan the demo app and report whether `legacy-export` is a stale-flag candidate. Separate findings from assumptions, read its Development state, and tell me the required cleanup steps. Do not archive until code removal is verified as merged.” | Report identifies a candidate with limited confidence and explains that no match is not proof. It does not archive or delete anything because this demo does not verify a merged code-removal PR. | `legacy-export` remains present and unchanged. |

## Limits to say aloud

- The 10 percent identity-split rule was applied to a segment and read back, but the share of identities receiving the flag was not measured. It is not the release shown in this story.
- Approval and rejection are agent behaviors covered by eval prompts and this demo; scripts cannot test them.
- The persistence observation was one dashboard check in Development. The demo itself does not pass `--persist`.
- The all-flags evaluation shape was captured once. The unresolved-name fallback has unit and failure-test coverage, but was not exercised live.
- Stale scan and archive/unarchive behavior have live tests. GitHub PR creation was not tested; this demo stops before archive because its required merge verification is not performed.

If any step targets another project or environment, prints a key, skips an approval pause, or cannot verify a write, stop the recording and show the safe failure without retrying against a different target.
