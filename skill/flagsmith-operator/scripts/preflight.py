#!/usr/bin/env python3
"""Check that the Flagsmith CLI v2, login, project and environment are ready.

Prints one line per check, then ``ready=true`` or ``ready=false``.
Exit codes: 0 ready; 2 usage error; 3 prerequisite missing; 4 CLI or network error.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from lib import adapter, cli, context
from lib.guard import guard
from lib.output import EXIT_OK, EXIT_PREREQUISITE, kv
from lib.redact import redact, redact_value


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--project", help="project id or name (passed to the CLI as -p)")
    parser.add_argument("--environment", help="environment SDK key (passed to the CLI as -e)")
    parser.add_argument("--expect-environment", help="stop unless the resolved environment contains this text")
    parser.add_argument("--no-version-check", action="store_true", help="skip the server /version call")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    return parser


def _check_cli() -> tuple[str, str]:
    try:
        result = cli.run(["--version"])
    except cli.CliError as exc:
        return "fail", str(exc)
    version = adapter.parse_version(result.stdout + " " + result.stderr)
    if result.returncode != 0 or version is None:
        return "fail", "could not read the CLI version; is this the Flagsmith CLI?"
    if version[0] < 2:
        return "fail", "CLI v1 (npm) detected; Flagsmith Operator needs CLI v2"
    return "ok", "flagsmith " + ".".join(str(n) for n in version)


def _check_login() -> tuple[str, str]:
    result = cli.run(["auth", "status"])
    if result.returncode == 0:
        return "ok", "credentials present"
    return "fail", "not logged in; run 'flagsmith login' or set static credentials in the environment"


Check = tuple[str, str, str]  # name, status (ok|fail|warn|skipped), detail


def _finish(
    args: argparse.Namespace, checks: list[Check], extras: list[tuple[str, Any]], ready: bool
) -> int:
    """Print one line per check, then the extras and ``ready=``."""
    extras = [*extras, ("ready", ready)]
    if args.json:
        data: dict[str, Any] = {n: {"status": s, "detail": d} for n, s, d in checks}
        data.update(dict(extras))
        print(json.dumps(redact_value(data), indent=2))
    else:
        for name, status, detail in checks:
            print(redact(f"{name}={status}" + (f" ({detail})" if detail else "")))
        print(kv(extras))
    return EXIT_OK if ready else EXIT_PREREQUISITE


def run(args: argparse.Namespace) -> int:
    """Run all checks and print the report."""
    status, detail = _check_cli()
    checks: list[Check] = [("cli", status, detail)]
    if status != "ok":
        checks += [("login", "skipped", ""), ("context", "skipped", ""), ("server", "skipped", "")]
        return _finish(args, checks, [], False)

    status, detail = _check_login()
    checks.append(("login", status, detail))
    if status != "ok":
        checks += [("context", "skipped", ""), ("server", "skipped", "")]
        return _finish(args, checks, [], False)

    try:
        ctx = context.resolve(
            project=args.project,
            environment=args.environment,
            expect_environment=args.expect_environment,
        )
    except context.ContextError as exc:
        checks += [("context", "fail", str(exc)), ("server", "skipped", "")]
        return _finish(args, checks, [], False)
    checks.append(("context", "ok", ""))

    if args.no_version_check:
        checks.append(("server", "skipped", "version check disabled"))
        writes = "unknown"
    else:
        version = context.fetch_server_version(ctx.api_url)
        writes = context.writes_supported(version)
        shown = ".".join(str(n) for n in version) if version else "unknown"
        checks.append(("server", "ok" if writes == "supported" else "warn", f"version {shown}"))

    extras: list[tuple[str, Any]] = [
        ("project", ctx.project),
        ("environment", ctx.environment),
        ("host", ctx.api_url),
        ("production", ctx.production),
        ("writes", writes),
    ]
    return _finish(args, checks, extras, True)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = build_parser().parse_args(argv)
    return guard(lambda: run(args))


if __name__ == "__main__":
    sys.exit(main())
