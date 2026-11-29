"""snapshot.py and restore.py with the fake CLI."""

import unittest

from tests import support
from lib import store


class SnapshotRestoreTests(support.Sandbox):
    def snap(self, *extra: str) -> dict[str, str]:
        proc = self.script("snapshot.py", "--feature", "banner-text", *extra)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return self.parse(proc.stdout)

    def test_snapshot_saves_state_for_unproven_feature_archive_operation(self) -> None:
        out = self.snap("--operation", "feature.archive")
        self.assertEqual(out["restorable"], "false")
        self.assertIn("note", out)
        record = store.read_snapshot(out["snapshot_id"])
        self.assertEqual(record["state"]["value"], "Welcome")
        self.assertEqual(record["environment"], "Development")
        self.assertTrue(record["restore_commands"])

    def test_snapshot_prints_plan_block_when_change_given(self) -> None:
        proc = self.script("snapshot.py", "--feature", "new-checkout", "--change", "disable it",
                           "--command", "flagsmith flag disable new-checkout")
        self.assertIn("=== PLAN: approval required ===", proc.stdout)
        self.assertIn("$ flagsmith flag disable new-checkout", proc.stdout)
        self.assertIn("restorable=true", proc.stdout)
        self.assertIn("undo:        python scripts/restore.py --snapshot", proc.stdout)

    def test_snapshot_flags_production_as_high_risk(self) -> None:
        self.set_env(FAKE_FLAGSMITH_ENV="Production")
        proc = self.script("snapshot.py", "--feature", "new-checkout", "--change", "c", "--command", "x")
        self.assertIn("HIGH (production environment)", proc.stdout)

    def test_snapshot_refuses_wrong_environment(self) -> None:
        proc = self.script("snapshot.py", "--feature", "new-checkout", "--expect-environment", "production")
        self.assertEqual(proc.returncode, 3)
        self.assertFalse((self.tmp / "home" / "snapshots").exists())

    def test_delete_is_never_restorable_even_if_listed(self) -> None:
        proc = self.script("snapshot.py", "--feature", "legacy-export", "--kind", "feature",
                           "--operation", "feature.delete")
        out = self.parse(proc.stdout)
        self.assertEqual(out["restorable"], "false")
        self.assertIn("cannot be undone", proc.stdout)
        self.assertEqual(store.read_snapshot(out["snapshot_id"])["restore_commands"], [])

    def test_snapshot_feature_kind_records_archive_state(self) -> None:
        proc = self.script("snapshot.py", "--feature", "old-onboarding", "--kind", "feature")
        record = store.read_snapshot(self.parse(proc.stdout)["snapshot_id"])
        self.assertTrue(record["state"]["archived"])

    def test_snapshot_unknown_feature(self) -> None:
        proc = self.script("snapshot.py", "--feature", "no-such-flag")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("error=", proc.stdout)

    def test_restore_dry_run_not_restorable_shows_unproven_commands(self) -> None:
        sid = self.snap("--operation", "feature.archive")["snapshot_id"]
        proc = self.script("restore.py", "--snapshot", sid)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("restorable=false", proc.stdout)
        self.assertIn("unproven_manual_commands", proc.stdout)

    def test_restore_apply_refused_when_not_restorable(self) -> None:
        sid = self.snap("--operation", "feature.archive")["snapshot_id"]
        proc = self.script("restore.py", "--snapshot", sid, "--apply")
        self.assertEqual(proc.returncode, 1)
        self.assertNotIn("update", self.calls.read_text() if self.calls.exists() else "")

    def test_restore_missing_snapshot(self) -> None:
        proc = self.script("restore.py", "--snapshot", "20261128T101500Z-1a2b3c4d")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not found", proc.stdout)


