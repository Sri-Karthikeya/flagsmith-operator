"""preflight.py with the fake CLI: CLI missing, CLI v1, not logged in, ready."""

import unittest

from tests import support


class PreflightTests(support.Sandbox):
    def test_ready(self) -> None:
        proc = self.script("preflight.py", "--no-version-check")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = self.parse(proc.stdout)
        self.assertEqual(out["ready"], "true")
        self.assertEqual(out["project"], "hackathon-sandbox")
        self.assertEqual(out["production"], "no")
        self.assertTrue(out["cli"].startswith("ok"))

    def test_cli_missing(self) -> None:
        self.set_env(FLAGSMITH_BIN="definitely-not-a-real-flagsmith-binary")
        proc = self.script("preflight.py", "--no-version-check")
        self.assertEqual(proc.returncode, 3)
        self.assertIn("ready=false", proc.stdout)

    def test_cli_v1_rejected(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="v1")
        proc = self.script("preflight.py", "--no-version-check")
        self.assertEqual(proc.returncode, 3)
        self.assertIn("CLI v1", proc.stdout)
        self.assertIn("ready=false", proc.stdout)

    def test_not_logged_in(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="loggedout")
        proc = self.script("preflight.py", "--no-version-check")
        self.assertEqual(proc.returncode, 3)
        self.assertIn("not logged in", proc.stdout)
        self.assertIn("context=skipped", proc.stdout)

    def test_production_detected(self) -> None:
        self.set_env(FAKE_FLAGSMITH_ENV="Production")
        out = self.parse(self.script("preflight.py", "--no-version-check").stdout)
        self.assertEqual(out["production"], "yes")

    def test_unknown_environment_name_is_not_trusted(self) -> None:
        self.set_env(FAKE_FLAGSMITH_ENV="Zq81xK")
        out = self.parse(self.script("preflight.py", "--no-version-check").stdout)
        self.assertEqual(out["production"], "unknown")

    def test_expect_environment_mismatch_stops(self) -> None:
        proc = self.script("preflight.py", "--no-version-check", "--expect-environment", "production")
        self.assertEqual(proc.returncode, 3)
        self.assertIn("Wrong environment", proc.stdout)

    def test_missing_project(self) -> None:
        self.set_env(FAKE_FLAGSMITH_NOPROJECT="1")
        proc = self.script("preflight.py", "--no-version-check")
        self.assertEqual(proc.returncode, 3)
        self.assertIn("No project resolved", proc.stdout)

    def test_json_output(self) -> None:
        import json

        proc = self.script("preflight.py", "--no-version-check", "--json")
        data = json.loads(proc.stdout)
        self.assertTrue(data["ready"])
        self.assertEqual(data["cli"]["status"], "ok")

    def test_help_and_usage_error(self) -> None:
        self.assertEqual(self.script("preflight.py", "--help").returncode, 0)
        self.assertEqual(self.script("preflight.py", "--bogus").returncode, 2)


if __name__ == "__main__":
    unittest.main()
