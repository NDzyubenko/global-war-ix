# Films places of a level with a gun in the hands (gw_shots.script) in the installed game, on a copy of a save:
# the latest quick one, or the one written at -Stamp (ms since 1970; the names have letters a script file garbles).
# -Level goes to that level first. The game then writes an autosave: all saves are copied before and put back after.
param([string]$Game = "D:\Games\Global War IX", [string]$Cap = "D:\Games\Global War IX\_gw_film_tools\gwcap.exe", [long]$Stamp = 0, [string]$Level = "")
$ErrorActionPreference = "Stop"
if (Get-Process xrEngine -ErrorAction SilentlyContinue) { "GAME RUNNING, nothing done"; exit 1 }
if (!(Test-Path -LiteralPath $Cap)) { "NO RECORDER $Cap, nothing done"; exit 1 }
$data = "$Game\appdata_ix"; $saves = "$data\savedgames"; $out = "$data\logs\gw_film_shots"
$layer = "$Game\ixr_addons\69_gw_shots"
$test = "gwtest_shots"
if ((Test-Path -LiteralPath $layer) -or (Get-ChildItem -LiteralPath $saves | Where-Object Name -like "$test.*")) { "LEFTOVERS of an earlier run, nothing done"; exit 1 }

$scop = Get-ChildItem -LiteralPath $saves | Where-Object { $_.Name -like "*``[1``].scop" } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if ($Stamp) { $scop = Get-ChildItem -LiteralPath $saves | Where-Object Extension -eq ".scop" | Sort-Object { [math]::Abs(([DateTimeOffset]$_.LastWriteTimeUtc).ToUnixTimeMilliseconds() - $Stamp) } | Select-Object -First 1 }
# the name of the .scoc is in another encoding: it is the one written together with the .scop
$scoc = Get-ChildItem -LiteralPath $saves | Where-Object Extension -eq ".scoc" | Sort-Object { [math]::Abs(($_.LastWriteTime - $scop.LastWriteTime).TotalSeconds) } | Select-Object -First 1
if (!$scop -or [math]::Abs(($scoc.LastWriteTime - $scop.LastWriteTime).TotalSeconds) -gt 5) { "NO PAIR OF SAVE FILES, nothing done"; exit 1 }

New-Item -ItemType Directory -Force $out | Out-Null
$ltx = "$out\user.ltx.bak"
Copy-Item -LiteralPath "$data\user.ltx" $ltx
$keep = "$out\saves_before"
if (Test-Path -LiteralPath $keep) { "OLD COPY OF THE SAVES in $keep, nothing done"; exit 1 }
Copy-Item -LiteralPath $saves $keep -Recurse
try {
	Copy-Item -LiteralPath $scop.FullName "$saves\$test.scop"
	Copy-Item -LiteralPath $scoc.FullName "$saves\$test.scoc"
	New-Item -ItemType Directory "$layer\scripts" | Out-Null
	Copy-Item -LiteralPath "$PSScriptRoot\gw_shots.script" "$layer\scripts"
	Set-Content -Encoding Ascii "$layer\addon.init" "name: gw_shots`ndepends:`n  - ixray_core"
	foreach ($f in "cmd.txt", "film.log", "level.txt", "jumped.txt") { if (Test-Path "$out\$f") { Remove-Item "$out\$f" } }
	if ($Level) { Set-Content -Encoding Ascii "$out\level.txt" $Level }

	$game_ = Start-Process "$Game\bin\xrEngine.exe" -WorkingDirectory $Game -PassThru -ArgumentList "-r4 -autotest -autotest_timeout 360 -gw_verbose -gw_video -autotest_frames 900000 -autotest_warmup 300 -autotest_post_cmd run_string gw_shots.run() -autotest_cmd start server($test/single/alife/load) client(localhost)"
	Start-Sleep 3
	$rec = Start-Process $Cap -ArgumentList "0 `"$out`" ring" -PassThru -NoNewWindow -RedirectStandardOutput "$out\cap.txt"
	if (!$game_.WaitForExit(300000)) { "TIMEOUT, closing the game" }
	if (!$rec.WaitForExit(15000)) { Stop-Process -Id $rec.Id -Force }
	if (!$game_.HasExited) { Stop-Process -Id $game_.Id -Force; $game_.WaitForExit(15000) | Out-Null }
}
finally {
	Copy-Item -LiteralPath $ltx "$data\user.ltx" -Force
	Get-ChildItem -LiteralPath $saves | Where-Object Name -like "$test.*" | Remove-Item
	foreach ($f in Get-ChildItem -LiteralPath $saves -File) {
		$was = "$keep\$($f.Name)"
		if (!(Test-Path -LiteralPath $was)) { "new save file, taken away to ${out}: $($f.Name)"; Move-Item -LiteralPath $f.FullName $out -Force }
	}
	foreach ($was in Get-ChildItem -LiteralPath $keep -File) {
		$now = Get-Item -LiteralPath "$saves\$($was.Name)" -ErrorAction SilentlyContinue
		if (!$now -or $now.LastWriteTimeUtc -ne $was.LastWriteTimeUtc -or $now.Length -ne $was.Length) { "put back: $($was.Name)"; Copy-Item -LiteralPath $was.FullName "$saves\$($was.Name)" -Force }
	}
	foreach ($f in "$layer\scripts\gw_shots.script", "$layer\addon.init", "$layer\scripts", $layer) { if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f } }
}
Get-Content "$out\film.log", "$out\cap.txt" -ErrorAction SilentlyContinue
$log = Get-ChildItem "$data\logs" -Filter *.log | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Copy-Item -LiteralPath $log.FullName "$out\game.txt" -Force
Select-String -LiteralPath $log.FullName -Pattern 'FATAL|LUA\] Error|RUNTIME|shader compilation|gw_shots' | Select-Object -First 20 | ForEach-Object Line
Get-ChildItem $out | Select-Object Name, Length
