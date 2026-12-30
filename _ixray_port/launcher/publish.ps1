# Загрузка файлов лаунчера в релизы GitHub. Запускает только владелец репозитория: после подтверждения файлы увидят все.
#   publish.ps1 -What game   -Folder <base>             части полной игры, репозиторий global-war-ix-files, релиз base-<версия>
#   publish.ps1 -What update -Folder <release_v1.2.4>   обновление, репозиторий global-war-ix, релиз v<версия>, последний
# Оборвалось - запусти ещё раз, загруженное заново не грузится. Пока загружено не всё, релиз остаётся черновиком и не виден.
param(
    [Parameter(Mandatory)][ValidateSet("game", "update")][string]$What,
    [Parameter(Mandatory)][string]$Folder
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$Owner = "NDzyubenko"
# тот же файл: целиком загружен, размер и (новые gh её сообщают) сумма совпадают
function Same($f, $a) { $a -and $a.state -eq "uploaded" -and $a.size -eq $f.Length -and (-not $a.digest -or $a.digest -eq "sha256:" + (Get-FileHash $f.FullName).Hash) }
function Do-Gh { & $script:exe @args; if ($LASTEXITCODE) { throw "gh $($args[0]) $($args[1]): ошибка $LASTEXITCODE" } }

$script:exe = if ($env:GW_TEST_GH) { $env:GW_TEST_GH } else { (Get-Command gh -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source }
if (-not $exe -and (Test-Path "$env:ProgramFiles\GitHub CLI\gh.exe")) { $script:exe = "$env:ProgramFiles\GitHub CLI\gh.exe" }
if (-not $exe) { Write-Host "Нужна программа GitHub CLI. Поставь её с https://cli.github.com и запусти этот файл ещё раз."; exit 1 }
$ErrorActionPreference = "Continue"
& $exe auth status 2>&1 | Out-Null; $in = $LASTEXITCODE -eq 0
$ErrorActionPreference = "Stop"
if (-not $in) { Write-Host "Сейчас откроется вход в GitHub."; Do-Gh auth login --hostname github.com --git-protocol https --web }

if ($What -eq "game") {
    $info = Get-Content "$Folder\base.json" -Raw | ConvertFrom-Json
    $repo = "$Owner/global-war-ix-files"; $tag = "base-$($info.version)"; $title = "Global War IX $($info.version): files for the launcher"
    $files = @(Get-ChildItem "$Folder\base_$($info.version)_*.pack" | Sort-Object Name) + @(Get-Item "$Folder\base_$($info.version).txt.gz")
    $notes = "Parts of the game for the launcher. Nothing to download here by hand."
    if ((Get-FileHash $files[-1].FullName).Hash -ne $info.sha256) { throw "список файлов не от этого набора" }
} else {
    $info = Get-Content "$Folder\update.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    $repo = "$Owner/global-war-ix"; $tag = "v$($info.version)"; $title = "Global War IX $($info.version)"
    $zip = Get-Item "$Folder\gw_update_$($info.version).zip"
    if ((Get-FileHash $zip.FullName).Hash -ne $info.packs.($info.version).sha256) { throw "архив не от этого update.json" }
    $files = @($zip, (Get-Item "$Folder\update.json"))
    # лаунчер сразу спросит список полной игры: без него обновление не поставится ни у кого
    if ($info.whole.at -match "^https://github\.com/([^/]+/[^/]+)/releases/download/([^/]+)/?$") {
        $ErrorActionPreference = "Continue"
        $base = & $exe release view $matches[2] -R $matches[1] --json "assets,isDraft" 2>$null; $ok = $LASTEXITCODE -eq 0
        $ErrorActionPreference = "Stop"
        if ($ok) { $base = ($base -join "`n") | ConvertFrom-Json; $ok = -not $base.isDraft }
        if (-not $ok) { Write-Host "Сначала опубликуй файлы игры (PUBLISH 1), потом обновление."; exit 1 }
    }
    $n = $info.news[0]; $notes = (@($n.rus | ForEach-Object { "- $_" }) + "" + @($n.eng | ForEach-Object { "- $_" })) -join "`n"
}
$size = ($files | Measure-Object Length -Sum).Sum
Write-Host ("{0} файлов, {1:N2} ГБ -> https://github.com/{2}, релиз {3}" -f $files.Count, ($size / 1e9), $repo, $tag)
Write-Host "После загрузки релиз станет публичным: его увидят и смогут скачать все."
if ((Read-Host "Напиши yes, чтобы продолжить") -ne "yes") { exit 1 }

$ErrorActionPreference = "Continue"
& $exe repo view $repo --json name 2>&1 | Out-Null; $has = $LASTEXITCODE -eq 0
$ErrorActionPreference = "Stop"
if (-not $has) {
    if ($What -ne "game") { throw "нет репозитория $repo" }
    Do-Gh repo create $repo --public --add-readme --description "Global War IX: files for the launcher"
    Start-Sleep 5
}
$note = [IO.Path]::GetTempFileName(); [IO.File]::WriteAllText($note, $notes)     # UTF-8
$ErrorActionPreference = "Continue"
$old = & $exe release view $tag -R $repo --json "assets,isDraft" 2>$null; $found = $LASTEXITCODE -eq 0
$ErrorActionPreference = "Stop"
if (-not $found) { Do-Gh release create $tag -R $repo --draft --title $title --notes-file $note; $old = '{"assets":[],"isDraft":true}' }
$old = ($old -join "`n") | ConvertFrom-Json
$done = @{}; foreach ($a in $old.assets) { $done[$a.name] = $a }
if (-not $old.isDraft) {
    # опубликованное не подменяем: у игроков уже могли остаться старые суммы
    if (@($files | Where-Object { -not (Same $_ $done[$_.Name]) }).Count) { throw "релиз $tag уже опубликован, а файлы другие. Нужен новый номер версии" }
    Write-Host "Уже опубликовано."; exit 0
}
$i = 0
foreach ($f in $files) {
    $i++
    if ($What -eq "game" -and (Same $f $done[$f.Name])) { Write-Host "[$i/$($files.Count)] $($f.Name) уже там"; continue }
    Write-Host ("[{0}/{1}] {2}, {3:N0} МБ, {4:HH:mm}" -f $i, $files.Count, $f.Name, ($f.Length / 1e6), (Get-Date))
    for ($try = 1; ; $try++) {
        & $exe release upload $tag $f.FullName -R $repo --clobber
        if ($LASTEXITCODE -eq 0) { break }
        if ($try -ge 5) { throw "не загрузился $($f.Name). Запусти ещё раз, продолжится с него" }
        Write-Host "Обрыв, пробую ещё раз"; Start-Sleep (10 * $try)
    }
}
$now = (& $exe release view $tag -R $repo --json assets | ConvertFrom-Json).assets
foreach ($f in $files) { if (@($now | Where-Object { $_.name -eq $f.Name -and (Same $f $_) }).Count -ne 1) { throw "проверка: $($f.Name) загружен не целиком, запусти ещё раз" } }
if ($What -eq "game") { Do-Gh release edit $tag -R $repo --draft=false } else { Do-Gh release edit $tag -R $repo --draft=false --latest }
Remove-Item $note
Write-Host "Готово: https://github.com/$repo/releases/tag/$tag"
