#requires -Version 5.1
# Full overnight rerun orchestrator (ASCII-only on purpose to avoid PS 5.1 encoding issues).
# 1) clean benchmark repos  2) restart backend  3) run suite  4) generate reports
$ErrorActionPreference = 'Continue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$root = 'D:\workspace\AuroBench'
$gen = Join-Path $root '_gencoderepo'
$backendDir = Join-Path $root 'console\backend'
$venvPy = Join-Path $backendDir '.venv\Scripts\python.exe'
$evDir = Join-Path $backendDir 'evidence'
New-Item -ItemType Directory -Force -Path $evDir | Out-Null

$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$log = Join-Path $evDir "rerun_$stamp.log"
$bout = Join-Path $evDir "backend_$stamp.out.log"
$berr = Join-Path $evDir "backend_$stamp.err.log"
$done = Join-Path $evDir 'RERUN_DONE.txt'
$statusJson = Join-Path $evDir 'run_all_3models_auto_status.json'
$summaryJson = Join-Path $evDir 'run_all_3models_auto_summary.json'

function Log([string]$m) {
    $line = "[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $m
    Write-Host $line
    try { Add-Content -Path $log -Value $line -Encoding UTF8 } catch {}
}

Log "================ RERUN START ================"
Log "root=$root"

# ---------- 1. clean benchmark working trees ----------
Log "cleaning benchmark repos (code/harness/tool)..."
try {
    & git -C $gen checkout -- code harness tool 2>&1 | Add-Content -Path $log -Encoding UTF8
} catch { Log "WARN git checkout: $($_.Exception.Message)" }
try {
    & git -C $gen clean -fdx code harness tool 2>&1 | Add-Content -Path $log -Encoding UTF8
} catch { Log "WARN git clean: $($_.Exception.Message)" }
Remove-Item (Join-Path $gen '.omo') -Recurse -Force -ErrorAction SilentlyContinue
Log "clean done"

# ---------- 2. restart backend ----------
Log "stopping old backend..."
try {
    $targets = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'uvicorn\s+app\.main:app' }
    foreach ($t in $targets) {
        Log "  kill tree pid=$($t.ProcessId)"
        try { & taskkill /PID $t.ProcessId /T /F 2>$null | Out-Null } catch { Log "  kill failed: $($_.Exception.Message)" }
    }
} catch { Log "WARN enumerate backend procs: $($_.Exception.Message)" }

for ($i = 0; $i -lt 30; $i++) {
    if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
}

Log "starting new backend from venv..."
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:GENCODE_REPO = $gen
$env:DSH_PATCH = Join-Path $root 'scripts\gateway\dsh_litellm_patch.yml'
$bargs = @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000')
try {
    $bp = Start-Process -FilePath $venvPy -ArgumentList $bargs -WorkingDirectory $backendDir `
        -RedirectStandardOutput $bout -RedirectStandardError $berr -WindowStyle Hidden -PassThru -ErrorAction Stop
    Log "backend launcher pid=$($bp.Id)"
} catch {
    Log "FATAL start backend: $($_.Exception.Message)"
    "failed=start_backend`nfinished=$(Get-Date -Format o)" | Out-File -FilePath $done -Encoding UTF8
    exit 1
}

$healthy = $false
for ($i = 0; $i -lt 90; $i++) {
    try {
        $r = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/docs' -UseBasicParsing -TimeoutSec 3
        if ($r.StatusCode -eq 200) { $healthy = $true; break }
    } catch {}
    Start-Sleep -Seconds 2
}
if (-not $healthy) {
    Log "FATAL backend health check failed"
    if (Test-Path $berr) { Get-Content $berr -Tail 40 | ForEach-Object { Log "  backend: $_" } }
    "failed=backend_health`nfinished=$(Get-Date -Format o)" | Out-File -FilePath $done -Encoding UTF8
    exit 1
}
Log "backend healthy"

# ---------- 3. run full suite ----------
Log "running full suite (7 axes x 3 models)..."
$runExit = -1
try {
    & $venvPy (Join-Path $root 'scripts\_run_all_3models_v3.py') 2>&1 | Tee-Object -FilePath $log -Append
    $runExit = $LASTEXITCODE
} catch {
    Log "FATAL suite exception: $($_.Exception.Message)"
}
Log "suite exit=$runExit"

# ---------- 4. generate reports ----------
if (Test-Path $summaryJson) {
    $env:REPORT_SUMMARY_JSON = $summaryJson
    Log "generating xlsx report..."
    try {
        & $venvPy (Join-Path $root 'scripts\gen_report_3models_detailed.py') 2>&1 | Tee-Object -FilePath $log -Append
        Log "xlsx exit=$LASTEXITCODE"
    } catch { Log "WARN xlsx: $($_.Exception.Message)" }
    Log "generating markdown report..."
    try {
        & $venvPy (Join-Path $root 'scripts\gen_report_md_3models.py') 2>&1 | Tee-Object -FilePath $log -Append
        Log "md exit=$LASTEXITCODE"
    } catch { Log "WARN md: $($_.Exception.Message)" }
} else {
    Log "WARN summary json not found, skip reports"
}

Log "================ RERUN DONE (exit=$runExit) ================"
"finished=$(Get-Date -Format o)`nrunner_exit=$runExit`nlog=$log`nsummary=$summaryJson" | Out-File -FilePath $done -Encoding UTF8
