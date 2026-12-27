# Builds the public release of "Global War IX" from the clean build:
#   release\stage\   files the installer ships (engine without .pdb, ixr_addons, ltx files)
#   release\symbols\ the .pdb of this engine build, kept to read players' crash dumps
#   release\GlobalWarIX_Setup_<ver>.exe (+ .bin parts)  (when Inno Setup 6 is installed)
# Ships the engine, all layers and the STCoP Weapon Pack. GW's own assets (levels, meshes, sounds,
# textures: ~29 GB) are NOT shipped: the installer links them from the player's Global War Beta 0.5.5.
param(
    [string]$Build   = "D:\Games\Global War IX Clean",
    [string]$Version = "0.1"
)
$ErrorActionPreference = "Stop"
$Port  = $PSScriptRoot
$Rel   = Join-Path $Port "release"
$Stage = Join-Path $Rel "stage"
$Sym   = Join-Path $Rel "symbols"

if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Force $Stage, $Sym | Out-Null

# engine: everything but debug symbols and the archive tool
New-Item -ItemType Directory -Force (Join-Path $Stage "bin") | Out-Null
Get-ChildItem (Join-Path $Build "bin") -File | ForEach-Object {
    if ($_.Extension -eq ".pdb") { Copy-Item $_.FullName $Sym -Force; return }
    if ($_.Name -like "xrCompress*") { return }
    Copy-Item $_.FullName (Join-Path $Stage "bin") -Force
}

# layers: IX-Ray, GW's war, our fixes, IX UI, STCoP
# STCoP's assets (~6 GB) are junctions into the STCoP Weapon Pack here: robocopy copies their contents,
# so the installer carries the whole weapon pack (the player needs only Global War).
& robocopy (Join-Path $Build "ixr_addons") (Join-Path $Stage "ixr_addons") /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1 | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed: $LASTEXITCODE" }
$global:LASTEXITCODE = 0
# the build keeps my own game options: players get GW's defaults
Copy-Item (Join-Path (Split-Path $Port) "gamedata\configs\axr_options.ltx") (Join-Path $Stage "ixr_addons\05_gw_war\configs\axr_options.ltx") -Force
foreach ($f in "fsgame.ltx", ".xrignore", "engine_external.ltx") { Copy-Item (Join-Path $Build $f) $Stage -Force }

# licenses and readme
New-Item -ItemType Directory -Force (Join-Path $Stage "docs") | Out-Null
Copy-Item "D:\Games\ixray-1.6-stcop\LICENSE.md" (Join-Path $Stage "docs\IX-Ray_LICENSE.md") -Force
Copy-Item (Join-Path $Port "release_files\README.txt") (Join-Path $Stage "docs\README.txt") -Force

$mb = [math]::Round(((Get-ChildItem $Stage -Recurse -File | Measure-Object Length -Sum).Sum) / 1MB)
Write-Host "stage: $mb MB"

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { Write-Warning "Inno Setup 6 not found: stage is ready, no .exe built"; return }
& $iscc "/DAppVersion=$Version" "/DStage=$Stage" "/O$Rel" (Join-Path $Port "release_files\GlobalWarIX.iss")
if ($LASTEXITCODE) { throw "ISCC failed" }
