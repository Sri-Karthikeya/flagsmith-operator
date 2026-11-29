# B1.3 Incident response

Goal: trace a broken feature to the flag behind it, switch it off safely, leave a trail. Speed matters,
approval and verification still apply. A matching flag name is a lead, not proof of cause.

## Steps

1. **Preflight** with the environment that is broken: `scripts/preflight.py --expect-environment NAME`.
2. **Collect facts** from the user: what is broken, since when, in which environment, any error text or
   file path. Write them down as FINDINGS only if they are evidence (error text, timestamps).
3. **Find candidates in the repo.** Scan for flag names with their confidence:
   `python scripts/find_flag_references.py --root . --from-cli --details --max-refs 3`
   Keep hits that touch the failing code path (file named in the stack trace, same module).
   Also check recent history: `git log --oneline -n 20` and `git log -S"flag-name" --oneline`.
4. **Inspect the real state** of each top candidate (max 3-5):
   `flagsmith flag get NAME --jq '{enabled, value}'` in the broken environment. A candidate that is already
   off, or was never on, is unlikely to be the cause.
5. **Rank** by evidence: code path match + enabled in this environment + recent change. Say how sure you are.
6. **Prepare the mitigation**: disable the one most likely flag.
   `python scripts/snapshot.py --feature NAME --operation flag.disable --change "kill switch: ..." --command "flagsmith flag disable NAME --yes"`
7. **Show the plan block and wait for the yes.** Production incidents still need it; one clear yes is enough.
8. **After approval, disable** with `flagsmith flag disable NAME --yes` (one command), then verify:
   `python scripts/verify_change.py --feature NAME --expect-enabled false --audit-request "..." --audit-change "disabled NAME" --audit-approval "explicit yes"`
9. **Check the symptom** with the user. If it persists, the flag was not the cause: say so, offer to
   re-enable (manual command unless `restorable=true`), and go back to step 3 with the next candidate.
10. **Write the trail**:
    `python scripts/generate_report.py --kind operation --snapshot ID --finding "..." --assumption "..." --next "..." --out incident.md`
    FINDINGS = evidence you saw. ASSUMPTIONS = everything else (for example "the flag caused the error").
11. **Follow-up** (separate task, separate approval): fix the code, re-enable gradually, then clean up.

## Rules

- Do not disable more than one flag at a time; you lose the ability to tell which one mattered.
- Do not delete or archive during an incident. Leave the flag disabled.
- If a flag state cannot be read, report it and stop; do not mitigate blind.
- If the environment needs change requests or the server is too old to change flags, give the user the
  exact manual route (dashboard or workflow) instead of working around it.
- Never claim "fixed" from the flag change alone. Say "disabled and verified off; symptom check pending".
