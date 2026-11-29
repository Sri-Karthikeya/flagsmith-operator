$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'live_runner_common.ps1') -Capability 'B1.2' -TestSelectors @(
    'tests/cli/test_cli_commands.py::LiveCliTests::test_flag_get_matches_adapter',
    'tests/e2e/test_workflows.py::WorkflowTests::test_b12_segment_rollout_step',
    'tests/e2e/test_workflows.py::WorkflowTests::test_undo_roundtrip_only_for_operations_proven_restorable',
    'tests/e2e/test_workflows.py::WorkflowTests::test_undo_restore_disable_returns_enabled_flag',
    'tests/e2e/test_workflows.py::WorkflowTests::test_undo_restore_value_returns_original_value'
)
