$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding -ArgumentList $false
$OutputEncoding = $utf8NoBom
try { [Console]::OutputEncoding = $utf8NoBom } catch { }
try { $null = & chcp.com 65001 } catch { }

if ($env:FLAGSMITH_SANDBOX -ne '1' -or $env:FLAGSMITH_SANDBOX_PROJECT -ne 'operator-sandbox') {
    throw 'Refusing to run: this terminal must have FLAGSMITH_SANDBOX=1 and FLAGSMITH_SANDBOX_PROJECT=operator-sandbox.'
}
if (-not (Test-Path -LiteralPath 'docs/samples/segment-rollout-rules.json')) {
    throw 'Run this script from the flagsmith-operator repository root.'
}

$evidencePath = 'docs/evidence/2026-11-29_T4-remaining-writes.txt'
$progressPath = 'docs/evidence/.t4_remaining_writes.progress'
if (-not (Test-Path -LiteralPath $evidencePath)) {
    Set-Content -LiteralPath $evidencePath -Encoding UTF8 -Value 'T4 remaining write checks; authenticated human PowerShell terminal.'
}
$completedStep = 0
if (Test-Path -LiteralPath $progressPath) {
    $progressText = (Get-Content -LiteralPath $progressPath -Raw).Trim()
    if ($progressText -notmatch '^\d+$') { throw 'Progress marker is invalid; no writes were run.' }
    $completedStep = [int]$progressText
}

function Invoke-FlagsmithRecorded {
    param([string]$Label, [string[]]$CliArgs)

    Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value "`n--- $Label ---`nflagsmith $($CliArgs -join ' ')"
    $savedPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $rawOutput = @(& flagsmith @CliArgs 2>&1)
        $nativeExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $savedPreference
    }

    $safeLines = @()
    foreach ($item in $rawOutput) {
        $safeLine = [string]$item
        # CLI confirmations include the environment key in parentheses. Redact before writing or displaying.
        $safeLine = $safeLine -replace '\(([A-Za-z0-9._~-]{16,})\)', '([redacted])'
        $safeLine = $safeLine -replace '(?i)((?:environment\s+)?(?:api\s*)?key\s*[:=]\s*)[^\s,;]+', '$1[redacted]'
        $safeLine = $safeLine -replace '(?i)((?:access\s*)?token\s*[:=]\s*)[^\s,;]+', '$1[redacted]'
        $safeLine = $safeLine -replace 'âœ“|Γ£ô', '✓'
        $safeLines += $safeLine
        Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value $safeLine
        Write-Host $safeLine
    }
    if ($nativeExitCode -ne 0) {
        Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value "Native exit code: $nativeExitCode"
        throw "Stopped after '$Label' returned exit code $nativeExitCode. Review the sanitized evidence file."
    }
    return $safeLines
}

function Save-Progress {
    param([int]$Step)
    Set-Content -LiteralPath $progressPath -Encoding ASCII -Value ([string]$Step)
    $script:completedStep = $Step
}

function Get-ProbeFlag {
    $lines = Invoke-FlagsmithRecorded 'Read temporary flag state' @('flag','get','t4_cli_probe','--json')
    $jsonText = $lines -join "`n"
    if (-not $jsonText) { throw 'Could not parse flag get JSON; stopping before another write.' }
    try { return ($jsonText | ConvertFrom-Json) }
    catch { throw 'Could not parse flag get JSON; stopping before another write.' }
}

# Config is filtered to project/environment names only; no keys or tokens are requested.
$contextLines = Invoke-FlagsmithRecorded 'Verify sandbox project and environment' @('config','--jq','{project_name: .project.name, environment_name: .environment.name}')
$contextText = ($contextLines -join "`n")
try { $context = $contextText | ConvertFrom-Json }
catch { throw 'Could not verify CLI context; no writes were run.' }
if ($context.project_name -ne 'operator-sandbox' -or $context.environment_name -ne 'Development') {
    throw 'Refusing to run: CLI context is not operator-sandbox / Development.'
}
if ($completedStep -eq 0 -and (Get-Content -LiteralPath $evidencePath -Raw).Contains('All remaining T4 checks completed.')) {
    Write-Host 'T4 write batch is already complete; no writes were run.'
    exit 0
}

# The one requested weight scope check was already captured: environment-level `flag get` showed 30/70;
# feature-level `feature variant list` showed base weights 50/50. Do not modify weights here.

if ($completedStep -lt 1) {
    $state = Get-ProbeFlag
    if ($state.enabled -eq $true) {
        Write-Host 'M09 enable: skipped; t4_cli_probe is already enabled.'
        Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value 'M09 enable skipped: t4_cli_probe was already enabled.'
    }
    else {
        $null = Invoke-FlagsmithRecorded 'M09 enable temporary feature' @('flag','enable','t4_cli_probe','--yes')
    }
    Save-Progress 1
}

