#!/usr/bin/env python3
"""Show or apply the restore plan saved by snapshot.py. Dry run by default.

--apply is required to write. Refused when: the snapshot is missing, the operation is not on
adapter.RESTORABLE_OPERATIONS, the project or environment differs from the snapshot, or the
environment is production-like (or unknown) and --confirm-production is absent.
After applying, the state is read back and compared with the snapshot.
Exit codes: 0 done or dry run shown; 1 refused or not verified; 2 usage; 3 prerequisite; 4 CLI error.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from lib import adapter, cli, context, reader, store
from lib.guard import guard
from lib.output import EXIT_CLI_ERROR, EXIT_EXPECTED_FAILURE, EXIT_OK, emit, plan_block


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--snapshot", required=True, help="snapshot id from snapshot.py")
    p.add_argument("--apply", action="store_true", help="actually run the restore commands")
    p.add_argument("--confirm-production", action="store_true", help="pass only after an explicit yes")
    p.add_argument("--project")
    p.add_argument("--environment")
    p.add_argument("--json", action="store_true")
    return p


def _display(cmds: list[list[str]]) -> list[str]:
    return ["flagsmith " + " ".join(c) for c in cmds]


def _verify(record: dict[str, Any], scope: dict[str, str | None]) -> bool:
    """Read the resource again and compare it with the snapshot."""
    state = record["state"]
    if record["kind"] == "flag":
        sc = record.get("scope") or {}
        actual = reader.read_flag(
            record["name"], scope=scope, segment=sc.get("segment"), identifier=sc.get("identifier")
        )
        want = adapter.state_from_dict(state)
        return actual.enabled == want.enabled and adapter.norm(actual.value) == adapter.norm(want.value)
    feature = reader.read_feature(record["name"], scope=scope)
    expected = state.get("archived")
    return isinstance(expected, bool) and feature.archived is expected


def run(args: argparse.Namespace) -> int:
    """Dry run or apply the restore."""
    record = store.read_snapshot(args.snapshot)
    ctx = context.resolve(project=args.project, environment=args.environment)
    if (ctx.project, ctx.environment) != (record["project"], record["environment"]):
        emit(
            [
                ("restored", False),
                ("refused", "wrong target"),
                ("snapshot_target", f"{record['project']}/{record['environment']}"),
                ("current_target", f"{ctx.project}/{ctx.environment}"),
                ("next", "Switch to the snapshot's project and environment, or stop."),
            ],
            as_json=args.json,
        )
        return EXIT_EXPECTED_FAILURE

    commands: list[list[str]] = [list(c) for c in record.get("restore_commands", [])]
    restorable = bool(record.get("restorable")) and adapter.is_restorable(
        record["operation"], project=ctx.project, environment=ctx.environment
    )
    if not restorable:
        emit(
            [
                ("restored", False),
                ("restorable", False),
                ("reason", "this operation has no live-tested undo, or cannot be undone"),
                ("unproven_manual_commands", "; ".join(_display(commands)) or "none"),
                ("next", "Show these as UNPROVEN options only; ask the user before running any."),
            ],
            as_json=args.json,
        )
        return EXIT_EXPECTED_FAILURE

    if not args.apply:
        emit([("restored", False), ("dry_run", True), ("commands", len(commands))], as_json=args.json)
        if not args.json:
            print(
                plan_block(
                    project=ctx.project,
                    environment=ctx.environment,
                    resource=f"{record['kind']} {record['name']}",
                    change=f"restore previous state from snapshot {args.snapshot}",
                    production=ctx.production,
                    undo="the current state is not saved; take a new snapshot first if needed",
                    commands=_display(commands),
                )
            )
        return EXIT_OK

    if ctx.production != "no" and not args.confirm_production:
        emit(
            [
                ("restored", False),
                ("refused", "production gate"),
                ("production", ctx.production),
                ("next", "Show the plan, get an explicit yes, then add --confirm-production."),
            ],
            as_json=args.json,
        )
        return EXIT_EXPECTED_FAILURE

    scope = {"project": args.project, "environment": args.environment}
    store.append_audit({"type": "restore-start", "snapshot": args.snapshot, "environment": ctx.environment})
    for index, cmd in enumerate(commands, start=1):
        # --apply is the user's explicit approval of the displayed restore plan.
        result = cli.run([*cmd, "--yes"], scope=scope)
        if result.returncode != 0:
            store.append_audit(
                {"type": "restore-failed", "snapshot": args.snapshot, "step": index, "stderr": result.stderr[:300]}
            )
            emit(
                [
                    ("restored", False),
                    ("failed_step", index),
                    ("error", result.stderr.strip()[:300] or f"exit {result.returncode}"),
                    ("next", "Read the current state; do not blindly retry. Report the exact error."),
                ],
                as_json=args.json,
            )
            return EXIT_CLI_ERROR
    verified = _verify(record, scope)
    store.append_audit(
        {"type": "restore-done", "snapshot": args.snapshot, "environment": ctx.environment, "verified": verified}
    )
    emit([("restored", True), ("verified", verified), ("snapshot_id", args.snapshot)], as_json=args.json)
    return EXIT_OK if verified else EXIT_EXPECTED_FAILURE


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return guard(lambda: run(args))


if __name__ == "__main__":
    sys.exit(main())
