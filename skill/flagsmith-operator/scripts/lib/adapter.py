"""The ONLY place that reads Flagsmith CLI JSON.

Field paths below match scrubbed CLI captures. ASSUMPTIONS lists only fields that
the available live captures did not establish.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

ASSUMPTIONS: list[str] = [
    "The safe config capture exposes project_name and environment_name only. API host parsing remains unverified; context uses the documented Cloud default unless explicitly configured.",
    "Captured flag values are null or strings. Integer and boolean remote value type inference has not been confirmed by a live capture.",
    "Captured evaluate responses use name, enabled, value, and reason; no variant field was present, so variant parsing remains optional and unverified.",
]

# Codex adds an operation here only after its matrix row says Undo tested = yes.
RESTORABLE_OPERATIONS: list[str] = ["flag.enable", "flag.disable", "flag.update"]

# Deleting is never restorable, whatever the list above says.
NEVER_RESTORABLE: tuple[str, ...] = ("feature.delete", "flag.delete")


class AdapterError(Exception):
    """The CLI output did not have the expected shape."""


@dataclass(frozen=True)
class FlagState:
    """One flag's state in one environment (or one override)."""

    name: str
    enabled: bool
    value: Any = None
    value_type: str | None = None
    feature_id: Any = None


@dataclass(frozen=True)
class FeatureInfo:
    """One feature definition."""

    name: str
    feature_id: Any = None
    archived: bool | None = None
    description: str | None = None


@dataclass(frozen=True)
class ContextInfo:
    """Project, environment and host as the CLI resolved them."""

    project: str | None
    environment: str | None
    api_url: str | None


@dataclass(frozen=True)
class Evaluation:
    """What an SDK resolves for one feature."""

    name: str
    enabled: bool
    value: Any = None
    reason: str | None = None
    variant: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


_MISSING = object()


def _dig(obj: Any, path: Sequence[str]) -> Any:
    cur = obj
    for key in path:
        if not isinstance(cur, Mapping) or key not in cur:
            return _MISSING
        cur = cur[key]
    return cur


def _first(obj: Any, paths: Sequence[Sequence[str]], label: str) -> Any:
    """Return the first present path, or raise AdapterError naming what was tried."""
    for path in paths:
        got = _dig(obj, path)
        if got is not _MISSING:
            return got
    tried = ", ".join(".".join(p) for p in paths)
    raise AdapterError(f"Expected field '{label}' (looked at: {tried}) is missing in CLI output.")


def _first_opt(obj: Any, paths: Sequence[Sequence[str]]) -> Any:
    for path in paths:
        got = _dig(obj, path)
        if got is not _MISSING:
            return got
    return None


def _scalar(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, Mapping):
        for key in ("name", "id", "value"):
            if value.get(key) not in (None, ""):
                return str(value[key])
        return None
    text = str(value)
    return text or None


def infer_type(value: Any) -> str | None:
    """Infer the CLI value type from a JSON value (bool before int on purpose)."""
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, str):
        return "string"
    return None


def as_list(data: Any) -> list[Any]:
    """Return a captured list-command array."""
    if isinstance(data, list):
        return data
    raise AdapterError("Expected a JSON array from the CLI.")


def parse_flag(obj: Any) -> FlagState:
    """Parse one flag object. Raises AdapterError if name or enabled is missing."""
    name = _first(obj, [("feature",)], "feature")
    enabled = _first(obj, [("enabled",)], "enabled")
    if not isinstance(enabled, bool):
        raise AdapterError(f"Field 'enabled' for {name!r} is not a boolean: {enabled!r}.")
    value = _first_opt(obj, [("value",)])
    fid = None
    return FlagState(str(name), enabled, value, infer_type(value), fid)


def parse_flags(data: Any) -> list[FlagState]:
    """Parse the result of ``flag list``."""
    return [parse_flag(item) for item in as_list(data)]


def find_flag(data: Any, name: str) -> FlagState:
    """Parse ``flag get`` output, which may be one object or a one-item list."""
    items = as_list(data) if isinstance(data, list) else [data]
    for item in items:
        state = parse_flag(item)
        if state.name == name:
            return state
    raise AdapterError(f"Feature {name!r} not found in CLI output.")


