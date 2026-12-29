# The complete one-piece game for players: the installer release\GlobalWarIX_Full_<ver>.exe + .bin, and the list and parts for the launcher's repair.
# Both are made from the same two folders: the game (gamedata is read straight from it) and a small stage with everything else.
#   -Step stage     only the stage: bin, docs, the launcher, default options
#   -Step base      make_base.py: the list and the parts
#   -Step installer Inno Setup, takes long
param(
    [Parameter(Mandatory)][string]$Game,                    # made by make_one_game.py
    [Parameter(Mandatory)][string]$Launcher,                # GlobalWarIX_Launcher.exe
    [Parameter(Mandatory)][string]$Options,                 # default axr_options.ltx, not the one somebody played with
    [Parameter(Mandatory)][string]$Out,
    [Parameter(Mandatory)][string]$Version,
    [string]$Level = "max",
    [ValidateSet("stage", "base", "installer")][string[]]$Step = @("stage", "base", "installer")
)
$ErrorActionPreference = "Stop"
$Stage = Join-Path $Out "stage"
(Get-Process -Id $PID).PriorityClass = "BelowNormal"

if ($Step -contains "stage") {
    if (Test-Path $Stage) { throw "$Stage is there already" }
    New-Item -ItemType Directory -Force "$Stage\bin", "$Stage\docs", "$Stage\launcher", "$Stage\gamedata\configs" | Out-Null
    Get-ChildItem "$Game\bin" -File | Where-Object { $_.Extension -notin ".pdb", ".log", ".mdmp", ".bak", ".orig" -and $_.Name -notlike "xrCompress*" } | Copy-Item -Destination "$Stage\bin"
    foreach ($f in "msvcp140.dll", "vcruntime140.dll", "vcruntime140_1.dll", "vcomp140.dll", "xrEngine.exe", "xrGame.dll") { if (-not (Test-Path "$Stage\bin\$f")) { throw "bin has no $f" } }
    Copy-Item "$Game\docs\*" "$Stage\docs" -Recurse -Exclude "files_from.json"
    foreach ($f in "fsgame.ltx", ".xrignore", "engine_external.ltx") { Copy-Item "$Game\$f" $Stage }
    Copy-Item $Options "$Stage\gamedata\configs\axr_options.ltx"
    Copy-Item $Launcher "$Stage\GlobalWarIX_Launcher.exe"
    [IO.File]::WriteAllText("$Stage\gamedata\configs\gw_version.ltx", "[version]`r`nnumber = $Version`r`n")      # the corner of the menu, as make_update.py writes it
    Set-Content "$Stage\docs\full_version.txt" $Version -Encoding ascii
    Set-Content "$Stage\launcher\full.txt" $Version -Encoding ascii     # tells the launcher that this is the complete game, even when half of it is lost
}
if ($Step -contains "base") {
    & python "$PSScriptRoot\launcher\make_base.py" $Game $Version "$Out\base" --add $Stage
    if ($LASTEXITCODE) { throw "make_base failed" }
}
if ($Step -contains "installer") {
    $iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $iscc) { throw "Inno Setup 6 not found" }
    New-Item -ItemType Directory -Force "$Out\release" | Out-Null
    & $iscc "/DAppVersion=$Version" "/DStage=$Stage" "/DBuild=$Game" "/DLevel=$Level" "/O$Out\release" "$PSScriptRoot\release_files\GlobalWarIX_Full.iss"
    if ($LASTEXITCODE) { throw "ISCC failed" }
}
