"""Resolve host, project and environment through the CLI and refuse to guess."""

from __future__ import annotations

import re
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from lib import adapter, cli

DEFAULT_API_URL = "https://api.flagsmith.com"
MIN_WRITE_VERSION = (2, 263, 0)  # README of flagsmith-cli: flag changes need 2.263.0+

_NON_PROD = re.compile(r"\b(dev|development|staging|stage|test|testing|sandbox|qa|uat|local|demo|preview)\b", re.I)
_PROD = re.compile(r"(prod|prd|live)", re.I)


class ContextError(Exception):
    """The target project or environment is unknown, ambiguous or not the expected one."""


@dataclass(frozen=True)
class Context:
    """The resolved target of a change."""

    project: str
    environment: str
    api_url: str

    @property
    def production(self) -> str:
        """'yes', 'no' or 'unknown'. Only names that clearly say non-production give 'no'."""
        return production_level(self.environment)


def production_level(environment: str) -> str:
    """Classify an environment name conservatively; unknown is treated like production."""
    if _PROD.search(environment):
        return "yes"
    if _NON_PROD.search(environment):
        return "no"
    return "unknown"


def resolve(
    *,
    project: str | None = None,
    environment: str | None = None,
    expect_environment: str | None = None,
) -> Context:
    """Ask the CLI which project and environment it will act on.

    Raises ContextError when either is missing or differs from ``expect_environment``.
    Raises cli.CliError / adapter.AdapterError for CLI problems.
    """
    scope = {"project": project, "environment": environment}
    info = adapter.parse_config(cli.run_json(["config"], scope=scope))
    if not info.project:
        raise ContextError(
            "No project resolved. Run 'flagsmith init' in this folder or pass --project. "
            "Unknown target means stop."
        )
    if not info.environment:
        raise ContextError(
            "No environment resolved. Run 'flagsmith init' or pass --environment. "
            "Unknown target means stop."
        )
    if expect_environment and expect_environment.lower() not in info.environment.lower():
        raise ContextError(
            f"Wrong environment: resolved '{info.environment}' but expected "
            f"'{expect_environment}'. Nothing was changed."
        )
    return Context(info.project, info.environment, info.api_url or DEFAULT_API_URL)


def fetch_server_version(
    api_url: str,
    opener: Callable[..., object] | None = None,
    timeout: int = 5,
) -> tuple[int, int, int] | None:
    """Read the unauthenticated /version endpoint. None means unknown (never 'old')."""
    url = api_url.rstrip("/") + "/version"
    try:
        request = urllib.request.Request(url, headers={"Accept": "application/json"})
        opener_fn = opener or urllib.request.urlopen
        with opener_fn(request, timeout=timeout) as response:  # type: ignore[attr-defined]
            body = response.read(4096).decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError, ValueError):
        return None
    return adapter.parse_version(body)


def writes_supported(version: tuple[int, int, int] | None) -> str:
    """'supported', 'unsupported' or 'unknown' for flag changes on this server."""
    if version is None:
        return "unknown"
    return "supported" if version >= MIN_WRITE_VERSION else "unsupported"
