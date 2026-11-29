"""Remove secrets from text and data before anything is printed or stored.

Inputs: arbitrary text or JSON-like data. Output: the same shape with secrets
replaced by ``[REDACTED]``. Failure modes: none; unknown secret shapes are NOT
detected, so scripts also avoid reading credentials in the first place.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

REDACTED = "[REDACTED]"

_HIDDEN_KEY_RE = re.compile(
    r"(token|secret|passw(or)?d|api[_-]?key|authorization|credential|private[_-]?key"
    r"|server[_-]?side[_-]?key|session)",
    re.IGNORECASE,
)

_Replacement = str | Callable[["re.Match[str]"], str]

# (name, pattern, replacement). Replacement keeps the label and hides the value.
_RULES: list[tuple[str, re.Pattern[str], _Replacement]] = [
    (
        "flagsmith-environment-key",
        re.compile(r"(?i)(\benvironment\s+[^()\r\n]+\s+\()[A-Za-z0-9._~+/=-]{16,}(?=\))"),
        lambda m: f"{m.group(1)}{REDACTED}",
    ),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), REDACTED),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"), REDACTED),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}"), REDACTED),
    ("aws-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b"), REDACTED),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"), REDACTED),
    # Flagsmith docs mention a "ser." prefix for server-side keys.
    ("prefixed-key", re.compile(r"\bser\.[A-Za-z0-9]{16,}"), REDACTED),
    (
        "auth-scheme",
        re.compile(r"(?i)\b(bearer|token)(\s+)[A-Za-z0-9._~+/=-]{16,}"),
        lambda m: f"{m.group(1)}{m.group(2)}{REDACTED}",
    ),
    (
        "json-secret",
        re.compile(
            r'(?i)("[A-Za-z0-9_.-]*(?:api[_-]?key|token|secret|passw(?:or)?d|authorization)'
            r'[A-Za-z0-9_.-]*"\s*:\s*)"[^"]*"'
        ),
        lambda m: f'{m.group(1)}"{REDACTED}"',
    ),
    (
        "assignment",
        re.compile(
            r"(?i)\b([A-Za-z0-9_.-]*(?:api[_-]?key|token|secret|passw(?:or)?d)[A-Za-z0-9_.-]*)"
            r"(\s*[=:]\s*)([\"']?)([^\s\"'<>${}]{6,})\3"
        ),
        lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{REDACTED}{m.group(3)}",
    ),
]


def redact(text: str) -> str:
    """Return ``text`` with known secret shapes replaced by ``[REDACTED]``."""
    for _name, pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text


def redact_value(value: Any) -> Any:
    """Recursively redact strings; string values under secret-like keys are hidden whole."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_value(v) for v in value]
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if isinstance(key, str) and _HIDDEN_KEY_RE.search(key) and isinstance(item, str):
                out[key] = REDACTED
            else:
                out[key] = redact_value(item)
        return out
    return value


def find_secrets(text: str) -> list[str]:
    """Return the names of secret patterns found in ``text`` (used by packaging)."""
    found: list[str] = []
    for name, pattern, _replacement in _RULES:
        for match in pattern.finditer(text):
            if match.group(0).endswith(REDACTED) or REDACTED in match.group(0):
                continue
            found.append(name)
            break
    return found
