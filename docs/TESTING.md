# Testing

All commands run from the repository root. Python 3.10+; no packages are needed for the offline suites.

| Folder | Needs | Run | Run context |
|---|---|---|---|
| `tests/unit` | nothing (fake CLI, no network) | `python -m unittest discover -s tests/unit -t .` or `pytest tests/unit` | offline; also runs in CI |
| `tests/failure` | nothing (offline error and safety cases) | `python -m unittest discover -s tests/failure -t .` or `pytest tests/failure` | offline; also runs in CI |
| `tests/cli` | Flagsmith CLI v2, login, **sandbox project** | see below | logged-in CLI and sandbox project |
| `tests/e2e` | same as `tests/cli` | see below | logged-in CLI and sandbox project |

Tests are `unittest.TestCase` classes, so both runners work. (The initial offline build used `unittest` because pytest,
ruff and mypy could not be installed in the build sandbox; CI installs them.)

## Live sandbox tests

```bash
export FLAGSMITH_SANDBOX=1
export FLAGSMITH_SANDBOX_PROJECT="<exact sandbox project name>"
python -m unittest discover -s tests/cli -t . -v
python -m unittest discover -s tests/e2e -t . -v
```

Optional: `FLAGSMITH_SANDBOX_SEGMENT` (a sandbox segment id or name) enables the segment rollout test.
Both folders are skipped unless `FLAGSMITH_SANDBOX=1`, and they refuse to run when the active project (from
`flagsmith config`) is not `FLAGSMITH_SANDBOX_PROJECT`. They create throwaway features named `fo-test-<hex>` and
archive (never delete) them afterwards. Real output goes to `docs/samples/`; scrub it, then log the run.

## Quality gates

```bash
ruff check .
mypy --strict skill
python package_skill.py
```

## Evidence

Save each run's raw output as `docs/evidence/YYYY-MMDD_<name>.txt` and add one row to `docs/TEST_LOG.md`.

## Evals

See `evals/README.md`. Evals measure agent behaviour and tokens; they are not part of CI.
