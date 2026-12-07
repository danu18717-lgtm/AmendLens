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
$structuredAwareness = '1.0'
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

function Resolve-ArtifactDirectory($Value, $DefaultPath, $Name) {
    $path = if ($Value) { $Value } else { $DefaultPath }
    if (-not [IO.Path]::IsPathRooted($path)) { $path = Join-Path $root $path }
    if (-not (Test-Path -LiteralPath $path -PathType Container)) {
        throw "$Name directory does not exist: $path"
    }
    return (Resolve-Path -LiteralPath $path).ProviderPath
}

function Get-ArtifactHash($Path) {
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try {
        $file = [IO.File]::OpenRead($Path)
        try { return [BitConverter]::ToString($algorithm.ComputeHash($file)).Replace('-', '') }
        finally { $file.Dispose() }
    } finally { $algorithm.Dispose() }
}

function Read-ArtifactManifest($Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Artifact manifest is missing: $Path"
    }
    try {
        $manifest = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($manifest -isnot [PSCustomObject]) { throw 'Expected a JSON object.' }
        return $manifest
    } catch { throw "Malformed artifact manifest at ${Path}: $($_.Exception.Message)" }
}

function Test-ExistingServer($Port, $IdentityUrl, $RequiredContract) {
    $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    if ($Port -notin $listeners.Port) { return $false }
    try { $owner = Get-Json $IdentityUrl } catch { $owner = $null }
    if ($owner.instance -ne $env:AMENDLENS_STARTUP_ID -or
        ($RequiredContract -and $owner.structured_awareness -cne $RequiredContract)) {
        throw "Port $Port is occupied by an unrelated or outdated listener, or an AmendLens instance with different startup settings. Stop it from its original session or choose another port."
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
    if ($model) { $model = (Resolve-Path -LiteralPath $model).ProviderPath }
    $embedding = Resolve-ArtifactDirectory $env:AMENDLENS_EMBEDDING_DIR 'artifacts/models/BAAI-bge-m3-phase6' 'Embedding model'
    $vector = Resolve-ArtifactDirectory $env:AMENDLENS_VECTOR_DIR 'artifacts/retrieval' 'Retrieval index'
    $embeddingManifestPath = Join-Path $embedding 'amendlens-embedding.json'
    $vectorManifestPath = Join-Path $vector 'manifest.json'
    $embeddingManifest = Read-ArtifactManifest $embeddingManifestPath
    $vectorManifest = Read-ArtifactManifest $vectorManifestPath
    $descriptor = $vectorManifest.descriptor
    if ($embeddingManifest.model -cne 'BAAI/bge-m3' -or $embeddingManifest.revision -cnotmatch '^[0-9a-f]{40}$') {
        throw "Incompatible BGE-M3 identity in $embeddingManifestPath."
    }
    if ($descriptor.format -cne 'amendlens-bge-m3-cls-v1' -or $descriptor.dimension -ne 1024 -or
        $descriptor.corpus -cnotmatch '^[0-9a-f]{64}$' -or $vectorManifest.sha256 -cnotmatch '^[0-9a-f]{64}$') {
        throw "Malformed or incompatible retrieval index manifest: $vectorManifestPath"
    }
    $evidenceIds = @($descriptor.ids)
    $inventory = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($id in $evidenceIds) {
        if ($id -isnot [string] -or [string]::IsNullOrWhiteSpace($id) -or -not $inventory.Add($id)) {
            throw "Invalid or duplicate evidence ID in $vectorManifestPath."
        }
    }
    $vectorsFile = Join-Path $vector 'vectors.f32'
    if ($inventory.Count -eq 0 -or -not (Test-Path -LiteralPath $vectorsFile -PathType Leaf) -or
        (Get-Item -LiteralPath $vectorsFile).Length -ne ([long]$inventory.Count * 1024 * 4) -or
        (Get-ArtifactHash $vectorsFile) -ine $vectorManifest.sha256) {
        throw "Missing or corrupt retrieval vectors: $vectorsFile. Use a verified index. Startup does not rebuild it."
    }
    $embeddingVersion = "$($embeddingManifest.model)@$($embeddingManifest.revision)"
    $embeddingHash = (Get-ArtifactHash $embeddingManifestPath)
    $indexHash = (Get-ArtifactHash $vectorManifestPath)

    $env:AMENDLENS_MODEL_DIR = $model
    $env:AMENDLENS_EMBEDDING_DIR = $embedding
    $env:AMENDLENS_VECTOR_DIR = $vector
    $env:HF_HUB_OFFLINE = '1'
    $env:TRANSFORMERS_OFFLINE = '1'
    $env:PYTHONUTF8 = '1'
    $env:AMENDLENS_DEV_PORT = "$FrontendPort"
    $env:AMENDLENS_DEV_API_PORT = "$ApiPort"
    # A worker imports code once. Never reuse it after the local API implementation changes.
    $apiFiles = @(Get-ChildItem -LiteralPath (Join-Path $root 'backend/app') -File |
        Where-Object { $_.Extension -in '.py', '.sql' } | Sort-Object Name |
        ForEach-Object { "$($_.Name):$(Get-ArtifactHash $_.FullName)" })
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $identity = @($root, $ApiPort, $FrontendPort, $python, $model, $embedding, $embeddingHash,
            $vector, $indexHash, $env:AMENDLENS_DB_PATH, $env:AMENDLENS_CORS_ORIGINS, $env:VITE_API_URL,
            $env:AMENDLENS_LLM_PROVIDER, $env:AMENDLENS_LLM_ALLOW_BILLABLE, $env:AMENDLENS_LLM_MODEL,
            $structuredAwareness, $apiFiles, (Get-ArtifactHash $PSCommandPath)) |
            ConvertTo-Json -Compress
        $env:AMENDLENS_STARTUP_ID = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($identity))).Replace('-', '')
    } finally { $sha.Dispose() }

    $existingApi = Test-ExistingServer $ApiPort "$api/api/startup" $structuredAwareness
    $existingWeb = Test-ExistingServer $FrontendPort "$web/__amendlens_dev"
    if ($existingApi) {
        # The running encoder cannot detect a changed file on disk after loading.
        foreach ($entry in $embeddingManifest.sha256.PSObject.Properties) {
            if ([IO.Path]::GetFileName($entry.Name) -cne $entry.Name) {
                throw "Invalid embedding filename in $embeddingManifestPath."
            }
            $filePath = Join-Path $embedding $entry.Name
            if (-not (Test-Path -LiteralPath $filePath -PathType Leaf) -or
                (Get-ArtifactHash $filePath) -ine $entry.Value) {
                throw "Missing or corrupt embedding artifact: $filePath"
            }
        }
    }
    if (-not $existingApi) {
        $checkModules = 'import sys; from importlib.util import find_spec; sys.exit(any(find_spec(m) is None for m in bytes.fromhex(''666173746170692070796d7570646620757669636f726e20746f726368207472616e73666f726d657273207361666574656e736f7273206e756d7079206661697373'').decode().split()))'
        & $python -c $checkModules
        if ($LASTEXITCODE -ne 0) { throw 'Install the backend, ML and FAISS dependencies from backend/requirements.txt, backend/requirements-ml.txt and backend/requirements-retrieval.txt in the project virtual environment.' }
        if ($model) { Write-Host "Loading offline model at $model" } else { Write-Host 'No extracted model found. Starting explorer without inference.' }
        Write-Host "Loading offline embedding model at $embedding with index $vector"
        $apiProcess = Start-Server 'api' $python @('-m','uvicorn','backend.app.main:app','--host','127.0.0.1','--port',"$ApiPort",'--no-access-log')
        $started += $apiProcess
    } else { Write-Host 'Reusing verified AmendLens API.' }

    Write-Host 'Waiting for API and database readiness...'
    Wait-Ready 'AmendLens API' $apiProcess {
        $health = Get-Json "$api/api/health"
        $owner = Get-Json "$api/api/startup"
        $health.status -eq 'ok' -and $health.schema_version -eq 3 -and $owner.instance -eq $env:AMENDLENS_STARTUP_ID -and
            $owner.structured_awareness -ceq $structuredAwareness
    }
    $ml = Get-Json "$api/api/ml/status"
    if ($model) {
        if ($ml.status -ne 'ready' -or $ml.model_version -ne '0.1.0' -or $ml.taxonomy_version -ne '0.2.0' -or
            $ml.device -ne 'cpu' -or $ml.threshold -ne 0.35 -or $ml.model_status -ne 'experimental') {
            throw "Model failed readiness checks: $($ml | ConvertTo-Json -Compress). See API logs. No download was attempted."
        }
        Write-Host 'Experimental model ready (0.1.0, taxonomy 0.2.0, CPU, threshold 0.35).'
    } elseif ($ml.reason -ne 'model_not_configured') { throw 'Unexpected API model configuration.' }

    $retrieval = Get-Json "$api/api/retrieval/status"
    $count = 0L
    if ($retrieval.evidence_counts -is [PSCustomObject]) {
        foreach ($item in $retrieval.evidence_counts.PSObject.Properties) {
            if (($item.Value -isnot [int] -and $item.Value -isnot [long]) -or $item.Value -le 0) {
                throw "Invalid retrieval evidence count for $($item.Name)."
            }
            $count += $item.Value
        }
    }
    if ($retrieval.api_version -ne '1' -or $retrieval.status -ne 'ready' -or $retrieval.bm25 -ne $true -or
        $retrieval.semantic -ne 'ready' -or $retrieval.embedding_model_version -cne $embeddingVersion -or
        $retrieval.corpus_fingerprint -cne $descriptor.corpus -or $count -ne $inventory.Count) {
        throw "Retrieval readiness failed. Expected BM25 and $embeddingVersion, corpus $($descriptor.corpus), and $($inventory.Count) evidence chunks. Backend reported $($retrieval | ConvertTo-Json -Compress). Check API logs and use a verified index matching the database."
    }
    Write-Host "BM25 and semantic retrieval ready ($count evidence chunks, corpus $($retrieval.corpus_fingerprint))."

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
        $proxyRetrieval = Get-Json "$web/api/retrieval/status"
        $client = Invoke-WebRequest -UseBasicParsing "$web/@vite/client" -TimeoutSec 2
        $refresh = Invoke-WebRequest -UseBasicParsing "$web/@react-refresh" -TimeoutSec 2
        $css = Invoke-WebRequest -UseBasicParsing "$web/frontend/style.css?direct" -TimeoutSec 2
        $owner.instance -eq $env:AMENDLENS_STARTUP_ID -and $proxyOwner.instance -eq $owner.instance -and
            $proxyOwner.structured_awareness -ceq $structuredAwareness -and
            $proxyHealth.status -eq 'ok' -and $proxyHealth.schema_version -eq 3 -and
            ($proxyMl | ConvertTo-Json -Compress) -eq ($ml | ConvertTo-Json -Compress) -and
            ($proxyRetrieval | ConvertTo-Json -Depth 6 -Compress) -ceq ($retrieval | ConvertTo-Json -Depth 6 -Compress) -and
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
