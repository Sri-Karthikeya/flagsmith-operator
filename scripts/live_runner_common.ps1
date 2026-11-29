param(
    [Parameter(Mandatory = $true)][string]$Capability,
    [Parameter(Mandatory = $true)][string[]]$TestSelectors,
    [switch]$FailedOnly
)

$ErrorActionPreference = 'Stop'
$utf8NoBom = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = $utf8NoBom
[Console]::OutputEncoding = $utf8NoBom

function Protect-Output([string]$Text) {
    $safe = $Text
    $safe = $safe -replace '(?i)((?:access\s*)?token|(?:environment\s*)?(?:client\s*)?(?:sdk\s*)?(?:api\s*)?key)\s*([:=])\s*[^\s,;]+', '$1$2[REDACTED]'
    $safe = $safe -replace '\(([A-Za-z0-9._~+\-/=]{16,})\)', '([REDACTED])'
    $safe = $safe -replace '(?i)\bBearer\s+[A-Za-z0-9._~+\-/=]{12,}', 'Bearer [REDACTED]'
    $safe = $safe -replace '\b[A-Za-z0-9_-]{40,}\b', '[REDACTED]'
    return $safe
}

function Invoke-Captured([string]$Label, [string[]]$Arguments) {
    $savedPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $executable = $Arguments[0]
        $argv = @($Arguments | Select-Object -Skip 1)
        $raw = @(& $executable @argv 2>&1)
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $savedPreference
    }
    $text = Protect-Output (($raw | ForEach-Object { [string]$_ }) -join "`n")
    if ($script:EvidencePath) {
        Add-Content -LiteralPath $script:EvidencePath -Encoding UTF8 -Value "`n--- $Label (exit $exitCode) ---`n$text"
    }
    if ($text) { Write-Host $text }
    return @{ ExitCode = $exitCode; Text = $text }
}

function Save-Failure([string]$Key, [string]$Text, [hashtable]$State) {
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($Text)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $fingerprint = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '') }
    finally { $sha.Dispose() }
    $sameReasonKey = "reason_$Key"
    $countKey = "failures_$Key"
    if ($State.ContainsKey($sameReasonKey) -and $State[$sameReasonKey] -eq $fingerprint) {
        $State[$countKey] = [int]$State[$countKey] + 1
    }
    else {
        $State[$sameReasonKey] = $fingerprint
        $State[$countKey] = 1
    }
    $State | ConvertTo-Json | Set-Content -LiteralPath $script:ProgressPath -Encoding UTF8
    return [int]$State[$countKey]
}

function ConvertTo-Hashtable($Value) {
    if ($null -eq $Value) { return $null }
    if ($Value -is [System.Array]) {
        return ,@($Value | ForEach-Object { ConvertTo-Hashtable $_ })
    }
    if ($Value -is [System.Management.Automation.PSCustomObject]) {
        $table = @{}
        foreach ($property in $Value.PSObject.Properties) {
            $table[$property.Name] = ConvertTo-Hashtable $property.Value
        }
        return $table
    }
    return $Value
}

if ((Get-Location).Path -ne (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path) {
    throw 'Run this script from the flagsmith-operator repository root.'
}
if ($env:FLAGSMITH_SANDBOX -ne '1' -or $env:FLAGSMITH_SANDBOX_PROJECT -ne 'operator-sandbox') {
    throw 'Refusing to run: set FLAGSMITH_SANDBOX=1 and FLAGSMITH_SANDBOX_PROJECT=operator-sandbox.'
}

$python = Join-Path (Get-Location).Path '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Expected .venv\Scripts\python.exe; activate or create the repository venv first.' }
$script:EvidencePath = Join-Path (Get-Location).Path ("docs\evidence\{0}_{1}-live.txt" -f (Get-Date -Format 'yyyy-MM-dd'), $Capability)
$progressDir = Join-Path (Get-Location).Path '.flagsmith-operator\live-runs'
$script:ProgressPath = Join-Path $progressDir "$Capability.json"
New-Item -ItemType Directory -Force -Path $progressDir | Out-Null
if (-not (Test-Path -LiteralPath $script:EvidencePath)) {
    Set-Content -LiteralPath $script:EvidencePath -Encoding UTF8 -Value "$Capability live runner; sanitized terminal output only."
}

