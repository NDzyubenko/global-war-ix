param([string]$Post, [string]$Name, [int]$Warm = 300, [int]$Frames = 200, [string]$Extra = "")
$o = "D:\Games\Global War IX Clean"; $sp = "D:\gw_scratch"
Get-ChildItem "$o\appdata_ix\logs" -Filter "autotest_*.tga" | Remove-Item -ErrorAction SilentlyContinue
. "$sp\winmodec.ps1"; Enter-Windowed
$p = Start-Process "$o\bin\xrEngine.exe" -ArgumentList "-r4 -autotest -autotest_timeout 900 $Extra -autotest_frames $Frames -autotest_warmup $Warm -autotest_shot $($Frames-1) -autotest_post_cmd $Post -autotest_cmd start server(gwtest_c1/single/alife/load) client(localhost)" -WorkingDirectory $o -PassThru
$p.WaitForExit(900000) | Out-Null
Exit-Windowed
$t = Get-ChildItem "$o\appdata_ix\logs" -Filter "autotest_*.tga" | Sort-Object Name | Select-Object -Last 1
if ($t) { & powershell -ExecutionPolicy Bypass -File "$sp\tga2png.ps1" $t.FullName "$sp\$Name.png" 1600 }
$l = Get-ChildItem "$o\appdata_ix\logs" -Filter *.log | Sort-Object LastWriteTime -Desc | Select-Object -First 1
Select-String $l.FullName -Pattern 'gw_ixray_compat\]|RESULT|FATAL|LUA\] Error|motion not found' | Select-Object -First 30 | ForEach-Object Line
