# Test log

One row per test run by anyone. Evidence files are raw output in `docs/evidence/`.

| Date | Who | What was run | Result | Evidence | Notes |
|---|---|---|---|---|---|
| 2026-11-28 | Claude web | `python -m unittest discover -s tests/unit -t . -v` | 136 passed, 0 failed, 0 skipped | [2026-1128_unit.txt](evidence/2026-1128_unit.txt) | Fake CLI, hand-written fixtures. Not pytest (not installable). |
| 2026-11-28 | Claude web | `python -m unittest discover -s tests/failure -t . -v` | 20 passed, 0 failed, 0 skipped | [2026-1128_failure.txt](evidence/2026-1128_failure.txt) | Timeout, missing binary, bad JSON, redaction, refusals. |
| 2026-11-28 | Claude web | `tests/cli` and `tests/e2e` without `FLAGSMITH_SANDBOX` | 0 run, 2 classes skipped (as designed) | [2026-1128_live_skipped.txt](evidence/2026-1128_live_skipped.txt) | Live suites are written, **not run**. |
| 2026-11-28 | Claude web | `tests/e2e` with `FLAGSMITH_SANDBOX=1`, wrong project, fake CLI | refused (skipped with message) | [2026-1128_sandbox_guard.txt](evidence/2026-1128_sandbox_guard.txt) | Proves the guard refuses a project that is not the sandbox. |
| 2026-11-28 | Claude web | `python -m compileall` + AST check (stand-in for ruff, mypy) | compile ok; 2 notes (deliberate `# noqa: F401` path-setup imports in tests) | [2026-1128_static.txt](evidence/2026-1128_static.txt) | **`ruff check .` and `mypy --strict skill` were NOT run.** |
| 2026-11-28 | Claude web | `python package_skill.py` | built, 24 files, 41312 bytes | [2026-1128_package.txt](evidence/2026-1128_package.txt) | Validation, path check and secret scan passed. |
| 2026-11-28 | Claude web | ZIP structure check | root `flagsmith-operator/`, no tests/docs/evals/pycache, archive ok | [2026-1128_zip_listing.txt](evidence/2026-1128_zip_listing.txt) | |
| 2026-11-28 | Claude web | secret scan (whole repo) and SKILL.md size check | none in `skill/`; SKILL.md body 76 lines; description 548 chars; references 38-72 lines | [2026-1128_secret_scan_and_size.txt](evidence/2026-1128_secret_scan_and_size.txt) | Hits outside `skill/` are deliberate fake tokens in tests and the fake CLI. |
| 2026-11-28 | Codex | T0 baseline: required files, Python venv, dependency install, pytest, ruff, mypy, package build | all required files present; dependency install blocked by network; pytest/ruff/mypy unavailable; package build passed (24 files, 41,312 bytes) | [2026-11-28_T0.txt](evidence/2026-11-28_T0.txt) | No live CLI/account access. T1 pending. |
| 2026-11-28 | Codex | T1 prerequisite: `Get-Command flagsmith` | CLI not installed | [2026-11-28_T1-prerequisite.txt](evidence/2026-11-28_T1-prerequisite.txt) | Stopped before installing; Part B requires human approval first. |
| 2026-11-28 | Codex | T0 rerun after network access: install pytest/ruff/mypy, pytest unit+failure, Ruff, strict mypy, package build | 156 passed; Ruff passed; mypy failed with 4 type errors; package build passed (24 files, 41,312 bytes) | [2026-11-28_T0-network-enabled.txt](evidence/2026-11-28_T0-network-enabled.txt) | pytest 9.2.0, ruff 0.17.6, mypy 2.4.1; packages installed in `.venv`. |
| 2026-11-28 | Codex | T1: install official Flagsmith CLI v2.0.0; run version/root help and capture Batch 1 group/subcommand help | installed user-level; version and all 22 help captures exited 0 | [2026-11-28_T1.txt](evidence/2026-11-28_T1.txt) | Installer reviewed first; SHA-256 and install details in evidence. Help files in `docs/samples/help/`; matrix corrected. No auth commands run. |
