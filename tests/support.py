"""Shared test helpers: paths, a sandboxed environment for the fake CLI, a script runner."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill" / "flagsmith-operator" / "scripts"
FAKE = ROOT / "tests" / "fakes" / "flagsmith_fake.py"
for _p in (str(ROOT), str(SCRIPTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


class Sandbox(unittest.TestCase):
    """Test case with a temp home, a fake-CLI state file and helpers to run scripts."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.state = self.tmp / "state.json"
        self.calls = self.tmp / "calls.log"
        self.env: dict[str, str] = {
            **{k: v for k, v in os.environ.items() if not k.startswith(("FAKE_", "FLAGSMITH"))},
            "FLAGSMITH_BIN": f"{shlex.quote(sys.executable)} {shlex.quote(str(FAKE))}",
            "FLAGSMITH_OPERATOR_HOME": str(self.tmp / "home"),
            "FAKE_FLAGSMITH_STATE": str(self.state),
            "FAKE_FLAGSMITH_LOG": str(self.calls),
        }
        self._saved = dict(os.environ)
        os.environ.update(self.env)
        self.addCleanup(self._restore_env)

    def _restore_env(self) -> None:
        os.environ.clear()
        os.environ.update(self._saved)

    def set_env(self, **values: str) -> None:
        """Change fake-CLI behaviour for both subprocess and in-process calls."""
        self.env.update(values)
        os.environ.update(values)

    def script(self, name: str, *args: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
        """Run one of the skill scripts in a subprocess."""
        return subprocess.run(
            [sys.executable, str(SCRIPTS / name), *args],
            capture_output=True,
            text=True,
            env=self.env,
            cwd=str(self.tmp),
            timeout=timeout,
            check=False,
        )

    @staticmethod
    def parse(stdout: str) -> dict[str, str]:
        """Parse key=value lines into a dict (first occurrence wins)."""
        out: dict[str, str] = {}
        for line in stdout.splitlines():
            if "=" in line and not line.startswith(("===", " ")):
                key, _, value = line.partition("=")
                out.setdefault(key, value)
        return out

    def flag_state(self, name: str) -> dict[str, Any]:
        """Read a flag straight from the fake CLI's state file."""
        data = json.loads(self.state.read_text(encoding="utf-8"))
        return next(f for f in data["flags"] if f["feature"] == name)  # type: ignore[no-any-return]

    def make_restorable(self, *operations: str) -> None:
        """Pretend Codex proved undo for these operations (unit tests only)."""
        from lib import adapter

        saved = list(adapter.RESTORABLE_OPERATIONS)
        adapter.RESTORABLE_OPERATIONS.extend(operations)
        self.addCleanup(lambda: adapter.RESTORABLE_OPERATIONS.__setitem__(slice(None), saved))


def require_sandbox() -> None:
    """Skip unless FLAGSMITH_SANDBOX=1 and the active project is the declared sandbox project.

    Live tests (tests/cli, tests/e2e) call this first so they can never touch a real project.
    """
    if os.environ.get("FLAGSMITH_SANDBOX") != "1":
        raise unittest.SkipTest("Live test: set FLAGSMITH_SANDBOX=1 (see docs/TESTING.md).")
    expected = os.environ.get("FLAGSMITH_SANDBOX_PROJECT")
    if not expected:
        raise unittest.SkipTest("Refusing: FLAGSMITH_SANDBOX_PROJECT is not set.")
    from lib import adapter, cli

    info = adapter.parse_config(
        cli.run_json(["config", "--jq", "{project_name: .project.name, environment_name: .environment.name}"])
    )
    if info.project != expected:
        raise unittest.SkipTest(
            f"Refusing to run: active project {info.project!r} is not the sandbox project {expected!r}."
        )
    if info.environment != "Development":
        raise unittest.SkipTest(
            f"Refusing to run: active environment {info.environment!r} is not Development."
        )


class LiveCase(unittest.TestCase):
    """Base for live tests: guarded, with a private home and a unique throwaway feature name."""

    feature = ""

    @classmethod
    def setUpClass(cls) -> None:
        require_sandbox()
        import secrets

        cls.feature = f"fo-test-{secrets.token_hex(4)}"
        cls._tmp = tempfile.TemporaryDirectory()
        cls.home = Path(cls._tmp.name)
        os.environ["FLAGSMITH_OPERATOR_HOME"] = str(cls.home)
        from lib import cli

        result = cli.run(["feature", "create", cls.feature, "--description", "flagsmith-operator live test", "--yes"])
        if result.returncode != 0:
            raise RuntimeError(f"Could not create live test feature; stderr: {result.stderr or '<empty>'}")

    @classmethod
    def tearDownClass(cls) -> None:
        from lib import cli

        if cls.feature:
            cli.run(["feature", "update", cls.feature, "--archive", "--yes"])  # archive, never delete
        cls._tmp.cleanup()

    def script(self, name: str, *args: str) -> subprocess.CompletedProcess[str]:
        """Run a skill script against the live CLI."""
        return subprocess.run(
            [sys.executable, str(SCRIPTS / name), *args],
            capture_output=True, text=True, timeout=120, check=False,
            env={**os.environ, "FLAGSMITH_OPERATOR_HOME": str(self.home)},
        )

    def write_cli(self, *args: str) -> Any:
        """Run an already-approved write non-interactively and preserve redacted CLI diagnostics."""
        from lib import cli

        result = cli.run([*args, "--yes"])
        self.assertEqual(
            result.returncode,
            0,
            f"flagsmith {' '.join(args)} failed with exit {result.returncode}; stderr: "
            f"{result.stderr.strip() or '<empty>'}",
        )
        return result

    @staticmethod
    def parse(stdout: str) -> dict[str, str]:
        """Parse key=value lines (first occurrence wins)."""
        return Sandbox.parse(stdout)

    @staticmethod
    def evaluation_diagnostic(
        feature: str,
        evaluation: Any | None,
        default_enabled: bool,
        error: str | None = None,
    ) -> str:
        """Format the evaluation and environment default without exposing known secrets."""
        from lib.redact import redact_value

        reason = None if evaluation is None else evaluation.reason
        segment_name = None
        if reason:
            for part in reason.split(";"):
                key, separator, value = part.strip().partition("=")
                if separator and key.strip().lower() == "segment":
                    segment_name = value.strip()
                    break
        details = redact_value({
            "feature": feature,
            "evaluation": {
                "enabled": None if evaluation is None else evaluation.enabled,
                "value": None if evaluation is None else evaluation.value,
                "reason": reason,
                "segment_name": segment_name,
            },
            "environment_default": {"enabled": default_enabled},
            "evaluation_error": error,
        })
        return json.dumps(details, sort_keys=True)
