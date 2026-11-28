"""cli.py failure modes: timeout, non-zero exit, output that is not JSON, missing binary."""

import unittest

from tests import support
from lib import cli


class CliFailureTests(support.Sandbox):
    def test_missing_binary(self) -> None:
        self.set_env(FLAGSMITH_BIN="no-such-binary-xyz")
        with self.assertRaises(cli.CliError) as ctx:
            cli.run(["flag", "list"])
        self.assertEqual(ctx.exception.kind, "missing")
        self.assertIn("advisory mode", str(ctx.exception))

    def test_timeout(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="slow")
        with self.assertRaises(cli.CliError) as ctx:
            cli.run(["flag", "list"], timeout=1)
        self.assertEqual(ctx.exception.kind, "timeout")

    def test_non_zero_exit_is_reported_and_redacted(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="error")
        with self.assertRaises(cli.CliError) as ctx:
            cli.run_json(["flag", "list"])
        err = ctx.exception
        self.assertEqual((err.kind, err.returncode), ("failed", 1))
        self.assertNotIn("0123456789abcdef0123456789abcdef", str(err) + err.stderr)

    def test_output_that_is_not_json(self) -> None:
        self.set_env(FAKE_FLAGSMITH_MODE="notjson")
        with self.assertRaises(cli.CliError) as ctx:
            cli.run_json(["flag", "list"])
        self.assertEqual(ctx.exception.kind, "not_json")

    def test_no_shell_is_used_so_metacharacters_stay_literal(self) -> None:
        result = cli.run(["flag", "get", "x; echo injected"])
        self.assertNotIn("injected\n", result.stdout)
        self.assertIn("x; echo injected", self.calls.read_text())

    def test_no_input_always_added(self) -> None:
        cli.run(["flag", "list"])
        self.assertIn("--no-input", self.calls.read_text())

    def test_scope_options_added(self) -> None:
        cli.run(["flag", "list"], scope={"project": "p1", "environment": "KEY", "organisation": None})
        line = self.calls.read_text().splitlines()[-1]
        self.assertTrue(line.startswith("-p p1 -e KEY flag list"))

    def test_binary_command_default(self) -> None:
        del __import__("os").environ["FLAGSMITH_BIN"]
        self.assertEqual(cli.binary_command(), ["flagsmith"])


if __name__ == "__main__":
    unittest.main()
