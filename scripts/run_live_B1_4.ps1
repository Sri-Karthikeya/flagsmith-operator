$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'live_runner_common.ps1') -Capability 'B1.4' -TestSelectors @(
    'tests/cli/test_cli_commands.py::LiveCliTests::test_evaluate_with_traits_does_not_persist',
    'tests/e2e/test_workflows.py::WorkflowTests::test_b14_evaluate_matches_environment_default_without_overrides'
)
