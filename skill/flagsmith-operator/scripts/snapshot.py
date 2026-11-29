#!/usr/bin/env python3
"""Save the current state of a flag or feature and build its restore plan.

Prints ``snapshot_id``, ``path`` and ``restorable``. Normally, ``restorable=true`` only when the
operation is on adapter.RESTORABLE_OPERATIONS (proven by a live undo test). A one-operation
candidate exception is allowed only in a context-verified Development sandbox live test. Deleting
is never restorable. With --change it also prints the standard approval plan block.
Exit codes: 0 saved; 1 refused or not found; 2 usage error; 3 prerequisite missing; 4 CLI error.
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from lib import adapter, context, reader, store
from lib.guard import guard
from lib.output import EXIT_OK, emit, plan_block

OPERATIONS = [
    "flag.update",
    "flag.enable",
    "flag.disable",
    "feature.archive",
    "feature.delete",
    "flag.delete",
]


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--feature", required=True, help="feature name")
    p.add_argument("--kind", choices=["flag", "feature"], default="flag")
    p.add_argument("--operation", choices=OPERATIONS, help="what you are about to do")
    p.add_argument("--segment", help="segment id or name (override scope)")
    p.add_argument("--identifier", help="identity (override scope)")
    p.add_argument("--project")
    p.add_argument("--environment")
    p.add_argument("--expect-environment", help="stop unless the environment contains this text")
    p.add_argument("--change", help="plain-language change; prints the approval plan block")
    p.add_argument("--command", action="append", default=[], help="planned command (repeatable)")
    p.add_argument("--json", action="store_true")
    return p


def run(args: argparse.Namespace) -> int:
    """Take the snapshot."""
    ctx = context.resolve(
        project=args.project, environment=args.environment, expect_environment=args.expect_environment
    )
    scope = {"project": args.project, "environment": args.environment}
    operation = args.operation or ("flag.update" if args.kind == "flag" else "feature.archive")
    commands: list[list[str]]
    state: dict[str, Any]
    if args.kind == "flag":
        flag = reader.read_flag(args.feature, scope=scope, segment=args.segment, identifier=args.identifier)
        state = adapter.state_to_dict(flag)
        commands = adapter.restore_commands(flag, segment=args.segment, identifier=args.identifier)
    else:
        feature = reader.read_feature(args.feature, scope=scope)
        state = {"name": feature.name, "archived": feature.archived, "feature_id": feature.feature_id}
        commands = adapter.restore_feature_commands(feature)
    if operation in adapter.NEVER_RESTORABLE:
        commands = []
    restorable = adapter.is_restorable(
        operation, project=ctx.project, environment=ctx.environment
    ) and bool(commands)

    record: dict[str, Any] = {
        "created": store.now_iso(),
        "project": ctx.project,
        "environment": ctx.environment,
        "api_url": ctx.api_url,
        "kind": args.kind,
        "name": args.feature,
        "scope": {"segment": args.segment, "identifier": args.identifier},
        "operation": operation,
        "state": state,
        "restorable": restorable,
        "restore_commands": commands,
    }
    snapshot_id, path = store.write_snapshot(record)
    store.append_audit(
        {
            "type": "snapshot",
            "snapshot": snapshot_id,
            "project": ctx.project,
            "environment": ctx.environment,
            "kind": args.kind,
            "name": args.feature,
            "operation": operation,
        }
    )
    pairs: list[tuple[str, Any]] = [
        ("snapshot_id", snapshot_id),
        ("path", str(path)),
        ("operation", operation),
        ("restorable", restorable),
        ("environment", ctx.environment),
        ("production", ctx.production),
    ]
    if not restorable:
        reason = (
            "deleting cannot be undone"
            if operation in adapter.NEVER_RESTORABLE
            else "no live undo test has proven this operation yet; do not promise an undo"
        )
        pairs.append(("note", reason))
    emit(pairs, as_json=args.json)
    if args.change and not args.json:
        undo = (
            f"python scripts/restore.py --snapshot {snapshot_id}"
            if restorable
            else "NOT guaranteed. " + dict(pairs)["note"]
        )
        print(
            plan_block(
                project=ctx.project,
                environment=ctx.environment,
                resource=f"{args.kind} {args.feature}",
                change=args.change,
                production=ctx.production,
                undo=str(undo),
                commands=args.command or ["(none supplied)"],
            )
        )
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return guard(lambda: run(args))


if __name__ == "__main__":
    sys.exit(main())