# Only request the two names needed for the guard. Never capture config --json.
$context = Invoke-Captured 'sandbox context whitelist' @('flagsmith', 'config', '--jq', '{project_name: .project.name, environment_name: .environment.name}')
if ($context.ExitCode -ne 0) { throw 'Could not verify CLI context; no tests were run.' }
try { $resolvedContext = $context.Text | ConvertFrom-Json }
catch { throw 'Could not parse the safe project/environment projection; no tests were run.' }
if ($resolvedContext.project_name -ne 'operator-sandbox' -or $resolvedContext.environment_name -ne 'Development') {
    throw 'Refusing to run: CLI context must be operator-sandbox / Development.'
}

if ($Capability -eq 'B1.2') {
    $segment = Invoke-Captured 'verify captured 10 percent segment' @('flagsmith', 'segment', 'get', 'rollout-10-percent', '--jq', '{name, rules}')
    if ($segment.ExitCode -ne 0) { throw 'Could not read rollout-10-percent; no B1.2 tests were run.' }
    try { $segmentData = $segment.Text | ConvertFrom-Json }
    catch { throw 'Could not parse rollout-10-percent JSON; no B1.2 tests were run.' }
    $condition = $segmentData.rules.rules[0].conditions[0]
    if ($segmentData.name -ne 'rollout-10-percent' -or $condition.property -ne '$.identity.identifier' -or $condition.operator -ne 'PERCENTAGE_SPLIT' -or [string]$condition.value -ne '10') {
        throw 'Refusing B1.2: the live segment does not match the captured 10 percent identity rule.'
    }
    $env:FLAGSMITH_SANDBOX_SEGMENT = 'rollout-10-percent'
}

$completed = @{}
if (Test-Path -LiteralPath $script:ProgressPath) {
    try { $completed = ConvertTo-Hashtable (Get-Content -LiteralPath $script:ProgressPath -Raw | ConvertFrom-Json) }
    catch { throw "Invalid progress file at $script:ProgressPath; no tests were run." }
}
if ($FailedOnly) {
    $TestSelectors = @($TestSelectors | Where-Object { $completed.ContainsKey("reason_$_") })
    if ($TestSelectors.Count -eq 0) { throw 'No previously failed test selector is recorded for this capability.' }
    Add-Content -LiteralPath $script:EvidencePath -Encoding UTF8 -Value 'Failed-only retry requested; previously passed and not-yet-run selectors are skipped.'
}
Add-Content -LiteralPath $script:EvidencePath -Encoding UTF8 -Value "`nRunner context verified: operator-sandbox / Development."

foreach ($selector in $TestSelectors) {
    if ($completed.ContainsKey($selector) -and $completed[$selector] -eq $true) {
        Write-Host "SKIP completed: $selector"
        Add-Content -LiteralPath $script:EvidencePath -Encoding UTF8 -Value "SKIP completed: $selector"
        continue
    }
    Write-Host "RUN: $selector"
    $result = Invoke-Captured "pytest $selector" @($python, '-m', 'pytest', '-q', '--tb=short', $selector)
    if ($result.ExitCode -ne 0) {
        $failures = Save-Failure $selector $result.Text $completed
        if ($failures -ge 2) { throw "Stopped: $selector failed twice for the same sanitized output. Review evidence." }
        throw "Stopped on first failure in $selector (exit $($result.ExitCode)). You may fix the cause and rerun; successful steps will be skipped."
    }
    $completed[$selector] = $true
    $completed.Remove("reason_$selector")
    $completed.Remove("failures_$selector")
    $completed | ConvertTo-Json | Set-Content -LiteralPath $progressPath -Encoding UTF8
}

$failureSelector = 'tests/failure'
if (-not $FailedOnly -and -not ($completed.ContainsKey($failureSelector) -and $completed[$failureSelector] -eq $true)) {
    $result = Invoke-Captured 'pytest tests/failure' @($python, '-m', 'pytest', '-q', '--tb=short', 'tests/failure')
    if ($result.ExitCode -ne 0) {
        $failures = Save-Failure 'tests/failure' $result.Text $completed
        if ($failures -ge 2) { throw 'Stopped: tests/failure failed twice for the same sanitized output.' }
        throw "Stopped: tests/failure failed (exit $($result.ExitCode)); successful capability tests are saved for resume."
    }
    $completed[$failureSelector] = $true
    $completed | ConvertTo-Json | Set-Content -LiteralPath $progressPath -Encoding UTF8
}

Write-Host "Capability $Capability runner completed. Sanitized evidence: $script:EvidencePath"
