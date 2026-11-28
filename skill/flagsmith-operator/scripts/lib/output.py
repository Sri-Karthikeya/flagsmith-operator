"""Compact output helpers, exit codes and the standard approval plan block."""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from typing import Any

from lib.redact import redact, redact_value

EXIT_OK = 0
EXIT_EXPECTED_FAILURE = 1  # mismatch, not restorable, refused on purpose
EXIT_USAGE = 2
EXIT_PREREQUISITE = 3  # CLI missing, not logged in, no context
EXIT_CLI_ERROR = 4  # CLI or network error

PLAN_OPEN = "=== PLAN: approval required ==="
PLAN_CLOSE = "=== END PLAN ==="


def _fmt(value: Any) -> str:
    """Render one value for a key=value line; quote anything with whitespace."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "none"
    text = str(value)
    if text == "" or any(ch.isspace() for ch in text) or '"' in text:
        return json.dumps(text)
    return text


def kv(pairs: Iterable[tuple[str, Any]]) -> str:
    """Return redacted ``key=value`` lines, one per pair, in the given order."""
    return "\n".join(redact(f"{key}={_fmt(value)}") for key, value in pairs)


def emit(pairs: Sequence[tuple[str, Any]], *, as_json: bool) -> None:
    """Print pairs as compact lines, or as one JSON object when ``as_json`` is set."""
    if as_json:
        print(json.dumps(redact_value(dict(pairs)), indent=2, sort_keys=False))
    else:
        print(kv(pairs))


def risk_label(production: str) -> str:
    """Map a production level ('yes', 'no', 'unknown') to a plan risk label."""
    if production == "yes":
        return "HIGH (production environment)"
    if production == "unknown":
        return "HIGH (environment not recognised as non-production; treat as production)"
    return "LOW (non-production environment)"


def plan_block(
    *,
    project: str,
    environment: str,
    resource: str,
    change: str,
    production: str,
    undo: str,
    commands: Sequence[str],
) -> str:
    """Build the standard plan block the agent shows before any write.

    The agent must wait for an explicit yes after showing it.
    """
    lines = [
        PLAN_OPEN,
        f"project:     {project}",
        f"environment: {environment}",
        f"resource:    {resource}",
        f"change:      {change}",
        f"risk:        {risk_label(production)}",
        f"undo:        {undo}",
        "commands:",
        *[f"  $ {cmd}" for cmd in commands],
        'Reply "yes" to apply. Anything else cancels.',
        PLAN_CLOSE,
    ]
    return redact("\n".join(lines))
