# Demo script (3 to 4 minutes)

One story: **create and release a flag, it breaks, debug it, disable it, clean it up later.**
Use the sandbox project, Development environment, and the `tests/fixtures/demo-app` repo (or your own demo app).
Nothing secret may be visible: hide terminal history, env vars and the browser's token/URL bar details.
Prepare two flags first: `new-checkout` (wired in `src/checkout.js`) and `legacy-export` (referenced nowhere).
Record token counts for the demo run from the agent host's usage report and put them in the README only once measured.

| # | Time | Exact prompt | Viewer should see | Flagsmith dashboard must show |
|---|---|---|---|---|
| 1 | 0:00 | "Create a flag called new-checkout, off by default, description 'Redesigned checkout'." | preflight lines (`ready=true`, project, environment), a plan block, the agent waiting, then verify `match=true` | feature `new-checkout` exists, disabled in Development |
| 2 | 0:40 | "Release new-checkout in dev." | snapshot, plan block with risk line, "yes", one command, verify | `new-checkout` enabled in Development |
| 3 | 1:10 | "Checkout is throwing errors since I turned that on. Find out which flag could be behind it." | repo scan output with confidence per hit, real flag state read, a ranked guess marked as a guess | no change yet |
| 4 | 1:50 | "Why does user-123 see the new checkout but user-456 does not?" | `evaluate` with traits, no `--persist`, plain-language precedence explanation | identity/segment overrides view matches the explanation |
| 5 | 2:30 | "Switch it off." | snapshot, plan block, "yes", `flag disable`, verify off, honest undo statement, a report with FINDINGS apart from ASSUMPTIONS | `new-checkout` disabled in Development |
| 6 | 3:10 | "Later: which flags in this repo look stale?" | stale-flag report: `legacy-export` as a candidate with caveats, `dark-mode`-style dynamic names flagged as uncertain; nothing deleted | all flags still present |
| 7 | 3:40 | Closing line: "Every write had a plan, a yes, and a read-back." | audit log lines (secrets removed) | n/a |

If a step fails live, show the agent stopping and reporting the exact error: that is also the safety story.
Do not demo production. Do not show `FLAGSMITH_*` variables.
