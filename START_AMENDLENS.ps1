param(
    [ValidateRange(1024,65535)][int]$ApiPort = 8000,
    [ValidateRange(1024,65535)][int]$FrontendPort = 5173,
    [ValidateRange(5,1800)][int]$TimeoutSeconds = 300,
    [string]$PythonExe,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = $PSScriptRoot
$api = "http://127.0.0.1:$ApiPort"
$web = "http://127.0.0.1:$FrontendPort"
$logs = Join-Path $root 'artifacts/logs'
$run = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff') + "-$PID"
$started = @()
$locked = $false
$failed = $false

function Get-Json($Url) {
    Invoke-RestMethod -Uri $Url -TimeoutSec 2
}

function Wait-Ready($Name, $Process, $Check) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    do {
        if ($Process -and $Process.HasExited) { throw "$Name exited with code $($Process.ExitCode)." }
        try { if (& $Check) { return } } catch { $lastError = $_.Exception.Message }
        Start-Sleep -Milliseconds 500
    } while ($timer.Elapsed.TotalSeconds -lt $TimeoutSeconds)
    throw "$Name was not ready after $TimeoutSeconds seconds. $lastError"
}

function Start-Server($Name, $Executable, $Arguments) {
    $options = @{
        WorkingDirectory = $root
        WindowStyle = 'Hidden'
        PassThru = $true
        RedirectStandardOutput = (Join-Path $logs "$run-$Name.out.log")
        RedirectStandardError = (Join-Path $logs "$run-$Name.err.log")
    }
    $process = Start-Process -FilePath $Executable -ArgumentList $Arguments @options
    Write-Host "Started $Name (PID $($process.Id))."
    return $process
}

function Test-ExistingServer($Port, $IdentityUrl) {
    $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    if ($Port -notin $listeners.Port) { return $false }
    try { $owner = (Get-Json $IdentityUrl).instance } catch { $owner = $null }
    if ($owner -ne $env:AMENDLENS_STARTUP_ID) {
        throw "Port $Port is occupied by an unrecognized listener. Stop it yourself or choose another port."
    }
    return $true
}

