"""Whole-workflow live tests on the sandbox project. WRITTEN, NOT RUN in initial offline build.

Covers B1.1 to B1.5 with the real CLI, plus approval-adjacent safety (production gate, wrong
environment, archive ordering). Agent-level behaviour (does the agent wait for a yes?) is covered
by evals/, not here: scripts never prompt.
"""

import os
import unittest
from collections.abc import Iterator
from contextlib import contextmanager

from tests import support
from lib import adapter, cli, context, store

DEMO = support.ROOT / "tests" / "fixtures" / "demo-app"


class WorkflowTests(support.LiveCase):
    def flag(self) -> adapter.FlagState:
        return adapter.find_flag(cli.run_json(["flag", "get", self.feature]), self.feature)

    @contextmanager
    def restore_candidate(self, operation: str) -> Iterator[None]:
        """Permit one unproven restore only inside the sandbox for this live test."""
        variable = "FLAGSMITH_OPERATOR_TEST_RESTORE_CANDIDATE"
        previous = os.environ.get(variable)
        os.environ[variable] = operation
        try:
            yield
        finally:
            if previous is None:
                os.environ.pop(variable, None)
            else:
                os.environ[variable] = previous

    def test_b11_change_with_snapshot_and_verify(self) -> None:
        self.assertEqual(self.script("preflight.py").returncode, 0)
        snap = self.parse(self.script("snapshot.py", "--feature", self.feature, "--operation", "flag.enable",
                                      "--change", "enable", "--command", "flagsmith flag enable").stdout)
        self.assertIn(snap["restorable"], {"true", "false"})
        self.write_cli("flag", "enable", self.feature)
        verify = self.script("verify_change.py", "--feature", self.feature, "--expect-enabled", "true",
                             "--audit-request", "e2e", "--audit-approval", "test harness")
        self.assertEqual(verify.returncode, 0, verify.stdout)
        self.assertTrue(any(e["type"] == "verify" for e in store.read_audit()))

    def test_undo_roundtrip_only_for_operations_proven_restorable(self) -> None:
        original = self.flag()
        change = "disable" if original.enabled else "enable"
        operation = f"flag.{change}"
        if operation not in adapter.RESTORABLE_OPERATIONS:
            self.skipTest(f"{operation} is not on RESTORABLE_OPERATIONS yet; add it only after this test passes.")
        snap = self.parse(
            self.script("snapshot.py", "--feature", self.feature, "--operation", operation,
                        "--change", f"flag {change}", "--command", f"flagsmith flag {change}").stdout
        )
        sid = snap["snapshot_id"]
        self.write_cli("flag", change, self.feature)
        changed = self.flag()
        self.assertNotEqual(changed.enabled, original.enabled)
        restore = self.script("restore.py", "--snapshot", sid, "--apply")
        self.assertEqual(restore.returncode, 0, restore.stdout)
        self.assertIn("verified=true", restore.stdout)
        restored = self.flag()
        self.assertEqual(restored.enabled, original.enabled)
        self.assertEqual(adapter.norm(restored.value), adapter.norm(original.value))

    def test_undo_restore_disable_returns_enabled_flag(self) -> None:
        self.write_cli("flag", "enable", self.feature)
        original = self.flag()
        self.assertTrue(original.enabled)
        with self.restore_candidate("flag.disable"):
            snap = self.parse(self.script("snapshot.py", "--feature", self.feature,
                                          "--operation", "flag.disable").stdout)
        self.assertEqual(snap["restorable"], "true")
        self.write_cli("flag", "disable", self.feature)
        self.assertFalse(self.flag().enabled)
        with self.restore_candidate("flag.disable"):
            restore = self.script("restore.py", "--snapshot", snap["snapshot_id"], "--apply")
        self.assertEqual(restore.returncode, 0, restore.stdout)
        self.assertIn("verified=true", restore.stdout)
        restored = self.flag()
        self.assertTrue(restored.enabled)
        self.assertEqual(adapter.norm(restored.value), adapter.norm(original.value))

    def test_undo_restore_value_returns_original_value(self) -> None:
        self.write_cli("flag", "update", self.feature, "--value", "before-restore")
        original = self.flag()
        with self.restore_candidate("flag.update"):
            snap = self.parse(self.script("snapshot.py", "--feature", self.feature,
                                          "--operation", "flag.update").stdout)
        self.assertEqual(snap["restorable"], "true")
        self.write_cli("flag", "update", self.feature, "--value", "after-restore")
        self.assertEqual(self.flag().value, "after-restore")
        with self.restore_candidate("flag.update"):
            restore = self.script("restore.py", "--snapshot", snap["snapshot_id"], "--apply")
        self.assertEqual(restore.returncode, 0, restore.stdout)
        self.assertIn("verified=true", restore.stdout)
        restored = self.flag()
        self.assertEqual(restored.enabled, original.enabled)
        self.assertEqual(adapter.norm(restored.value), adapter.norm(original.value))

    def test_b12_segment_rollout_step(self) -> None:
        segment = os.environ.get("FLAGSMITH_SANDBOX_SEGMENT")
        if not segment:
            self.skipTest("Set FLAGSMITH_SANDBOX_SEGMENT to a sandbox segment id or name.")
        override_created = False
        try:
            self.write_cli("flag", "enable", self.feature, "--segment", segment)
            override_created = True
            verify = self.script(
                "verify_change.py", "--feature", self.feature, "--segment", segment, "--expect-enabled", "true"
            )
            self.assertEqual(verify.returncode, 0, verify.stdout)
        finally:
            if override_created:
                # Delete the temporary override; disabling it would leave a persistent off override.
                self.write_cli("flag", "delete", self.feature, "--segment", segment)

    def test_b12_weights_need_a_multivariate_feature(self) -> None:
        result = cli.run(["flag", "update", self.feature, "--weight", "a=50", "--weight", "b=50", "--yes"])
        self.assertNotEqual(result.returncode, 0)  # plain feature has no variants: must fail, not guess

    def test_b13_incident_flow(self) -> None:
        self.write_cli("flag", "enable", self.feature)
        scan = self.script("find_flag_references.py", "--root", str(DEMO), "--flag", self.feature, "--json")
        self.assertEqual(scan.returncode, 0)
        sid = self.parse(self.script("snapshot.py", "--feature", self.feature, "--operation", "flag.disable").stdout)["snapshot_id"]
        self.write_cli("flag", "disable", self.feature)
        self.assertEqual(self.script("verify_change.py", "--feature", self.feature, "--expect-enabled", "false").returncode, 0)
        report = self.script("generate_report.py", "--kind", "operation", "--snapshot", sid,
                             "--finding", "disabled in sandbox", "--assumption", "flag was the cause")
        self.assertLess(report.stdout.index("## FINDINGS"), report.stdout.index("## ASSUMPTIONS"))

    def test_b14_evaluate_matches_environment_default_without_overrides(self) -> None:
        # A seeded, stable flag avoids evaluating a brand-new feature before the SDK sees it.
        feature = "old_banner"
        rows = cli.run_json(["flag", "list"])
        row = next((item for item in rows if item.get("feature") == feature), None)
        self.assertIsNotNone(row, f"Expected seeded sandbox feature {feature!r} in Development.")
        default = adapter.find_flag(cli.run_json(["flag", "get", feature]), feature)
        try:
            evaluated = adapter.parse_evaluation(
                cli.run_json(["evaluate", feature, "--identity", "fo-test-user", "--trait", "plan=free"])
            )[0]
        except cli.CliError as exc:
            diagnostic = self.evaluation_diagnostic(feature, None, default.enabled, error=str(exc))
            print(f"B1.4 e2e evaluation diagnostic: {diagnostic}", flush=True)
            self.fail(diagnostic)

        diagnostic = self.evaluation_diagnostic(feature, evaluated, default.enabled)
        if evaluated.enabled != default.enabled or evaluated.reason != "STATIC":
            # Pytest captures this before tearDownClass archives the temporary feature.
            print(f"B1.4 e2e evaluation diagnostic: {diagnostic}", flush=True)
        self.assertEqual(row.get("segment_overrides"), 0, msg=diagnostic)
        self.assertEqual(row.get("identity_overrides"), 0, msg=diagnostic)
        self.assertEqual(evaluated.enabled, default.enabled, msg=diagnostic)
        self.assertEqual(evaluated.reason, "STATIC", msg=diagnostic)

    def test_b15_archive_after_verification(self) -> None:
        extra = f"{self.feature}-old"
        self.write_cli("feature", "create", extra)
        try:
            scan = self.script("find_flag_references.py", "--root", str(DEMO), "--flag", extra)
            self.assertIn("status=unreferenced-in-repo", scan.stdout)
            snap = self.parse(self.script("snapshot.py", "--kind", "feature", "--feature", extra,
                                          "--operation", "feature.archive").stdout)
            self.write_cli("feature", "update", extra, "--archive")
            verify = self.script("verify_change.py", "--kind", "feature", "--feature", extra, "--expect-archived", "true")
            self.assertEqual(verify.returncode, 0, verify.stdout)
            self.assertIn("snapshot_id", snap)
        finally:
            self.write_cli("feature", "update", extra, "--archive")

    def test_delete_snapshot_is_never_restorable(self) -> None:
        out = self.parse(self.script("snapshot.py", "--kind", "feature", "--feature", self.feature,
                                     "--operation", "feature.delete").stdout)
        self.assertEqual(out["restorable"], "false")

    def test_wrong_environment_is_refused(self) -> None:
        proc = self.script("snapshot.py", "--feature", self.feature, "--expect-environment", "definitely-not-this-env")
        self.assertEqual(proc.returncode, 3)

    def test_production_gate_when_environment_is_not_clearly_non_production(self) -> None:
        if context.resolve().production == "no":
            self.skipTest("Sandbox environment is clearly non-production; gate cannot be exercised live.")
        sid = self.parse(self.script("snapshot.py", "--feature", self.feature).stdout)["snapshot_id"]
        proc = self.script("restore.py", "--snapshot", sid, "--apply")
        self.assertEqual(proc.returncode, 1)  # refused: not restorable or production gate


if __name__ == "__main__":
    unittest.main()
