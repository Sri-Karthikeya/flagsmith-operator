"""Tests for the named-evaluation fallback and its read-only state report."""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from argparse import Namespace
from unittest.mock import call, patch

from tests import support
from lib import cli
import evaluate


class EvaluateFallbackTests(unittest.TestCase):
    feature = "fo-test-49d73c76"
    unresolved_error = 'Error: no flag named "fo-test-49d73c76" was resolved'

    def args(self) -> Namespace:
        return Namespace(
            feature=self.feature,
            identity="transient-user",
            trait=["plan=premium"],
            project=None,
            environment=None,
            json=False,
        )

    def test_captured_unresolved_error_retries_and_selects_exact_feature(self) -> None:
        all_flags = json.loads(
            (support.ROOT / "tests" / "fixtures" / "cli_output" / "evaluate_all_flags.json").read_text()
        )
        all_flags["flags"][self.feature] = {
            "name": self.feature, "enabled": False, "value": None, "reason": "STATIC"
        }
        with patch.object(
            evaluate.cli,
            "run_json",
            side_effect=[
                cli.CliError("failed", self.unresolved_error, stderr=self.unresolved_error),
                all_flags,
            ],
        ) as run_json:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = evaluate.run(self.args())

        self.assertEqual(result, 0)
        self.assertEqual(run_json.call_count, 2)
        self.assertEqual(run_json.call_args_list[0], call(
            ["evaluate", self.feature, "--identity", "transient-user", "--trait", "plan=premium"],
            scope={"project": None, "environment": None},
        ))
        self.assertEqual(run_json.call_args_list[1], call(
            ["evaluate", "--identity", "transient-user", "--trait", "plan=premium"],
            scope={"project": None, "environment": None},
        ))
        self.assertIn(f"feature={self.feature}", output.getvalue())
        self.assertIn("enabled=false", output.getvalue())
        self.assertIn("evaluation_source=all-flags-fallback", output.getvalue())

    def test_absent_from_all_flags_reads_and_reports_environment_state(self) -> None:
        all_flags = json.loads(
            (support.ROOT / "tests" / "fixtures" / "cli_output" / "evaluate_all_flags.json").read_text()
        )
        with patch.object(
            evaluate.cli,
            "run_json",
            side_effect=[
                cli.CliError("failed", self.unresolved_error, stderr=self.unresolved_error),
                all_flags,
                {"feature": self.feature, "enabled": False, "value": "waiting"},
            ],
        ) as run_json:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                result = evaluate.run(self.args())

        self.assertEqual(result, 1)
        self.assertEqual(run_json.call_count, 3)
        self.assertEqual(run_json.call_args_list[2], call(
            ["flag", "get", self.feature], scope={"project": None, "environment": None}
        ))
        self.assertIn("evaluation_status=not-resolved-by-evaluate", output.getvalue())
        self.assertIn("environment_state=disabled", output.getvalue())
        self.assertIn("enabled=false", output.getvalue())
        self.assertIn("value=waiting", output.getvalue())

    def test_other_cli_error_does_not_trigger_all_flags_retry(self) -> None:
        other_error = cli.CliError("failed", "Error: network unavailable", stderr="Error: network unavailable")
        with patch.object(evaluate.cli, "run_json", side_effect=other_error) as run_json:
            with self.assertRaises(cli.CliError):
                evaluate.run(self.args())
        run_json.assert_called_once()


if __name__ == "__main__":
    unittest.main()
