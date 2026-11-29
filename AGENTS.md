# AGENTS.md

Flagsmith Operator is one Agent Skill (`skill/flagsmith-operator/`) that runs whole Flagsmith jobs with the
official Flagsmith CLI v2. Only that folder ships.

First read `docs/STATUS.md`, `docs/CLI_COMMAND_MATRIX.md`, and `docs/TEST_LOG.md` for the current project state and evidence. Detailed task instructions are maintained outside this repository.

Rules:
- Never use production. Live tests run only on the sandbox project: set `FLAGSMITH_SANDBOX=1` and
  `FLAGSMITH_SANDBOX_PROJECT=<sandbox project name>`; the live tests refuse to run on any other project.
- Never handle credentials: do not ask for, echo, log, commit or bundle tokens. Use the CLI's own login.
- The command matrix is `docs/CLI_COMMAND_MATRIX.md`. Statuses: `Unverified`, `Checked`, `Tested live`. Only the
  live test run may set `Tested live` (and `Undo tested = yes`).
- All CLI JSON parsing lives in `skill/flagsmith-operator/scripts/lib/adapter.py`; its `ASSUMPTIONS` list is what to
  verify against real output. Add an operation to `RESTORABLE_OPERATIONS` only after its undo test passes.
- Standard library only under `skill/`. Keep `SKILL.md` under 150 lines and references under 200.
- Before finishing: `python -m unittest discover -s tests/unit -t .`, same for `tests/failure`, `ruff check .`,
  `mypy --strict skill`, `python package_skill.py`. Log every run in `docs/TEST_LOG.md` with evidence.