def parse_features(data: Any) -> list[FeatureInfo]:
    """Parse the result of ``feature list``."""
    out: list[FeatureInfo] = []
    for item in as_list(data):
        name = _first(item, [("name",)], "name")
        archived = _first_opt(item, [("is_archived",)])
        desc = _first_opt(item, [("description",)])
        out.append(
            FeatureInfo(
                str(name),
                _first_opt(item, [("id",)]),
                archived if isinstance(archived, bool) else None,
                None if desc is None else str(desc),
            )
        )
    return out


def parse_config(data: Any) -> ContextInfo:
    """Parse ``flagsmith config --json``. Missing parts come back as None."""
    if not isinstance(data, Mapping):
        raise AdapterError("Expected a JSON object from 'flagsmith config'.")
    return ContextInfo(
        _scalar(_first_opt(data, [("project_name",), ("project", "name")])),
        _scalar(_first_opt(data, [("environment_name",), ("environment", "name")])),
        None,
    )


def parse_evaluation(data: Any) -> list[Evaluation]:
    """Parse named-feature and all-flags ``flagsmith evaluate`` JSON output."""
    if isinstance(data, Mapping) and isinstance(data.get("flags"), Mapping):
        # The CLI all-flags form wraps a feature-name keyed object in a schema envelope.
        items = list(data["flags"].values())
    elif isinstance(data, list):
        items = data
    else:
        items = [data]
    out: list[Evaluation] = []
    for item in items:
        name = _first(item, [("name",)], "name")
        enabled = _first(item, [("enabled",)], "enabled")
        if not isinstance(enabled, bool):
            raise AdapterError(f"Field 'enabled' for {name!r} is not a boolean: {enabled!r}.")
        value = _first_opt(item, [("value",)])
        reason = _first_opt(item, [("reason",)])
        variant = _first_opt(item, [("variant",)])
        out.append(
            Evaluation(
                str(name),
                enabled,
                value,
                None if reason is None else str(reason),
                None if variant is None else str(variant),
            )
        )
    return out


def parse_version(text: str) -> tuple[int, int, int] | None:
    """Pull the first x.y.z out of text (assumptions A9, A11). None if absent."""
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def norm(value: Any) -> str | None:
    """Normalise a value for comparison: booleans become 'true'/'false', others str()."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def state_to_dict(state: FlagState) -> dict[str, Any]:
    """Serialise a FlagState for snapshots."""
    return {
        "name": state.name,
        "enabled": state.enabled,
        "value": state.value,
        "value_type": state.value_type,
        "feature_id": state.feature_id,
    }


def state_from_dict(data: Mapping[str, Any]) -> FlagState:
    """Rebuild a FlagState from a snapshot."""
    return FlagState(
        str(data["name"]),
        bool(data["enabled"]),
        data.get("value"),
        data.get("value_type"),
        data.get("feature_id"),
    )


def _target(segment: str | None, identifier: str | None) -> list[str]:
    opts: list[str] = []
    if segment:
        opts += ["--segment", segment]
    if identifier:
        opts += ["--identifier", identifier]
    return opts


def restore_commands(
    state: FlagState, *, segment: str | None = None, identifier: str | None = None
) -> list[list[str]]:
    """CLI argument lists that would put a flag back to ``state``.

    Uses only documented commands: ``flag enable|disable`` and ``flag update --value/--type``.
    """
    target = _target(segment, identifier)
    cmds: list[list[str]] = [
        ["flag", "enable" if state.enabled else "disable", state.name, *target]
    ]
    if state.value is not None:
        update = ["flag", "update", state.name, "--value", str(norm(state.value))]
        if state.value_type:
            update += ["--type", state.value_type]
        cmds.append([*update, *target])
    return cmds


def restore_feature_commands(feature: FeatureInfo) -> list[list[str]]:
    """Commands that put a feature's archive state back. Empty if the state is unknown."""
    if feature.archived is None:
        return []
    flag = "--archive" if feature.archived else "--unarchive"
    return [["feature", "update", feature.name, flag]]


def is_restorable(operation: str, *, project: str | None = None, environment: str | None = None) -> bool:
    """Check proven operations, or one explicitly selected candidate in the guarded sandbox."""
    if operation in RESTORABLE_OPERATIONS and operation not in NEVER_RESTORABLE:
        return True
    candidate = os.environ.get("FLAGSMITH_OPERATOR_TEST_RESTORE_CANDIDATE")
    return (
        candidate == operation
        and operation not in NEVER_RESTORABLE
        and os.environ.get("FLAGSMITH_SANDBOX") == "1"
        and bool(project)
        and project == os.environ.get("FLAGSMITH_SANDBOX_PROJECT")
        and environment == "Development"
    )
