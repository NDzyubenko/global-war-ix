# Films the screens of the UI (gw_ui_film.script) in the installed game, on a copy of the latest quick save.
param([string]$Game = "D:\Games\Global War IX", [string]$Cap = "D:\Games\Global War IX\_gw_film_tools\gwcap.exe")
$ErrorActionPreference = "Stop"
if (Get-Process xrEngine -ErrorAction SilentlyContinue) { "GAME RUNNING, nothing done"; exit 1 }
if (!(Test-Path -LiteralPath $Cap)) { "NO RECORDER $Cap, nothing done"; exit 1 }
$data = "$Game\appdata_ix"; $saves = "$data\savedgames"; $out = "$data\logs\gw_film_ui"
$layer = "$Game\ixr_addons\69_gw_ui_film"
$test = "gwtest_ui"
if ((Test-Path -LiteralPath $layer) -or (Get-ChildItem -LiteralPath $saves | Where-Object Name -like "$test.*")) { "LEFTOVERS of an earlier run, nothing done"; exit 1 }

$scop = Get-ChildItem -LiteralPath $saves | Where-Object { $_.Name -like "*``[1``].scop" } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
# the name of the .scoc is in another encoding: it is the one written together with the .scop
$scoc = Get-ChildItem -LiteralPath $saves | Where-Object Extension -eq ".scoc" | Sort-Object { [math]::Abs(($_.LastWriteTime - $scop.LastWriteTime).TotalSeconds) } | Select-Object -First 1
if (!$scop -or [math]::Abs(($scoc.LastWriteTime - $scop.LastWriteTime).TotalSeconds) -gt 5) { "NO PAIR OF SAVE FILES, nothing done"; exit 1 }

New-Item -ItemType Directory -Force $out | Out-Null
$ltx = "$out\user.ltx.bak"
Copy-Item -LiteralPath "$data\user.ltx" $ltx
try {
	Copy-Item -LiteralPath $scop.FullName "$saves\$test.scop"
	Copy-Item -LiteralPath $scoc.FullName "$saves\$test.scoc"
	New-Item -ItemType Directory "$layer\scripts" | Out-Null
	Copy-Item -LiteralPath "$PSScriptRoot\gw_ui_film.script" "$layer\scripts"
	Set-Content -Encoding Ascii "$layer\addon.init" "name: gw_ui_film`ndepends:`n  - ixray_core"
	foreach ($f in "cmd.txt", "film.log") { if (Test-Path "$out\$f") { Remove-Item "$out\$f" } }

	$game_ = Start-Process "$Game\bin\xrEngine.exe" -WorkingDirectory $Game -PassThru -ArgumentList "-r4 -autotest -autotest_timeout 300 -gw_verbose -gw_video -autotest_frames 900000 -autotest_warmup 300 -autotest_post_cmd run_string gw_ui_film.run() -autotest_cmd start server($test/single/alife/load) client(localhost)"
	Start-Sleep 3
	$rec = Start-Process $Cap -ArgumentList "0 `"$out`" ring" -PassThru -NoNewWindow -RedirectStandardOutput "$out\cap.txt"
	# the main menu stops the scripts, so the end comes from here
	for ($i = 0; $i -lt 300 -and !$game_.HasExited; $i++) {
		if ((Test-Path "$out\film.log") -and (Select-String -LiteralPath "$out\film.log" -Pattern "step menu" -Quiet)) { break }
		Start-Sleep 1
	}
	Start-Sleep 5
	Set-Content -Encoding Ascii "$out\cmd.txt" "quit"
	if (!$rec.WaitForExit(15000)) { Stop-Process -Id $rec.Id -Force }
	if (!$game_.HasExited) { Stop-Process -Id $game_.Id -Force; $game_.WaitForExit(15000) | Out-Null }
}
finally {
	Copy-Item -LiteralPath $ltx "$data\user.ltx" -Force
	Get-ChildItem -LiteralPath $saves | Where-Object Name -like "$test.*" | Remove-Item
	foreach ($f in "$layer\scripts\gw_ui_film.script", "$layer\addon.init", "$layer\scripts", $layer) { if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f } }
}
Get-Content "$out\film.log", "$out\cap.txt" -ErrorAction SilentlyContinue
$log = Get-ChildItem "$data\logs" -Filter *.log | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Copy-Item -LiteralPath $log.FullName "$out\game.txt" -Force
Select-String -LiteralPath $log.FullName -Pattern 'FATAL|LUA\] Error|RUNTIME|shader compilation|gw_ui_film' | Select-Object -First 20 | ForEach-Object Line
Get-ChildItem $out | Select-Object Name, Length