class RestoreApplyTests(support.Sandbox):
    """--apply is exercised in-process so the restorable list can be set."""

    def run_restore(self, *args: str) -> tuple[int, str]:
        import contextlib
        import io

        import restore

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = restore.main(list(args))
        return code, buf.getvalue()

    def record(self, **over: object) -> str:
        base = {
            "project": "operator-sandbox", "environment": "Development", "kind": "flag",
            "name": "banner-text", "scope": {"segment": None, "identifier": None},
            "operation": "flag.update", "restorable": True,
            "state": {"name": "banner-text", "enabled": True, "value": "Welcome!",
                      "value_type": "string", "feature_id": 12},
            "restore_commands": [["flag", "enable", "banner-text"],
                                 ["flag", "update", "banner-text", "--value", "Welcome!", "--type", "string"]],
        }
        sid, _ = store.write_snapshot({**base, **over})
        return sid

    def change_then_restore(self, env: str = "Development", *extra: str) -> tuple[int, str]:
        self.set_env(FAKE_FLAGSMITH_ENV=env)
        self.make_restorable("flag.update")
        sid = self.record(environment=env)
        self.script("snapshot.py", "--feature", "new-checkout")  # creates state file via first read
        from lib import cli

        cli.run(["flag", "disable", "banner-text"])
        cli.run(["flag", "update", "banner-text", "--value", "Changed"])
        self.assertFalse(self.flag_state("banner-text")["enabled"])
        return self.run_restore("--snapshot", sid, "--apply", *extra)

    def test_dry_run_is_default_and_does_not_write(self) -> None:
        self.make_restorable("flag.update")
        self.script("snapshot.py", "--feature", "new-checkout")  # creates the state file
        sid = self.record()
        code, out = self.run_restore("--snapshot", sid)
        self.assertEqual(code, 0, out)
        self.assertIn("dry_run=true", out)
        self.assertIn("=== PLAN", out)
        self.assertNotIn("flag enable banner-text", self.calls.read_text())

    def test_apply_restores_and_verifies(self) -> None:
        code, out = self.change_then_restore()
        self.assertEqual(code, 0, out)
        self.assertIn("restored=true", out)
        self.assertIn("verified=true", out)
        state = self.flag_state("banner-text")
        self.assertEqual((state["enabled"], state["value"]), (True, "Welcome!"))

    def test_apply_in_production_needs_confirmation(self) -> None:
        code, out = self.change_then_restore("Production")
        self.assertEqual(code, 1)
        self.assertIn("production gate", out)
        self.assertFalse(self.flag_state("banner-text")["enabled"])

    def test_apply_in_production_with_confirmation(self) -> None:
        code, out = self.change_then_restore("Production", "--confirm-production")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.flag_state("banner-text")["enabled"])

    def test_apply_unknown_environment_name_is_treated_as_production(self) -> None:
        code, out = self.change_then_restore("Zq81xK")
        self.assertEqual(code, 1)
        self.assertIn("production gate", out)

    def test_wrong_environment_refused(self) -> None:
        self.make_restorable("flag.update")
        sid = self.record(environment="Staging")
        code, out = self.run_restore("--snapshot", sid, "--apply")
        self.assertEqual(code, 1)
        self.assertIn("wrong target", out)

    def test_wrong_project_refused(self) -> None:
        self.make_restorable("flag.update")
        sid = self.record(project="some-other-project")
        code, out = self.run_restore("--snapshot", sid, "--apply")
        self.assertEqual(code, 1)
        self.assertIn("wrong target", out)

    def test_audit_trail_written_on_apply(self) -> None:
        self.change_then_restore()
        types = [e["type"] for e in store.read_audit()]
        self.assertIn("restore-start", types)
        self.assertIn("restore-done", types)

    def test_failed_step_stops_and_reports(self) -> None:
        self.make_restorable("flag.update")
        sid = self.record(restore_commands=[["flag", "enable", "no-such-flag"], ["flag", "disable", "banner-text"]])
        code, out = self.run_restore("--snapshot", sid, "--apply")
        self.assertEqual(code, 4)
        self.assertIn("failed_step=1", out)
        self.assertNotIn("disable banner-text", self.calls.read_text())


if __name__ == "__main__":
    unittest.main()
