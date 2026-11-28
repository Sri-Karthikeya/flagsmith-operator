#!/usr/bin/env python3
"""Read a flag or feature again and compare it with the state you expected.

Prints ``match=true|false`` and one ``diff.<field>`` line per difference.
Optional --audit-* options append one line to the audit log.
Exit codes: 0 match; 1 mismatch; 2 usage error; 3 prerequisite missing; 4 unreadable (CLI error).
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from lib import adapter, context, reader, store
from lib.guard import guard
from lib.output import EXIT_EXPECTED_FAILURE, EXIT_OK, EXIT_USAGE, emit

_BOOL = {"true": True, "false": False}


def _boolean(text: str) -> bool:
    if text.lower() not in _BOOL:
        raise argparse.ArgumentTypeError("use true or false")
    return _BOOL[text.lower()]


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--feature", required=True)
    p.add_argument("--kind", choices=["flag", "feature"], default="flag")
    p.add_argument("--expect-enabled", type=_boolean, help="true or false (flag)")
    p.add_argument("--expect-value", help="expected value as the CLI shows it (flag)")
    p.add_argument("--expect-archived", type=_boolean, help="true or false (feature)")
    p.add_argument("--segment")
    p.add_argument("--identifier")
    p.add_argument("--project")
    p.add_argument("--environment")
    p.add_argument("--audit-request", help="what the user asked for")
    p.add_argument("--audit-change", help="what was changed")
    p.add_argument("--audit-approval", help="how approval was given, e.g. 'explicit yes'")
    p.add_argument("--json", action="store_true")
    return p


def run(args: argparse.Namespace) -> int:
    """Compare expected and actual state."""
    scope = {"project": args.project, "environment": args.environment}
    actual: dict[str, Any]
    expected: dict[str, Any] = {}
    if args.kind == "flag":
        if args.expect_enabled is None and args.expect_value is None:
            print("error=Give --expect-enabled and/or --expect-value for a flag.", file=sys.stderr)
            return EXIT_USAGE
        flag = reader.read_flag(args.feature, scope=scope, segment=args.segment, identifier=args.identifier)
        actual = {"enabled": adapter.norm(flag.enabled), "value": adapter.norm(flag.value)}
        if args.expect_enabled is not None:
            expected["enabled"] = adapter.norm(args.expect_enabled)
        if args.expect_value is not None:
            expected["value"] = args.expect_value
    else:
        if args.expect_archived is None:
            print("error=Give --expect-archived for a feature.", file=sys.stderr)
            return EXIT_USAGE
        feature = reader.read_feature(args.feature, scope=scope)
        actual = {"archived": adapter.norm(feature.archived)}
        expected["archived"] = adapter.norm(args.expect_archived)

    diffs = {k: (v, actual.get(k)) for k, v in expected.items() if actual.get(k) != v}
    match = not diffs
    pairs: list[tuple[str, Any]] = [("match", match), ("feature", args.feature)]
    pairs += [(f"actual.{k}", v) for k, v in actual.items()]
    pairs += [(f"diff.{k}", f"expected:{e} actual:{a}") for k, (e, a) in diffs.items()]
    emit(pairs, as_json=args.json)

    if args.audit_request or args.audit_change or args.audit_approval:
        try:
            ctx = context.resolve(project=args.project, environment=args.environment)
            env, proj = ctx.environment, ctx.project
        except context.ContextError:
            env = proj = "unresolved"
        store.append_audit(
            {
                "type": "verify",
                "request": args.audit_request,
                "change": args.audit_change,
                "approval": args.audit_approval,
                "project": proj,
                "environment": env,
                "feature": args.feature,
                "result": "match" if match else "mismatch",
            }
        )
    return EXIT_OK if match else EXIT_EXPECTED_FAILURE


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return guard(lambda: run(args))


if __name__ == "__main__":
    sys.exit(main())
