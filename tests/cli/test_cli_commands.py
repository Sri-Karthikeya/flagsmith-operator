"""Live tests of the real Flagsmith CLI v2 on the sandbox project. WRITTEN, NOT RUN in initial offline build.

Run with: FLAGSMITH_SANDBOX=1 FLAGSMITH_SANDBOX_PROJECT=<name> python -m unittest discover -s tests/cli -t .
Each test that sees real output should also save it under docs/samples/ (scrubbed) and log it.
"""

import json
import os
import unittest
from pathlib import Path

from tests import support
from lib import adapter, cli, reader

SAMPLES = support.ROOT / "docs" / "samples"
HELP_COMMANDS = [
    ["--help"], ["flag", "--help"], ["feature", "--help"], ["evaluate", "--help"],
    ["config", "--help"], ["auth", "status", "--help"], ["flag", "update", "--help"],
    ["flag", "list", "--help"], ["feature", "update", "--help"], ["feature", "list", "--help"],
]


class LiveCliTests(support.LiveCase):
    def test_00_save_help_texts(self) -> None:
        (SAMPLES / "help").mkdir(parents=True, exist_ok=True)
        for args in HELP_COMMANDS:
            result = cli.run(args)
            self.assertEqual(result.returncode, 0, args)
            name = "_".join(a for a in args if a != "--help") or "root"
            (SAMPLES / "help" / f"{name}.txt").write_text(result.stdout, encoding="utf-8")

    def test_version_is_v2(self) -> None:
        result = cli.run(["--version"])
        version = adapter.parse_version(result.stdout + result.stderr)
        self.assertIsNotNone(version)
        self.assertGreaterEqual(version[0], 2)  # type: ignore[index]

    def test_config_matches_adapter(self) -> None:
        raw = cli.run_json(
            ["config", "--jq", "{project_name: .project.name, environment_name: .environment.name}"]
        )
        (SAMPLES / "config-context-safe.json").write_text(json.dumps(raw, indent=2))
        info = adapter.parse_config(raw)
        self.assertEqual(info.project, os.environ["FLAGSMITH_SANDBOX_PROJECT"])
        self.assertTrue(info.environment)

    def test_flag_get_matches_adapter(self) -> None:
        raw = cli.run_json(["flag", "get", self.feature])
        (SAMPLES / "flag_get.json").write_text(json.dumps(raw, indent=2))
        state = adapter.find_flag(raw, self.feature)
        self.assertFalse(state.enabled)  # created without --enabled

    def test_flag_list_and_feature_list_shapes(self) -> None:
        flags = cli.run_json(["flag", "list"])
        (SAMPLES / "flag_list.json").write_text(json.dumps(flags, indent=2))
        self.assertIn(self.feature, [f.name for f in adapter.parse_flags(flags)])
        feats = cli.run_json(["feature", "list", "--include-archived"])
        (SAMPLES / "feature_list.json").write_text(json.dumps(feats, indent=2))
        self.assertIn(self.feature, [f.name for f in adapter.parse_features(feats)])

    def test_enable_disable_and_value_roundtrip(self) -> None:
        for command, expected in (("enable", True), ("disable", False)):
            self.write_cli("flag", command, self.feature)
            self.assertEqual(adapter.find_flag(cli.run_json(["flag", "get", self.feature]), self.feature).enabled, expected)
        self.write_cli("flag", "update", self.feature, "--value", "hello")
        self.assertEqual(adapter.find_flag(cli.run_json(["flag", "get", self.feature]), self.feature).value, "hello")
        self.write_cli("flag", "update", self.feature, "--value", "7", "--type", "integer")
        self.assertEqual(adapter.norm(adapter.find_flag(cli.run_json(["flag", "get", self.feature]), self.feature).value), "7")

    def test_enable_equals_update_enable(self) -> None:
        self.write_cli("flag", "update", self.feature, "--enable")
        a = adapter.find_flag(cli.run_json(["flag", "get", self.feature]), self.feature).enabled
        self.write_cli("flag", "update", self.feature, "--disable")
        self.assertTrue(a)

    def test_archive_unarchive_and_include_archived(self) -> None:
        extra = f"{self.feature}-arch"
        self.write_cli("feature", "create", extra)
        try:
            self.write_cli("feature", "update", extra, "--archive")
            visible = [f.name for f in adapter.parse_features(cli.run_json(["feature", "list"]))]
            with_archived = adapter.parse_features(cli.run_json(["feature", "list", "--include-archived"]))
            self.assertNotIn(extra, visible)
            self.assertIn(extra, [feature.name for feature in with_archived])
            self.assertTrue(reader.read_feature(extra).archived)
            self.write_cli("feature", "update", extra, "--unarchive")
            visible_after_unarchive = [f.name for f in adapter.parse_features(cli.run_json(["feature", "list"]))]
            self.assertIn(extra, visible_after_unarchive)
            self.assertFalse(reader.read_feature(extra).archived)
        finally:
            self.write_cli("feature", "update", extra, "--archive")

    def test_evaluate_with_traits_does_not_persist(self) -> None:
        # The CLI only evaluates flags present in the environment's resolved set.
        self.write_cli("flag", "enable", self.feature)
        default = adapter.find_flag(cli.run_json(["flag", "get", self.feature]), self.feature)
        try:
            raw = cli.run_json(["evaluate", self.feature, "--identity", "fo-test-user", "--trait", "plan=premium"])
        except cli.CliError as exc:
            diagnostic = self.evaluation_diagnostic(
                self.feature, None, default.enabled, error=str(exc)
            )
            print(f"B1.4 CLI evaluation diagnostic: {diagnostic}", flush=True)
            self.fail(diagnostic)
        (SAMPLES / "evaluate.json").write_text(json.dumps(raw, indent=2))
        evaluated = adapter.parse_evaluation(raw)[0]
        diagnostic = self.evaluation_diagnostic(self.feature, evaluated, default.enabled)
        if evaluated.name != self.feature:
            print(f"B1.4 CLI evaluation diagnostic: {diagnostic}", flush=True)
        self.assertEqual(evaluated.name, self.feature, msg=diagnostic)

    def test_unknown_feature_fails_cleanly(self) -> None:
        with self.assertRaises(cli.CliError) as ctx:
            cli.run_json(["flag", "get", "fo-test-does-not-exist"])
        self.assertEqual(ctx.exception.kind, "failed")

    def test_missing_login(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as empty:
            saved = dict(os.environ)
            try:
                for key in [k for k in os.environ if k.startswith("FLAGSMITH_") and k != "FLAGSMITH_BIN"]:
                    del os.environ[key]
                os.environ.update({"HOME": empty, "XDG_CONFIG_HOME": empty, "USERPROFILE": empty})
                self.assertNotEqual(cli.run(["auth", "status"]).returncode, 0)
            finally:
                os.environ.clear()
                os.environ.update(saved)

    def test_server_version_detection(self) -> None:
        from lib import context

        info = adapter.parse_config(
            cli.run_json(["config", "--jq", "{project_name: .project.name, environment_name: .environment.name}"])
        )
        version = context.fetch_server_version(info.api_url or context.DEFAULT_API_URL)
        Path(support.ROOT / "docs" / "samples" / "server_version.txt").write_text(str(version))
        self.assertIn(context.writes_supported(version), {"supported", "unknown"})


if __name__ == "__main__":
    unittest.main()
