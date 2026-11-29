#!/usr/bin/env python3
"""Evaluate one feature; retry with all resolved flags if its named lookup fails."""

from __future__ import annotations

import argparse
import re
import sys
from typing import Any

from lib import adapter, cli
from lib.guard import guard
from lib.output import EXIT_EXPECTED_FAILURE, emit


def _trait(text: str) -> str:
    key, separator, _value = text.partition("=")
    if not separator or not key.strip():
        raise argparse.ArgumentTypeError("traits must use KEY=VALUE")
    return text


def _is_unresolved_feature(error: cli.CliError, feature: str) -> bool:
    message = error.stderr or str(error)
    return re.search(
        rf"no flag named\s+['\"]{re.escape(feature)}['\"]\s+was resolved",
        message,
        flags=re.IGNORECASE,
    ) is not None


def _reason_segment(reason: str | None) -> str | None:
    if not reason:
        return None
    for item in reason.split(";"):
        key, separator, value = item.strip().partition("=")
        if separator and key.strip().lower() == "segment":
            return value.strip()
    return None


def _evaluation_args(args: argparse.Namespace, *, all_flags: bool) -> list[str]:
    command = ["evaluate"]
    if not all_flags:
        command.append(args.feature)
    command += ["--identity", args.identity]
    for trait in args.trait:
        command += ["--trait", trait]
    return command


def _emit_evaluation(feature: str, evaluation: adapter.Evaluation, source: str, as_json: bool) -> None:
    emit(
        [
            ("found", True),
            ("feature", feature),
            ("enabled", evaluation.enabled),
            ("value", evaluation.value),
            ("reason", evaluation.reason),
            ("segment", _reason_segment(evaluation.reason)),
            ("evaluation_source", source),
        ],
        as_json=as_json,
    )


def _emit_flag_state(feature: str, flag: adapter.FlagState, as_json: bool) -> None:
    state = "enabled" if flag.enabled else "disabled"
    emit(
        [
            ("found", True),
            ("feature", feature),
            ("evaluation_status", "not-resolved-by-evaluate"),
            ("environment_state", state),
            ("enabled", flag.enabled),
            ("value", flag.value),
            ("state_source", "flag-get-environment"),
            ("message", f"not resolved by evaluate; flag get reports {state} in this environment"),
        ],
        as_json=as_json,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--feature", required=True, help="feature name to evaluate")
    parser.add_argument("--identity", required=True, help="identity identifier")
    parser.add_argument("--trait", action="append", type=_trait, default=[], metavar="KEY=VALUE")
    parser.add_argument("--project", help="project id or name")
    parser.add_argument("--environment", help="environment SDK key")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    return parser


def run(args: argparse.Namespace) -> int:
    """Evaluate by name, then select from all-flags output only for a known resolution error."""
    scope = {"project": args.project, "environment": args.environment}
    try:
        raw: Any = cli.run_json(_evaluation_args(args, all_flags=False), scope=scope)
        evaluations = adapter.parse_evaluation(raw)
        selected = next((item for item in evaluations if item.name == args.feature), None)
        if selected is None:
            raise adapter.AdapterError(
                f"Named evaluation returned no result for feature {args.feature!r}."
            )
        _emit_evaluation(args.feature, selected, "named-feature", args.json)
        return 0
    except cli.CliError as exc:
        if not _is_unresolved_feature(exc, args.feature):
            raise

    evaluations = adapter.parse_evaluation(
        cli.run_json(_evaluation_args(args, all_flags=True), scope=scope)
    )
    selected = next((item for item in evaluations if item.name == args.feature), None)
    if selected is None:
        flag = adapter.find_flag(cli.run_json(["flag", "get", args.feature], scope=scope), args.feature)
        _emit_flag_state(args.feature, flag, args.json)
        return EXIT_EXPECTED_FAILURE
    _emit_evaluation(args.feature, selected, "all-flags-fallback", args.json)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return guard(lambda: run(args))


if __name__ == "__main__":
    sys.exit(main())
