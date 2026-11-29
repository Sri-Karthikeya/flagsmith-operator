$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'live_runner_common.ps1') -Capability 'B1.5' -TestSelectors @(
    'tests/cli/test_cli_commands.py::LiveCliTests::test_archive_unarchive_and_include_archived',
    'tests/e2e/test_workflows.py::WorkflowTests::test_b15_archive_after_verification'
)
