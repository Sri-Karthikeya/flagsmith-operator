"""Run the Flagsmith CLI safely: no shell, a timeout, redacted errors."""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from lib.redact import redact

DEFAULT_TIMEOUT = 30


class CliError(Exception):
    """The CLI could not be run or reported a failure.

    ``kind`` is one of: ``missing``, ``timeout``, ``failed``, ``not_json``.
    """

    def __init__(
        self, kind: str, message: str, *, returncode: int | None = None, stderr: str = ""
    ) -> None:
        super().__init__(message)
        self.kind = kind
        self.returncode = returncode
        self.stderr = stderr


@dataclass(frozen=True)
class CliResult:
    """Outcome of one CLI call."""

    args: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


def binary_command() -> list[str]:
    """Return the CLI command. ``FLAGSMITH_BIN`` overrides it (tests use a fake CLI)."""
    override = os.environ.get("FLAGSMITH_BIN")
    if override:
        return shlex.split(override)
    return ["flagsmith"]


def scope_options(scope: Mapping[str, str | None] | None) -> list[str]:
    """Turn a project/environment/organisation scope into CLI options."""
    opts: list[str] = []
    if not scope:
        return opts
    for key, flag in (("project", "-p"), ("environment", "-e"), ("organisation", "--organisation")):
        value = scope.get(key)
        if value:
            opts += [flag, value]
    return opts


def run(
    args: Sequence[str],
    *,
    timeout: int = DEFAULT_TIMEOUT,
    scope: Mapping[str, str | None] | None = None,
) -> CliResult:
    """Run ``flagsmith <args>`` and return the result without judging the exit code.

    Raises CliError(kind='missing') if the binary is absent and kind='timeout' on timeout.
    """
    base = binary_command()
    if not base or shutil.which(base[0]) is None:
        raise CliError(
            "missing",
            "Flagsmith CLI not found on PATH. Install CLI v2 (see the README) "
            "or use advisory mode.",
        )
    cmd = [*base, *scope_options(scope), *args, "--no-input"]
    try:
        proc = subprocess.run(  # noqa: S603 - argument list, shell=False
            cmd,
            shell=False,
            timeout=timeout,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise CliError("timeout", f"CLI timed out after {timeout}s: flagsmith {' '.join(args)}") from exc
    except OSError as exc:
        raise CliError("missing", f"Could not start the Flagsmith CLI: {exc}") from exc
    return CliResult(tuple(args), proc.returncode, proc.stdout, redact(proc.stderr))


def run_json(
    args: Sequence[str],
    *,
    timeout: int = DEFAULT_TIMEOUT,
    scope: Mapping[str, str | None] | None = None,
) -> Any:
    """Run a read command with ``--json`` and return the parsed JSON.

    Raises CliError(kind='failed') on non-zero exit and kind='not_json' on bad output.
    """
    result = run([*args, "--json"], timeout=timeout, scope=scope)
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise CliError(
            "failed",
            f"flagsmith {' '.join(args)} exited {result.returncode}: {redact(detail)[:300]}",
            returncode=result.returncode,
            stderr=result.stderr,
        )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise CliError(
            "not_json",
            f"flagsmith {' '.join(args)} did not return JSON: {redact(result.stdout)[:120]!r}",
        ) from exc