if ($completedStep -lt 2) {
    $null = Invoke-FlagsmithRecorded 'M10 disable temporary feature' @('flag','disable','t4_cli_probe','--yes')
    $null = Get-ProbeFlag
    Save-Progress 2
}
if ($completedStep -lt 3) {
    $null = Invoke-FlagsmithRecorded 'M11 set temporary string value' @('flag','update','t4_cli_probe','--value','t4-value-check','--type','string','--yes')
    $null = Get-ProbeFlag
    Save-Progress 3
}
if ($completedStep -lt 4) {
    $segmentLines = Invoke-FlagsmithRecorded 'Check for existing temporary segment' @('segment','list','--json')
    $segmentJson = ($segmentLines -join "`n")
    try { $segments = @($segmentJson | ConvertFrom-Json) }
    catch { throw 'Could not parse segment list JSON; stopping before segment creation.' }
    if ($segments.name -contains 't4-rollout-copy') {
        Write-Host 'M14 segment create: skipped; t4-rollout-copy already exists.'
        Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value 'M14 segment create skipped: t4-rollout-copy already exists.'
    }
    else {
        $null = Invoke-FlagsmithRecorded 'M14 create temporary segment from captured percentage rule' @('segment','create','t4-rollout-copy','--rules','@docs/samples/segment-rollout-rules.json','--description','Temporary T4 segment write check')
    }
    $null = Invoke-FlagsmithRecorded 'Read temporary segment rule' @('segment','get','t4-rollout-copy','--json')
    Save-Progress 4
}
if ($completedStep -lt 5) {
    $null = Invoke-FlagsmithRecorded 'M12 create temporary segment override' @('flag','update','t4_cli_probe','--enable','--segment','t4-rollout-copy','--yes')
    $null = Invoke-FlagsmithRecorded 'Read temporary segment override' @('flag','get','t4_cli_probe','--segment','t4-rollout-copy','--json')
    Save-Progress 5
}
if ($completedStep -lt 6) {
    $null = Invoke-FlagsmithRecorded 'M19 delete temporary segment override' @('flag','delete','t4_cli_probe','--segment','t4-rollout-copy','--yes')
    $null = Invoke-FlagsmithRecorded 'Read flag after override deletion' @('flag','get','t4_cli_probe','--json')
    Save-Progress 6
}
if ($completedStep -lt 7) {
    $null = Invoke-FlagsmithRecorded 'M16 archive temporary feature' @('feature','update','t4_cli_probe','--archive','--yes')
    $null = Invoke-FlagsmithRecorded 'Read archived feature list' @('feature','list','--include-archived','--json')
    Save-Progress 7
}
if ($completedStep -lt 8) {
    $null = Invoke-FlagsmithRecorded 'M17 unarchive temporary feature' @('feature','update','t4_cli_probe','--unarchive','--yes')
    $null = Invoke-FlagsmithRecorded 'Read unarchived feature' @('feature','get','t4_cli_probe','--json')
    Save-Progress 8
}
if ($completedStep -lt 9) {
    $segmentLines = Invoke-FlagsmithRecorded 'Check for temporary segment cleanup' @('segment','list','--json')
    try { $segments = @(($segmentLines -join "`n") | ConvertFrom-Json) }
    catch { throw 'Could not parse segment list JSON; stopping before cleanup.' }
    if ($segments.name -contains 't4-rollout-copy') {
        $null = Invoke-FlagsmithRecorded 'Remove temporary segment created for M14' @('segment','delete','t4-rollout-copy','--yes')
    }
    $featureLines = Invoke-FlagsmithRecorded 'Check for temporary feature cleanup' @('feature','list','--include-archived','--json')
    try { $features = @(($featureLines -join "`n") | ConvertFrom-Json) }
    catch { throw 'Could not parse feature list JSON; stopping before probe deletion.' }
    if ($features.name -contains 't4_cli_probe') {
        $null = Invoke-FlagsmithRecorded 'M18 delete temporary feature probe' @('feature','delete','t4_cli_probe','--yes')
    }
    else {
        Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value 'M18 delete skipped: t4_cli_probe was already absent.'
        Write-Host 'M18 delete: skipped; t4_cli_probe was already absent.'
    }
    Save-Progress 9
}

Remove-Item -LiteralPath $progressPath -ErrorAction SilentlyContinue
Add-Content -LiteralPath $evidencePath -Encoding UTF8 -Value 'All remaining T4 checks completed.'
Write-Host "All remaining T4 checks completed. Sanitized evidence: $evidencePath"
