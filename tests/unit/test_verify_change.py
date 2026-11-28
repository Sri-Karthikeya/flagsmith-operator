"""verify_change.py: match, mismatch, unreadable, usage."""

import unittest

from tests import support
from lib import store


class VerifyTests(support.Sandbox):
    def test_match(self) -> None:
        proc = self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(self.parse(proc.stdout)["match"], "true")

    def test_mismatch_lists_fields(self) -> None:
        proc = self.script("verify_change.py", "--feature", "banner-text", "--expect-enabled", "false",
                           "--expect-value", "Other")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("diff.enabled", proc.stdout)
        self.assertIn("diff.value", proc.stdout)
        self.assertEqual(self.parse(proc.stdout)["match"], "false")

    def test_value_compare_is_string_normalised(self) -> None:
        proc = self.script("verify_change.py", "--feature", "max-items", "--expect-value", "10")
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_unreadable_is_exit_4(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="error")
        proc = self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true")
        self.assertEqual(proc.returncode, 4)
        self.assertNotIn("0123456789abcdef0123456789abcdef", proc.stdout)

    def test_not_json_is_exit_4(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="notjson")
        proc = self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true")
        self.assertEqual(proc.returncode, 4)
        self.assertIn("did not return JSON", proc.stdout)

    def test_usage_errors(self) -> None:
        self.assertEqual(self.script("verify_change.py", "--feature", "x").returncode, 2)
        self.assertEqual(self.script("verify_change.py", "--feature", "x", "--expect-enabled", "maybe").returncode, 2)
        self.assertEqual(
            self.script("verify_change.py", "--feature", "x", "--kind", "feature").returncode, 2)

    def test_feature_archive_check(self) -> None:
        ok = self.script("verify_change.py", "--kind", "feature", "--feature", "old-onboarding",
                         "--expect-archived", "true")
        bad = self.script("verify_change.py", "--kind", "feature", "--feature", "dark-mode",
                          "--expect-archived", "true")
        self.assertEqual((ok.returncode, bad.returncode), (0, 1))

    def test_audit_fields_written(self) -> None:
        self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true",
                    "--audit-request", "turn it on", "--audit-approval", "explicit yes")
        event = store.read_audit()[-1]
        self.assertEqual((event["type"], event["result"], event["approval"]), ("verify", "match", "explicit yes"))

    def test_no_audit_without_options(self) -> None:
        self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true")
        self.assertEqual(store.read_audit(), [])

    def test_override_scope_passed_through(self) -> None:
        self.script("verify_change.py", "--feature", "new-checkout", "--expect-enabled", "true", "--segment", "12")
        self.assertIn("--segment 12", self.calls.read_text())


if __name__ == "__main__":
    unittest.main()
