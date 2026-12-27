# Builds the installer of the complete game: release\GlobalWarIX_Full_<ver>.exe + .bin parts.
# The big folders (gamedata, STCoP) are read straight from the clean build; everything small goes through release\stage_full.
param(
    [string]$Build   = "D:\Games\Global War IX Clean",
    [string]$Version = "1.0",
    [string]$Level   = "max",
    [string]$Out     = ""
)
$ErrorActionPreference = "Stop"
$Port  = $PSScriptRoot
$Rel   = Join-Path $Port "release"
if (-not $Out) { $Out = $Rel }
$Stage = Join-Path $Rel "stage_full"
$Sym   = Join-Path $Rel "symbols_$Version"
if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Force "$Stage\bin", "$Stage\docs", $Sym | Out-Null

Get-ChildItem (Join-Path $Build "bin") -File | ForEach-Object {
    if ($_.Extension -eq ".pdb") { Copy-Item $_.FullName $Sym -Force; return }
    if ($_.Name -like "xrCompress*") { return }
    Copy-Item $_.FullName "$Stage\bin" -Force
}
# the VC++ runtime next to the game: no separate download for the player
$crt = Get-ChildItem "${env:ProgramFiles(x86)}\Microsoft Visual Studio\2022\BuildTools\VC\Redist\MSVC\*\x64\Microsoft.VC143.CRT" -Directory | Sort-Object FullName | Select-Object -Last 1
if (-not $crt) { throw "VC++ runtime not found" }
Copy-Item "$($crt.FullName)\*.dll" "$Stage\bin" -Force
Copy-Item (Join-Path (Split-Path $crt.FullName) "Microsoft.VC143.OpenMP\vcomp140.dll") "$Stage\bin" -Force

& robocopy (Join-Path $Build "ixr_addons") "$Stage\ixr_addons" /E /XD (Join-Path $Build "ixr_addons\15_stcop_assets") /NFL /NDL /NJH /NJS /NP /R:1 /W:1 | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed: $LASTEXITCODE" }
$global:LASTEXITCODE = 0
if (Get-ChildItem "$Stage\ixr_addons" -Recurse -Filter "gw_film*") { throw "a filming script is in the build" }

# players get GW's default options, not mine; the broken "difficulty" line of the original goes away (the game has its own default)
$cp = [Text.Encoding]::GetEncoding(1251)
$opt = [IO.File]::ReadAllLines((Join-Path (Split-Path $Port) "gamedata\configs\axr_options.ltx"), $cp) | Where-Object { $_ -notmatch '^\s*difficulty\s*=' }
[IO.File]::WriteAllLines("$Stage\ixr_addons\05_gw_war\configs\axr_options.ltx", [string[]]$opt, $cp)
foreach ($f in "fsgame.ltx", ".xrignore", "engine_external.ltx") { Copy-Item (Join-Path $Build $f) $Stage -Force }
Copy-Item "D:\Games\ixray-1.6-stcop\LICENSE.md" "$Stage\docs\IX-Ray_LICENSE.md" -Force
Copy-Item "$Port\release_files\README_full.txt" "$Stage\docs\README.txt" -Force
Set-Content "$Stage\docs\full_version.txt" $Version -Encoding ascii

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 not found" }
New-Item -ItemType Directory -Force $Out | Out-Null
(Get-Process -Id $PID).PriorityClass = "BelowNormal"
& $iscc "/DAppVersion=$Version" "/DStage=$Stage" "/DBuild=$Build" "/DLevel=$Level" "/O$Out" "$Port\release_files\GlobalWarIX_Full.iss"
if ($LASTEXITCODE) { throw "ISCC failed" }
