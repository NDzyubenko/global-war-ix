# Rebuild IX-Ray Release, refresh "Global War IX", run an autotest and print the tail of the log.
# Usage: build_and_test.ps1 [-NoBuild] [-Cmd "<console commands>"] [-Timeout 180]
param(
    [switch]$NoBuild,
    [string]$Cmd = "flush",
    [int]$Timeout = 150,
    [int]$Tail = 60,
    [string]$Config = "RelWithDebInfo"
)
$ErrorActionPreference = "Continue"
$env:Path = "C:\Program Files\CMake\bin;C:\Program Files\Git\cmd;" + $env:Path
$Ix = "D:\Games\ixray-1.6-stcop"
$Out = "D:\Games\Global War IX"
$BuildLog = Join-Path $env:TEMP "gw_ixray_build.log"

if (-not $NoBuild) {
    Push-Location $Ix
    cmake --build --preset Engine-x64-Windows-$Config --parallel -- /m /v:m /clp:ErrorsOnly *> $BuildLog
    $rc = $LASTEXITCODE
    Pop-Location
    if ($rc -ne 0) {
        Write-Host "BUILD FAILED"
        Select-String -Path $BuildLog -Pattern 'error' | Select-Object -First 30 | ForEach-Object { $_.Line.Trim() }
        exit 1
    }
    Write-Host "build ok"
}

& powershell -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "assemble.ps1") -IxBin "$Ix\build\x64\Engine-Windows\bin\$Config" | Select-Object -Last 1

$logs = Join-Path $Out "appdata_ix\logs"
$before = Get-Date
$p = Start-Process -FilePath "$Out\bin\xrEngine.exe" -ArgumentList "-r4 -autotest -autotest_timeout $Timeout -autotest_frames 30 -autotest_cmd $Cmd" -WorkingDirectory $Out -PassThru
if (-not $p.WaitForExit(($Timeout + 60) * 1000)) { $p.Kill(); Write-Host "KILLED (hang)" } else { Write-Host "exit code $($p.ExitCode)" }

$log = Get-ChildItem $logs -Filter *.log | Where-Object { $_.LastWriteTime -ge $before } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($log) {
    Write-Host "log: $($log.FullName)"
    $lines = Get-Content $log.FullName
    Write-Host "--- errors (first 25)"
    $lines | Select-String -Pattern '\[error\]\s*(Arguments|Description)|^! .*(error|cannot|can''t|not found)|SCRIPT ERROR|LUA error' | Select-Object -First 25 | ForEach-Object { $_.Line }
    $crash = ($lines | Select-String -Pattern 'Crashing Thread' | Select-Object -Last 1)
    if ($crash) {
        Write-Host "--- crash"
        $i = $crash.LineNumber
        $lines[[Math]::Max(0, $i - 20)..([Math]::Min($lines.Count - 1, $i + 22))]
    } else {
        Write-Host "--- tail"
        $lines | Select-Object -Last $Tail
    }
}