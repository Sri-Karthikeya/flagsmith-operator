"""store: atomic writes, append-only snapshots and audit log, secrets removed."""

import json
import os
import unittest
from pathlib import Path

from tests import support
from lib import store


class StoreTests(support.Sandbox):
    def test_home_override_and_default(self) -> None:
        self.assertEqual(store.home(), self.tmp / "home")
        del os.environ["FLAGSMITH_OPERATOR_HOME"]
        self.assertEqual(store.home().name, ".flagsmith-operator")

    def test_atomic_write_leaves_no_temp_files(self) -> None:
        target = self.tmp / "x" / "file.txt"
        store.atomic_write(target, "hello")
        self.assertEqual(target.read_text(encoding="utf-8"), "hello")
        self.assertEqual([p.name for p in target.parent.iterdir()], ["file.txt"])

    def test_atomic_write_failure_cleans_up(self) -> None:
        target = self.tmp / "dir"
        target.mkdir()
        with self.assertRaises(OSError):
            store.atomic_write(target, "cannot replace a directory")
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith(".tmp-")], [])

    def test_snapshot_roundtrip_and_redaction(self) -> None:
        sid, path = store.write_snapshot({"name": "f", "token": "abcdef123456", "state": {"a": 1}})
        self.assertTrue(path.exists())
        data = store.read_snapshot(sid)
        self.assertEqual(data["state"], {"a": 1})
        self.assertNotIn("abcdef123456", path.read_text(encoding="utf-8"))

    def test_snapshot_is_append_only(self) -> None:
        sid, _ = store.write_snapshot({"name": "f"})
        with self.assertRaises(store.StoreError):
            store.write_snapshot({"id": sid, "name": "g"})
        self.assertEqual(store.read_snapshot(sid)["name"], "f")

    def test_bad_and_missing_ids(self) -> None:
        for bad in ("../../etc/passwd", "abc", ""):
            with self.assertRaises(store.StoreError):
                store.read_snapshot(bad)
        with self.assertRaises(store.StoreError):
            store.read_snapshot("20261128T101500Z-1a2b3c4d")

    def test_audit_append_only_and_redacted(self) -> None:
        store.append_audit({"type": "a", "note": "FLAGSMITH_API_KEY=supersecret99"})
        store.append_audit({"type": "b"})
        lines = store.audit_path().read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertNotIn("supersecret99", lines[0])
        first = json.loads(lines[0])
        store.append_audit({"type": "c"})
        self.assertEqual(json.loads(store.audit_path().read_text().splitlines()[0]), first)
        self.assertEqual([e["type"] for e in store.read_audit()], ["a", "b", "c"])

    def test_read_audit_skips_garbage_and_missing_file(self) -> None:
        self.assertEqual(store.read_audit(), [])
        store.audit_path().parent.mkdir(parents=True)
        store.audit_path().write_text('not json\n{"type": "ok"}\n[1]\n', encoding="utf-8")
        self.assertEqual([e["type"] for e in store.read_audit()], ["ok"])

    def test_snapshot_id_shape(self) -> None:
        self.assertRegex(store.new_snapshot_id(), r"^\d{8}T\d{6}Z-[0-9a-f]{8}$")
        self.assertIsInstance(store.home(), Path)


if __name__ == "__main__":
    unittest.main()
