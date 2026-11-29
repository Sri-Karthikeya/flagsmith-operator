"""Safety and error cases for the scripts: refusals, exit codes, no leaks, no hidden writes."""

import unittest

from tests import support
from lib import store

WRITE_WORDS = ("enable", "disable", "update", "create", "delete")


def wrote(log: str) -> bool:
    return any(f" {w} " in f" {line} " or line.startswith(w) for line in log.splitlines() for w in WRITE_WORDS
               if line.split(" ")[0:2] and ("flag" in line or "feature" in line) and w in line.split())


class SafetyFailureTests(support.Sandbox):
    def calls_text(self) -> str:
        return self.calls.read_text() if self.calls.exists() else ""

    def test_read_scripts_never_write(self) -> None:
        self.script("preflight.py", "--no-version-check")
        self.script("snapshot.py", "--feature", "new-checkout")
        self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true")
        self.script("find_flag_references.py", "--flag", "x", "--from-cli")
        self.assertFalse(wrote(self.calls_text()), self.calls_text())

    def test_restore_without_apply_never_writes(self) -> None:
        sid = self.parse(self.script("snapshot.py", "--feature", "new-checkout").stdout)["snapshot_id"]
        self.script("restore.py", "--snapshot", sid)
        self.assertFalse(wrote(self.calls_text()))

    def test_evaluate_persist_is_never_issued_by_any_script(self) -> None:
        for name in ("preflight.py", "snapshot.py", "verify_change.py"):
            self.script(name, "--feature", "new-checkout") if name != "preflight.py" else self.script(name)
        self.script("evaluate.py", "--feature", "new-checkout", "--identity", "transient-user")
        self.assertNotIn("--persist", self.calls_text())

    def test_evaluate_unresolved_fallback_reports_read_only_flag_state(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="eval_unresolved_missing")
        proc = self.script(
            "evaluate.py", "--feature", "new-checkout", "--identity", "transient-user",
            "--trait", "plan=premium",
        )
        self.assertEqual(proc.returncode, 1)
        self.assertIn("evaluation_status=not-resolved-by-evaluate", proc.stdout)
        self.assertIn("environment_state=enabled", proc.stdout)
        self.assertIn("value=none", proc.stdout)
        calls = self.calls_text()
        self.assertIn("evaluate new-checkout", calls)
        self.assertIn("evaluate --identity transient-user", calls)
        self.assertIn("flag get new-checkout", calls)
        self.assertNotIn("--persist", calls)

    def test_cli_error_leaks_no_secret(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="error")
        proc = self.script("snapshot.py", "--feature", "new-checkout")
        self.assertEqual(proc.returncode, 4)  # the config call fails first; the point is no leak
        self.assertNotIn("0123456789abcdef0123456789abcdef", proc.stdout + proc.stderr)

    def test_not_found_flag_stops_with_clear_error(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="notfound")
        proc = self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true")
        self.assertEqual(proc.returncode, 4)
        self.assertIn("error=", proc.stdout)
        self.assertIn("next=", proc.stdout)

    def test_unexpected_json_shape_stops_and_points_at_assumptions(self) -> None:
        state = {"flags": [{"feature": "x", "on": True}], "features": [], "overrides": {}, "persisted": []}
        self.state.write_text(__import__("json").dumps(state))
        proc = self.script("verify_change.py", "--feature", "x", "--expect-enabled", "true")
        self.assertEqual(proc.returncode, 4)
        self.assertIn("ASSUMPTIONS", proc.stdout)

    def test_snapshot_failure_writes_no_snapshot(self) -> None:
        self.script("snapshot.py", "--feature", "does-not-exist")
        self.assertFalse((self.tmp / "home" / "snapshots").exists())

    def test_wrong_environment_never_reaches_a_write(self) -> None:
        proc = self.script("snapshot.py", "--feature", "new-checkout", "--expect-environment", "production")
        self.assertEqual(proc.returncode, 3)
        self.assertIn("Wrong environment", proc.stdout)
        self.assertFalse((self.tmp / "home").exists())

    def test_path_traversal_snapshot_id_rejected(self) -> None:
        proc = self.script("restore.py", "--snapshot", "../../etc/passwd")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("Invalid snapshot id", proc.stdout)

    def test_audit_log_never_contains_secrets(self) -> None:
        self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true",
                    "--audit-request", "FLAGSMITH_API_KEY=supersecret99 please")
        self.assertNotIn("supersecret99", store.audit_path().read_text())

    def test_help_for_every_script(self) -> None:
        for name in ("preflight.py", "snapshot.py", "restore.py", "verify_change.py", "evaluate.py",
                     "find_flag_references.py", "generate_report.py"):
            proc = self.script(name, "--help")
            self.assertEqual(proc.returncode, 0, name)
            self.assertIn("usage", proc.stdout.lower(), name)

    def test_scripts_never_prompt(self) -> None:
        # stdin is closed; a prompt would hang or crash. All scripts finish with a defined code.
        for args in (("preflight.py", "--no-version-check"), ("snapshot.py", "--feature", "new-checkout")):
            self.assertIn(self.script(*args).returncode, (0, 1, 2, 3, 4))


if __name__ == "__main__":
    unittest.main()