try {
    if ($ApiPort -eq $FrontendPort) { throw 'Frontend and API ports must be different.' }
    $mutex = New-Object Threading.Mutex($false, 'Local\AmendLensLauncher')
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (-not $locked) { throw 'Another AmendLens launch is in progress.' }

    $null = New-Item -ItemType Directory -Path $logs -Force
    Write-Host "Startup logs: $logs ($run)"
    $python = if ($PythonExe) { (Resolve-Path -LiteralPath $PythonExe).Path } else { Join-Path $root '.venv/Scripts/python.exe' }
    $node = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
    $vite = 'node_modules/vite/bin/vite.js'
    if (-not $node -or -not (Test-Path -LiteralPath (Join-Path $root $vite)) -or
        -not (Test-Path -LiteralPath $python)) { throw 'Install Node dependencies and create .venv first. See README.md.' }

    $model = $env:AMENDLENS_MODEL_DIR
    if ($model -and -not [IO.Path]::IsPathRooted($model)) { $model = Join-Path $root $model }
    if (-not $model) {
        $defaultLocation = Join-Path $root 'artifacts/models/AmendLens_XLMR_v0.1.0'
        if (Test-Path -LiteralPath $defaultLocation) { $model = $defaultLocation }
    }
    if ($model -and -not (Test-Path -LiteralPath $model -PathType Container)) {
        throw "Model directory does not exist: $model"
    }
    $env:AMENDLENS_MODEL_DIR = $model
    $env:HF_HUB_OFFLINE = '1'
    $env:TRANSFORMERS_OFFLINE = '1'
    $env:PYTHONUTF8 = '1'
    $env:AMENDLENS_DEV_PORT = "$FrontendPort"
    $env:AMENDLENS_DEV_API_PORT = "$ApiPort"
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $identity = "$($root.ToUpperInvariant())|$ApiPort|$FrontendPort|$model|phase5.8"
        $env:AMENDLENS_STARTUP_ID = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($identity))).Replace('-', '')
    } finally { $sha.Dispose() }

    $existingApi = Test-ExistingServer $ApiPort "$api/api/startup"
    $existingWeb = Test-ExistingServer $FrontendPort "$web/__amendlens_dev"
    if (-not $existingApi) {
        $imports = 'import fastapi, pymupdf, uvicorn'
        if ($model) { $imports += '; import torch, transformers, safetensors' }
        & $python -c $imports
        if ($LASTEXITCODE -ne 0) { throw 'Install the required Python dependencies. See README.md.' }
        if ($model) { Write-Host "Loading offline model at $model" } else { Write-Host 'No extracted model found. Starting explorer without inference.' }
        $apiProcess = Start-Server 'api' $python @('-m','uvicorn','backend.app.main:app','--host','127.0.0.1','--port',"$ApiPort")
        $started += $apiProcess
    } else { Write-Host 'Reusing verified AmendLens API.' }

    Write-Host 'Waiting for API and database readiness...'
    Wait-Ready 'AmendLens API' $apiProcess {
        $health = Get-Json "$api/api/health"
        $owner = Get-Json "$api/api/startup"
        $health.status -eq 'ok' -and $health.schema_version -eq 3 -and $owner.instance -eq $env:AMENDLENS_STARTUP_ID
    }
    $ml = Get-Json "$api/api/ml/status"
    if ($model) {
        if ($ml.status -ne 'ready' -or $ml.model_version -ne '0.1.0' -or $ml.taxonomy_version -ne '0.2.0' -or
            $ml.device -ne 'cpu' -or $ml.threshold -ne 0.35 -or $ml.model_status -ne 'experimental') {
            throw "Model failed readiness checks: $($ml | ConvertTo-Json -Compress). See API logs. No download was attempted."
        }
        Write-Host 'Experimental model ready (0.1.0, taxonomy 0.2.0, CPU, threshold 0.35).'
    } elseif ($ml.reason -ne 'model_not_configured') { throw 'Unexpected API model configuration.' }

    if (-not $existingWeb) {
        $webProcess = Start-Server 'frontend' $node @($vite)
        $started += $webProcess
    } else { Write-Host 'Reusing verified AmendLens frontend.' }
    Write-Host 'Waiting for frontend assets and API proxy...'
    Wait-Ready 'AmendLens frontend' $webProcess {
        $owner = Get-Json "$web/__amendlens_dev"
        $proxyOwner = Get-Json "$web/api/startup"
        $proxyHealth = Get-Json "$web/api/health"
        $proxyMl = Get-Json "$web/api/ml/status"
        $client = Invoke-WebRequest -UseBasicParsing "$web/@vite/client" -TimeoutSec 2
        $refresh = Invoke-WebRequest -UseBasicParsing "$web/@react-refresh" -TimeoutSec 2
        $css = Invoke-WebRequest -UseBasicParsing "$web/frontend/style.css?direct" -TimeoutSec 2
        $owner.instance -eq $env:AMENDLENS_STARTUP_ID -and $proxyOwner.instance -eq $owner.instance -and
            $proxyHealth.status -eq 'ok' -and $proxyHealth.schema_version -eq 3 -and
            ($proxyMl | ConvertTo-Json -Compress) -eq ($ml | ConvertTo-Json -Compress) -and
            $client.Content -match 'createHotContext' -and $refresh.Content -match 'export (const|function|\{)[^\r\n]*\bregister\b' -and
            $css.Content -match '\.bottom-nav'
    }
    $browserUrl = "http://localhost:$FrontendPort/"
    Write-Host "AmendLens is ready at $browserUrl"
    if (-not $NoBrowser -and $env:AMENDLENS_NO_BROWSER -ne '1') { Start-Process $browserUrl }
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    foreach ($process in $started) {
        if (-not $process.HasExited) { & taskkill.exe /PID $process.Id /T /F 2>$null | Out-Null }
    }
    $failed = $true
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    if ($mutex) { $mutex.Dispose() }
}
if ($failed) { exit 1 }
