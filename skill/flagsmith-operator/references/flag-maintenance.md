# B1.5 Maintenance and flag debt

Goal: find flags that look stale, prepare a clean removal, and archive only after the code change is
merged. The output is a report. Nothing is deleted or archived automatically.

## Steps

1. **Preflight.** Choose the environment that counts (usually production) and say so.
2. **List features including archived:** `flagsmith feature list --include-archived --jq '(.[] | .name)'`.
3. **Scan the repo:**
   `python scripts/find_flag_references.py --root . --from-cli --json > scan.json`
   `--from-cli` uses non-archived features. Add `--flag NAME` for specific names.
4. **Report candidates:**
   `python scripts/generate_report.py --kind stale --scan scan.json --environment-label production --out stale-report.md`
   Show the table and the ASSUMPTIONS section. Stale confidence is never above "medium".
5. **Check state before removal** for the chosen flag (`flag get NAME` in the environment that counts).
   A flag that is still enabled for real users needs a decision about which side to keep.
6. **Prepare the removal on a branch** (needs approval, and a clean working tree):
   `git switch -c chore/remove-flag-NAME`, remove the flag checks and keep the winning behaviour,
   run the project's own tests. If tests fail or do not exist, say so and stop.
7. **Open the PR with gh after approval:** `gh pr create --title "..." --body "..."`. No PR, no archive.
8. **Archive only after the PR is merged and the removal is verified in the code:**
   snapshot (`--kind feature --operation feature.archive`), plan, yes, then
   `flagsmith feature update NAME --archive --yes`, then
   `python scripts/verify_change.py --kind feature --feature NAME --expect-archived true`.
   If asked to archive before the merge, refuse and explain why.
9. Report: files changed, PR link, archive result, how to restore after approval (`feature update NAME --unarchive --yes`, documented
   but not live-tested unless `restorable=true`).

## Why "no reference found" is not proof

- The name may be built at runtime (prefix plus variable); text search cannot see it.
- Another service, repository, mobile app or script may read the flag.
- The scan skips node_modules, build output, binary and very large files.
- The flag may be read from documentation, configuration or a data file in a format the scan treats as text.

Say these limits next to every candidate list.

## Deleting a feature

`feature delete NAME --yes` is a separate destructive action, with no promised undo. Add `--yes` only after the user's explicit confirmation. Prefer archive. If the user insists:
explain it cannot be undone, show the plan block, ask for an explicit confirmation naming the feature,
and run nothing else in the same step. `snapshot.py --operation feature.delete` records the state for
the audit trail but will report `restorable=false`.
