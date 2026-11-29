# B1.4 Evaluation and debugging (read only)

Goal: explain in plain language why a user sees a value. This task never changes anything.

## Precedence (Flagsmith docs)

1. Identity override for that user
2. Segment overrides, in order; the first matching override wins
3. Environment default

A user who is not identified in the SDK gets the environment default only (no segment overrides apply).

## Steps

1. Preflight (read-only is fine). Name the environment you are evaluating in.
2. Evaluate as that user, without saving anything:
   `python scripts/evaluate.py --feature NAME --identity USER_ID`
   What-if with traits: `python scripts/evaluate.py --feature NAME --identity USER_ID --trait plan=premium --trait age=42`
   Traits passed this way are an overlay; they are not stored.
   The helper first evaluates the named feature. If the CLI says that exact feature was not resolved,
   it evaluates all resolved flags and selects that feature by name. If it is absent there too, run the
   read-only `flagsmith flag get NAME --json` fallback. Report its `enabled` state and `value` as the
   environment state, and say evaluation did not resolve the feature. Do not present `flag get` as an
   evaluation result or guess that the feature is new. If `flag get` fails, report that without guessing.
   JSON returns `name`, `enabled`, `value`,
   and `reason`; no `variant` field appeared in the captured CLI output. The helper prints the selected
   feature, enabled state, value, reason, matched segment when present, and which evaluation path it used.
3. Compare with the environment default: `flagsmith flag get NAME --jq '{enabled, value}'`.
4. Look for what differs:
   - identity override: `flagsmith flag get NAME --identifier USER_ID`
   - segment overrides in priority order: `flagsmith flag list --feature NAME`
   - identities with overrides: `flagsmith flag list --feature NAME --identities`
5. Explain in plain language, in this shape:
   "In ENVIRONMENT, USER sees VALUE (enabled/disabled) for NAME. The CLI reason is REASON
   [and it names segment SEGMENT]. With trait X=Y it would be Z."
   Use the returned `reason` as evidence; when it contains `segment=...`, report that segment name.
   Do not infer an override from `enabled` alone. If `reason=STATIC` but evaluation disagrees with
   `flag get NAME`, report the mismatch and inspect the identity and segment overrides before explaining it.
   A disabled feature can return `enabled=false`, `value=null`, and `reason=STATIC`. Explain that it is off
   by the environment default and has no remote value, unless an override or matching segment explains it.
6. Say what you did not check: SDK caching, local evaluation lag, other environments, the app code.

## Rules

- Never pass `--persist` when debugging. Use it only if the user explicitly asks to store identity data;
  treat that as a write with a plan and approval.
- `flagsmith evaluate --test NAME` fails when the flag is disabled; use it only to gate a script on purpose.
- Do not claim flag evaluation alone diagnoses an app bug. It shows what the SDK would receive, not what the
  app did with it. If the evaluation looks right, say the cause is elsewhere (caching, SDK init, app logic).
- Segments are driven by traits. A missing or mistyped trait is a common reason a segment does not match.
  Segment rule values are compared as strings coerced to the trait's type.
- Do not print identity traits that look personal beyond what the user needs.
