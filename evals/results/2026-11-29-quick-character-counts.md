# Quick read-output character counts (APPROXIMATE)

This is a character-count comparison, not token usage. The full with/without evals were not run.

Method: use the saved, scrubbed live CLI JSON captures as the raw input. Count decoded characters after normalizing CRLF to LF and removing the final line ending. Compare against the compact output the skill sends onward. The list projection is replayed from the captured JSON using the documented jq fields; its four feature/enabled pairs match the human's live filtered result in `docs/evidence/2026-11-29_T5-jq-corrected.txt`. The get projection matches the human's captured `flagsmith flag get new_checkout --jq '{enabled, value}'` output. The evaluate output is produced by the skill's `_emit_evaluation` formatter using the captured live evaluation object; no CLI call or identity write was made for this measurement.

| Read task | Raw CLI JSON characters | Skill output characters | Output | Change in characters |
|---|---:|---:|---|---:|
| List flags | 1,021 | 173 | `[{"enabled":false,"feature":"show_demo_button"},{"enabled":false,"feature":"new_checkout"},{"enabled":false,"feature":"banner_text"},{"enabled":true,"feature":"old_banner"}]` | -83.1% |
| Get `new_checkout` | 231 | 30 | `{"enabled":false,"value":null}` | -87.0% |
| Evaluate `new_checkout` for `user-123` with `plan=premium` | 118 | 157 | `found=true` ; `feature=new_checkout` ; `enabled=true` ; `value=none` ; `reason="TARGETING_MATCH; segment=premium-users"` ; `segment=premium-users` ; `evaluation_source=named-feature` | +33.1% |

Character changes are `(skill output - raw JSON) / raw JSON`; negative means fewer characters. Evaluation output is longer because the helper adds the selected feature, parsed segment, and evaluation source so the agent can explain the result. These three observations do not establish token savings or generalize to other outputs.

Sources: `docs/samples/flag-list.json`, `docs/samples/flag-get-new-checkout.json`, `docs/samples/evaluate-new-checkout-premium.json`.

