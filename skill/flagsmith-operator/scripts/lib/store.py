"""Snapshots and the audit log: atomic, append-only, secrets removed."""

from __future__ import annotations

import json
import os
import re
import secrets
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lib.redact import redact_value

HOME_ENV = "FLAGSMITH_OPERATOR_HOME"
_ID_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}$")


class StoreError(Exception):
    """A snapshot or audit operation failed (bad id, missing file, overwrite attempt)."""


def home() -> Path:
    """Runtime data folder: ``$FLAGSMITH_OPERATOR_HOME`` or ``./.flagsmith-operator``."""
    override = os.environ.get(HOME_ENV)
    return Path(override) if override else Path.cwd() / ".flagsmith-operator"


def now_iso() -> str:
    """Current UTC time as ISO 8601 with a Z suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def atomic_write(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` via a temp file in the same folder, then rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", suffix=".part")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def new_snapshot_id() -> str:
    """Return a sortable, unguessable id such as ``20261128T101500Z-1a2b3c4d``."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(4)}"


def _snapshot_path(snapshot_id: str) -> Path:
    if not _ID_RE.match(snapshot_id):
        raise StoreError(f"Invalid snapshot id {snapshot_id!r}. Expected 20261128T101500Z-1a2b3c4d.")
    return home() / "snapshots" / f"{snapshot_id}.json"


def write_snapshot(record: dict[str, Any]) -> tuple[str, Path]:
    """Store a snapshot record once. Snapshots are never overwritten.

    Raises StoreError if the id already exists.
    """
    snapshot_id = str(record.get("id") or new_snapshot_id())
    path = _snapshot_path(snapshot_id)
    if path.exists():
        raise StoreError(f"Snapshot {snapshot_id} already exists; snapshots are append-only.")
    clean = redact_value({**record, "id": snapshot_id})
    atomic_write(path, json.dumps(clean, indent=2, sort_keys=True) + "\n")
    return snapshot_id, path


def read_snapshot(snapshot_id: str) -> dict[str, Any]:
    """Load a snapshot. Raises StoreError if it is missing or unreadable."""
    path = _snapshot_path(snapshot_id)
    if not path.exists():
        raise StoreError(f"Snapshot {snapshot_id} not found under {path.parent}.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StoreError(f"Snapshot {snapshot_id} is unreadable: {exc}") from exc
    if not isinstance(data, dict):
        raise StoreError(f"Snapshot {snapshot_id} is not a JSON object.")
    return data


def audit_path() -> Path:
    """Location of the append-only audit log (JSON lines)."""
    return home() / "audit.jsonl"


def append_audit(event: dict[str, Any]) -> None:
    """Append one redacted JSON line to the audit log. Never rewrites old lines."""
    path = audit_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(redact_value({"time": now_iso(), **event}), sort_keys=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def read_audit() -> list[dict[str, Any]]:
    """Return all audit events in order; skips lines that are not valid JSON objects."""
    path = audit_path()
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events
