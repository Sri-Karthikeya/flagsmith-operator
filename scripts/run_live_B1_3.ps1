$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'live_runner_common.ps1') -Capability 'B1.3' -TestSelectors @(
    'tests/cli/test_cli_commands.py::LiveCliTests::test_unknown_feature_fails_cleanly',
    'tests/e2e/test_workflows.py::WorkflowTests::test_b13_incident_flow'
)
