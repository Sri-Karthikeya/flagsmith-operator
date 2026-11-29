param([switch]$FailedOnly)
$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'live_runner_common.ps1') -Capability 'B1.1' -TestSelectors @(
    'tests/cli/test_cli_commands.py::LiveCliTests::test_flag_get_matches_adapter',
    'tests/cli/test_cli_commands.py::LiveCliTests::test_flag_list_and_feature_list_shapes',
    'tests/cli/test_cli_commands.py::LiveCliTests::test_enable_disable_and_value_roundtrip',
    'tests/cli/test_cli_commands.py::LiveCliTests::test_enable_equals_update_enable',
    'tests/cli/test_cli_commands.py::LiveCliTests::test_unknown_feature_fails_cleanly',
    'tests/e2e/test_workflows.py::WorkflowTests::test_b11_change_with_snapshot_and_verify'
) -FailedOnly:$FailedOnly
