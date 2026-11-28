#!/usr/bin/env python3
"""Write a markdown report: an operation/incident trail or a stale-flag candidate list.

FINDINGS hold evidence only; ASSUMPTIONS hold everything not proven. A matching flag name
does not prove cause, and a missing reference does not prove a flag is stale.
Secrets are removed from the output.
Exit codes: 0 written; 1 input not found; 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from string import Template
from typing import Any

from lib import store
from lib.output import EXIT_EXPECTED_FAILURE, EXIT_OK
from lib.redact import redact

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "report-template.md"
STALE_CAVEATS = [
    "A flag with no reference here may still be read by another service, repository or script.",
    "Names built at runtime (prefix + variable) cannot be matched by text search.",
    "Targeting, rollout state and traffic were not checked by this scan.",
    "Nothing is deleted or archived from this report; removal needs its own approval.",
]
_ORDER = {"low": 0, "medium": 1, "n/a": 2}


def bullets(items: list[str], empty: str) -> str:
    """Render a markdown bullet list, or the ``empty`` text."""
    return "\n".join(f"- {i}" for i in items) if items else empty


def render(title: str, environment: str, parts: dict[str, str]) -> str:
    """Fill the template and redact the result."""
    template = Template(TEMPLATE.read_text(encoding="utf-8"))
    text = template.safe_substitute(
        title=title, generated=store.now_iso(), environment=environment, **parts
    )
    return redact(text).rstrip() + "\n"


def operation_report(args: argparse.Namespace) -> str | None:
    """Build the operation report from the audit log and an optional snapshot."""
    events = store.read_audit()
    snapshot: dict[str, Any] | None = None
    if args.snapshot:
        snapshot = store.read_snapshot(args.snapshot)
        events = [e for e in events if e.get("snapshot") == args.snapshot or e.get("type") == "verify"]
    events = events[-args.last :]
    evidence = [
        f"{e.get('time', '?')} {e.get('type', '?')}: "
        + ", ".join(f"{k}={v}" for k, v in sorted(e.items()) if k not in {"time", "type"} and v is not None)
        for e in events
    ]
    findings = [*args.finding, *evidence]
    if snapshot:
        s = snapshot["state"]
        summary = (
            f"{snapshot['operation']} on {snapshot['kind']} `{snapshot['name']}` in "
            f"{snapshot['project']}/{snapshot['environment']}. Previous state: "
            + ", ".join(f"{k}={v}" for k, v in s.items() if k != "feature_id")
        )
        undo = (
            f"Restorable: {'yes' if snapshot['restorable'] else 'NO'}. "
            + ("Run restore.py --snapshot " + snapshot["id"] if snapshot["restorable"]
               else "No live-tested undo exists for this operation; do not promise one.")
        )
        env = str(snapshot["environment"])
    else:
        summary = f"{len(events)} audit events."
        undo = "Not applicable: no snapshot was given."
        env = "see events"
    return render(
        args.title or "Operation report",
        env,
        {
            "summary": summary,
            "findings": bullets(findings, "No evidence recorded."),
            "assumptions": bullets(args.assumption, "None recorded."),
            "undo": undo,
            "next_steps": bullets(args.next, "None."),
        },
    )


def stale_report(args: argparse.Namespace) -> str | None:
    """Build the stale-flag candidate report from find_flag_references.py --json output."""
    path = Path(args.scan)
    if not path.is_file():
        print(f"error=Scan file {args.scan} not found.", file=sys.stderr)
        return None
    scan = json.loads(path.read_text(encoding="utf-8"))
    flags = sorted(scan["flags"], key=lambda f: (_ORDER.get(f["stale_confidence"], 3), f["flag"]))
    rows = ["| Flag | Status | Stale confidence | Evidence |", "|---|---|---|---|"]
    for f in flags:
        evidence = "; ".join(f"{r['path']}:{r['line']} ({r['kind']})" for r in f["refs"][:3]) or "none found"
        rows.append(f"| `{f['flag']}` | {f['status']} | {f['stale_confidence']} | {evidence} |")
    candidates = [f for f in flags if f["stale_confidence"] in {"low", "medium"}]
    summary = (
        f"Scanned {scan['files_scanned']} files under `{scan['root']}` "
        f"({scan['skipped_binary']} binary and {scan['skipped_large']} large files skipped). "
        f"{len(candidates)} of {len(flags)} flags are candidates for review. "
        "'Candidate' means worth a human look, not safe to remove."
    )
    return render(
        args.title or "Stale flag candidates",
        args.environment_label or "not checked",
        {
            "summary": summary,
            "findings": "\n".join(rows),
            "assumptions": bullets([*STALE_CAVEATS, *args.assumption], ""),
            "undo": "Not applicable: this report changes nothing.",
            "next_steps": bullets(args.next, "Pick one candidate, prepare its removal on a branch, run the tests."),
        },
    )


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--kind", choices=["operation", "stale"], required=True)
    p.add_argument("--title")
    p.add_argument("--snapshot", help="operation: snapshot id")
    p.add_argument("--last", type=int, default=20, help="operation: newest audit events to include")
    p.add_argument("--scan", help="stale: JSON from find_flag_references.py --json")
    p.add_argument("--environment-label", help="stale: environment the flag states were read from")
    p.add_argument("--finding", action="append", default=[], help="operation: evidence line (repeatable)")
    p.add_argument("--assumption", action="append", default=[], help="assumption line (repeatable)")
    p.add_argument("--next", action="append", default=[], help="next step (repeatable)")
    p.add_argument("--out", help="write to this file instead of printing")
    return p


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    if args.kind == "stale" and not args.scan:
        build_parser().error("--scan is required for --kind stale")
    try:
        text = operation_report(args) if args.kind == "operation" else stale_report(args)
    except store.StoreError as exc:
        print(f"error={exc}", file=sys.stderr)
        return EXIT_EXPECTED_FAILURE
    if text is None:
        return EXIT_EXPECTED_FAILURE
    if args.out:
        store.atomic_write(Path(args.out), text)
        print(f"written={args.out}")
    else:
        print(text, end="")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
