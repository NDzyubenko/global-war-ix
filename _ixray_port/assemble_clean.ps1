# Assembles "Global War IX Clean": IX-Ray in full (CoP + its CoC layer) + only GW's war
# (scripts, configs) + GW's assets (levels, spawns, meshes...). See CLEAN_MOD_PLAN.md.
# Original GW install is NOT modified: its gamedata is mounted read-only via junction,
# IX-Ray files and our fixes are layered on top as ixr_addons.
#
# Usage: powershell -ExecutionPolicy Bypass -File assemble.ps1 [-IxBin <path to built bin>]
param(
    [string]$GwRoot  = "D:\Games\Global War",
    [string]$IxRoot  = "D:\Games\ixray-1.6-stcop",
    [string]$OutRoot = "D:\Games\Global War IX Clean",
    [string]$IxBin   = "D:\Games\Global War IX\bin",
    [string]$GammaMods = ""   # folder with the unpacked graphics mods for gen_gw_gamma.py and gen_gw_gamma_textures.py; empty = without them
)
$ErrorActionPreference = "Stop"
$PortDir = Join-Path $GwRoot "_ixray_port"

New-Item -ItemType Directory -Force $OutRoot | Out-Null

# 1. gamedata: only GW's assets (levels, spawns, meshes, textures, sounds...) as junctions.
#    Logic (configs, scripts), shaders and fonts come from IX; GW's war goes in a layer.
$gd = Join-Path $OutRoot "gamedata"
$gwGd = Join-Path $GwRoot "gamedata"
New-Item -ItemType Directory -Force $gd | Out-Null
foreach ($dir in Get-ChildItem $gwGd -Directory) {
    if ($dir.Name -in @("configs", "scripts", "shaders", "fonts", "tools")) { continue }
    $dst = Join-Path $gd $dir.Name
    if (-not (Test-Path $dst)) { New-Item -ItemType Junction -Path $dst -Target $dir.FullName | Out-Null }
}
Get-ChildItem $gwGd -File | ForEach-Object { Copy-Item $_.FullName (Join-Path $gd $_.Name) -Force }
New-Item -ItemType Directory -Force (Join-Path $gd "configs") | Out-Null   # GW scripts write settings here

# 2. fsgame.ltx + .xrignore
Copy-Item (Join-Path $PortDir "fsgame.ltx") (Join-Path $OutRoot "fsgame.ltx") -Force
Copy-Item (Join-Path $PortDir ".xrignore")  (Join-Path $OutRoot ".xrignore")  -Force

function Copy-Tree([string]$src, [string]$dst, [string[]]$deny, $skip = $null) {
    $n = 0
    Get-ChildItem $src -Recurse -File | ForEach-Object {
        $rel = $_.FullName.Substring($src.Length + 1)
        if ($skip -and $skip.Contains($rel.ToLower())) { return }
        if ($deny | Where-Object { $rel -match $_ }) { return }
        $d = Join-Path $dst $rel
        New-Item -ItemType Directory -Force (Split-Path $d) | Out-Null
        Copy-Item $_.FullName $d -Force; $n++
    }
    return $n
}

# 3. IX-Ray in full: CoP base + its CoC layer (00 = the path the generators expect)
$core = Join-Path $OutRoot "ixr_addons\00_ixray_core"
if (Test-Path $core) { Remove-Item $core -Recurse -Force }
New-Item -ItemType Directory -Force $core | Out-Null
Set-Content -Path (Join-Path $core "addon.init") -Encoding utf8 -Value "name: ixray_core"
$n = Copy-Tree (Join-Path $IxRoot "gamedata") $core @()
$n += Copy-Tree (Join-Path $IxRoot "gamedata_coc") $core @('^scripts\\ixr_framework\\ixr_callback_binder\.script$', '^scripts\\ixr_framework\\ixr_npc_info\.script$', '^scripts\\ixr_framework\\global_options\\')
Write-Host "ixray_core: $n files"

# 3a. GW's war: its scripts and configs on top of IX, minus gw_war_exclude.txt
$war = Join-Path $OutRoot "ixr_addons\05_gw_war"
$ownOptions = Join-Path $war "configs\axr_options.ltx"
$keepOptions = if (Test-Path $ownOptions) { [IO.File]::ReadAllBytes($ownOptions) } else { $null }
$ownAlife = Join-Path $war "configs\alife.ltx"
$keepAlife = if (Test-Path $ownAlife) { [IO.File]::ReadAllBytes($ownAlife) } else { $null }
# what the player made in the faction editor
$editorFiles = "faction_editor_config.ltx", "misc\simulations\default_custom.ltx", "misc\simulation_objects_props_custom.ltx", "creatures\game_relations_custom.ltx", "misc\armament\custom", "misc\squad_descr\custom"
$keepEditor = @{}
$hadWar = Test-Path (Join-Path $war "configs")
foreach ($e in $editorFiles) {
    $p = Join-Path $war "configs\$e"
    if (Test-Path $p) { Get-ChildItem $p -Recurse -File | ForEach-Object { $keepEditor[$_.FullName] = [IO.File]::ReadAllBytes($_.FullName) } }
}
if (Test-Path $war) { Remove-Item $war -Recurse -Force }
New-Item -ItemType Directory -Force $war | Out-Null
Set-Content -Path (Join-Path $war "addon.init") -Encoding utf8 -Value "name: gw_war"
$warDeny = @(Get-Content (Join-Path $PortDir "gw_war_exclude.txt") | Where-Object { $_ -and -not $_.StartsWith('#') })
# files IX has with the same content (generated lists): IX's copy is used
$takeIx = @{ scripts = New-Object 'System.Collections.Generic.HashSet[string]'; configs = New-Object 'System.Collections.Generic.HashSet[string]' }
foreach ($t in @(@("scripts", "gw_war_take_ix.txt"), @("scripts", "gw_war_prefer_ix.txt"), @("configs", "gw_war_take_ix_configs.txt"))) {
    Get-Content (Join-Path $PortDir $t[1]) | Where-Object { $_ -and -not $_.StartsWith('#') } | ForEach-Object { [void]$takeIx[$t[0]].Add($_.ToLower()) }
}
$n = 0
foreach ($d in "scripts", "configs") { $n += Copy-Tree (Join-Path $gwGd $d) (Join-Path $war $d) ($warDeny | ForEach-Object { $_ -replace "^\^$d\\\\", '^' }) $takeIx[$d] }
Write-Host "gw_war: $n files"
# scripts with war and non-war edits: IX's copy plus GW's war functions (tools/merge_war.py)
Push-Location $PortDir
python tools/war_classify.py | Select-String -Pattern '^== gw_mixed' -Context 0,200 | ForEach-Object { $_.Context.PostContext } | python tools/merge_war.py | Out-Null
Pop-Location
if ($LASTEXITCODE) { throw "merge_war.py failed" }
$(if ($env:GW_NO_MERGE) { @() } else { Get-ChildItem (Join-Path $PortDir "out\gw_merged") -Filter *.script }) | Where-Object { $m = "scripts\$($_.Name)"; -not ($warDeny | Where-Object { $m -match $_ }) } | ForEach-Object { Copy-Item $_.FullName (Join-Path $war "scripts\$($_.Name)") -Force }
Write-Host "gw_war: merged $((Get-ChildItem (Join-Path $PortDir 'out\gw_merged') -Filter *.script).Count) scripts (out\gw_merged\report.txt)"
python (Join-Path $PortDir "tools\append_ix_funcs.py") $IxRoot $war
if ($LASTEXITCODE) { throw "append_ix_funcs.py failed" }
python (Join-Path $PortDir "tools\restore_ix_strings.py") $IxRoot $gwGd $war
if ($LASTEXITCODE) { throw "restore_ix_strings.py failed" }
$gwData = $gwGd

# 3b. IX-Ray DLTX patches (mod_*_ixray.ltx) are written for CoP data: their ![section]
#     overrides would rewrite GW items with CoP values, and plain [section]s collide with
#     sections GW already has. Keep only brand-new sections that GW doesn't define.
$gwSections = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
Get-ChildItem (Join-Path $gwGd "configs") -Recurse -Filter *.ltx | ForEach-Object {
    foreach ($m in [regex]::Matches([IO.File]::ReadAllText($_.FullName), '(?m)^\s*\[([^\]]+)\]')) { [void]$gwSections.Add($m.Groups[1].Value.Trim()) }
}
Get-ChildItem (Join-Path $core "configs") -Recurse -Filter "mod_*.ltx" | Where-Object { $_.Name -ne "mod_script_ixray.ltx" } | ForEach-Object {
    $out = New-Object System.Collections.Generic.List[string]
    $keep = $true; $dropped = 0
    foreach ($line in [IO.File]::ReadAllLines($_.FullName)) {
        if ($line -match '^\s*(!?)\[([^\]]+)\]') {
            $keep = ($matches[1] -ne '!') -and -not $gwSections.Contains($matches[2].Trim())
            if (-not $keep) { $dropped++ }
        }
        if ($keep) { $out.Add($line) }
    }
    [IO.File]::WriteAllLines($_.FullName, $out)
    Write-Host "  filtered $($_.Name): dropped $dropped sections"
}

# 3c. engine_external.ltx is read before addons are mounted -> also put it in the root
Copy-Item (Join-Path $IxRoot "gamedata_coc\configs\engine_external.ltx") (Join-Path $OutRoot "engine_external.ltx") -Force
# GW's hand animations for items in hands (detectors etc.) live in their own omf files: append them to the hands model
foreach ($ee in @((Join-Path $OutRoot "engine_external.ltx"), (Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\engine_external.ltx"))) {
if (Test-Path $ee) { (Get-Content $ee -Raw) -replace '(?m)^(PlayerHudOmfAdditional\s*=\s*)([^;\r\n]*?)(\s*;|\s*$)', '$1$2,globalwar_weapons\wpn_hand_animations\barry_devices_hud_hands$3' | Set-Content $ee -Encoding ascii -NoNewline } }

# 4. GW compat layer (our fixes), depends on core
$compatSrc = Join-Path $PortDir "gw_ixray_compat"
$compat = Join-Path $OutRoot "ixr_addons\10_gw_ixray_compat"
if (Test-Path $compat) { Remove-Item $compat -Recurse -Force }
if (Test-Path $compatSrc) { Copy-Item $compatSrc $compat -Recurse -Force; Write-Host "gw_ixray_compat copied" }
# 4a0. the war core written for IX, in place of 14 GW scripts (gw_war_exclude.txt)
$warCore = Join-Path $OutRoot "ixr_addons\06_war_core"
if (Test-Path $warCore) { Remove-Item $warCore -Recurse -Force }
Copy-Item (Join-Path $PortDir "gw_war_core") $warCore -Recurse -Force
Set-Content -Path (Join-Path $warCore "addon.init") -Encoding utf8 -Value "name: war_core"
# IX's _g.script plus one line: the war's additions load right after it
$g = [IO.File]::ReadAllText((Join-Path $core "scripts\_g.script"), [Text.Encoding]::GetEncoding(1251))
[IO.File]::WriteAllText((Join-Path $warCore "scripts\_g.script"), $g + "`r`n`r`n-- [GW IX] the war's part of the base`r`nprefetch(`"war_base`")`r`n", [Text.Encoding]::GetEncoding(1251))

# captions: IX ships the script with its whole text commented out; the war's options and sounds use it
$cc = [IO.File]::ReadAllText((Join-Path $core "scripts\closecaption.script"), [Text.Encoding]::GetEncoding(1251)).Replace("`r`n", "`n")
$b = $cc.IndexOf("`n--[[`n"); $e = $cc.LastIndexOf("`n]]")
if ($b -lt 0 -or $e -lt $b) { throw "closecaption: comment block not found" }
$cc = $cc.Substring(0, $b) + $cc.Substring($b + 5, $e - $b - 5) + "`n"
# the war's options window has no sound page: nothing to do there
foreach ($h in @(@("opt_menu_on_accept(menu,opt,con)", "tab_captioning"), @("opt_menu_on_init(menu)", "dlg_sound"), @("opt_menu_on_set_values(menu,opt)", "tab_captioning"))) {
    if (-not $cc.Contains("local function $($h[0])`n")) { throw "closecaption: $($h[0]) not found" }
    $cc = $cc.Replace("local function $($h[0])`n", "local function $($h[0])`n`tif not menu.$($h[1]) then return end`n")
}
[IO.File]::WriteAllText((Join-Path $warCore "scripts\closecaption.script"), $cc, [Text.Encoding]::GetEncoding(1251))

# IX's storage waits for a save file; the war starts a new game without one: an empty storage is ready as soon as the player is there
$st = Join-Path $core "scripts\ixr_framework\modules\ixr_module_storage.script"
$t = [IO.File]::ReadAllText($st, [Text.Encoding]::GetEncoding(1251)).Replace("`r`n", "`n")
$old = "`treturn ixr_store.dynamic_vars.storage_loaded`n"
if (-not $t.Contains($old)) { throw "ixr_module_storage: is_storage_loaded not found" }
[IO.File]::WriteAllText($st, $t.Replace($old, "`tif db.actor then ixr_store.dynamic_vars.storage_loaded = true end`n" + $old), [Text.Encoding]::GetEncoding(1251))

# a hit stronger than the health leaves a man wounded; it must count the health by rank (gw_difficulty), or the first bullet downs everybody
$mo = Join-Path $core "scripts\xr_motivator.script"
$t = [IO.File]::ReadAllText($mo, [Text.Encoding]::GetEncoding(1251))
$old = "amount >= obj.health*100"
if (-not $t.Contains($old)) { throw "xr_motivator: the hit check not found" }
[IO.File]::WriteAllText($mo, $t.Replace($old, "amount * obj:get_hit_damage_factor() >= obj.health*100"), [Text.Encoding]::GetEncoding(1251))

# 4a. IX calls actor_menu.prop_box_* on right click in the inventory, GW's actor_menu.script
# replaces IX's and has no such functions (fatal) -> point the callbacks at the compat script
$gg = Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\game_global.ltx"
if (Test-Path $gg) {
    (Get-Content $gg -Raw) -replace 'actor_menu\.prop_box_', 'gw_ixray_compat.prop_box_' -replace '(?m)^bolt_item = bolt', "bolt_item = bolt`r`nactor_bolts = false" | Set-Content $gg -Encoding ascii -NoNewline
}

# 4p. the "lie down" action: default key and its line in the controls options
$dc = Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\ixray_settings\default_controls.ltx"
$t = [IO.File]::ReadAllText($dc) -replace '(?m)^bind quick_kick kZ\r?\n', ''   # speech_menu_1 took that key from it anyway
[IO.File]::WriteAllText($dc, $t.TrimEnd() + "`r`nbind prone kZ`r`nbind parkour kT`r`n")
$kb = Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\ui\ui_keybinding.xml"
$t = [IO.File]::ReadAllText($kb, [Text.Encoding]::GetEncoding(1251))
$t2 = $t -replace '(?m)^(\s*<command id="kb_crouch"[^\r\n]*)', "`$1`r`n`t`t<command id=`"kb_gw_prone`" exe=`"prone`"/>`r`n`t`t<command id=`"kb_gw_parkour`" exe=`"parkour`"/>"
if ($t2 -eq $t) { throw "ui_keybinding: kb_crouch not found" }
[IO.File]::WriteAllText($kb, $t2, [Text.Encoding]::GetEncoding(1251))

# 4x. PDA map: labs from IX as points, not rectangles over the surface map
python (Join-Path $PortDir "tools\ix_map_rects.py") (Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\game_maps_single.ltx") (Join-Path $war "configs\game_maps_single.ltx")
if ($LASTEXITCODE) { throw "ix_map_rects.py failed" }

# 4w. enemy health bar: IX's frame for IX's bar (GW's 80x10 frame left the IX bar gray and outside it),
#     centred so it does not cover GW's capture bars at the top right
python (Join-Path $PortDir "tools\ix_xml_node.py") (Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\ui") (Join-Path $war "configs\ui") cs_enemy_health:x=350 ui_custom_msgs.xml ui_custom_msgs_16.xml
if ($LASTEXITCODE) { throw "ix_xml_node.py failed" }

# the player's own choices in that window survive a rebuild
if ($keepOptions) { [IO.File]::WriteAllBytes((Join-Path $war "configs\axr_options.ltx"), $keepOptions) }
if ($hadWar) {
    foreach ($e in $editorFiles) { $p = Join-Path $war "configs\$e"; if (Test-Path $p) { Get-ChildItem $p -Recurse -File | Remove-Item -Force } }
    foreach ($p in $keepEditor.Keys) { New-Item -ItemType Directory -Force (Split-Path $p) | Out-Null; [IO.File]::WriteAllBytes($p, $keepEditor[$p]) }
}
if ($keepAlife) { [IO.File]::WriteAllBytes($ownAlife, $keepAlife) }

# 4v. upgrades, on IX's script: STCoP keeps its weapon upgrade trees in system.ltx, not in item_upgrades.ltx, so the
#     mechanic's price/precondition lookups read the system ini (the engine already does). STCoP recoil upgrades change
#     pattern_factor, IX's tooltip only reads cam_dispersion: showed 0%. "normalize(..)-100/2" lacks its brackets.
$t = [IO.File]::ReadAllText((Join-Path $core "scripts\inventory_upgrades.script"), [Text.Encoding]::GetEncoding(1251)).Replace("`r`n", "`n")
$old = 'local char_ini = ini_file("item_upgrades.ltx")'
if (-not $t.Contains($old)) { throw "upgrades patch: anchor not found" }
$t = $t.Replace($old, 'local char_ini = system_ini()')
$t = [regex]::Replace($t, '(normalize\(val,[\d.]+,0\))-100/2', '($1-100)/2')
$old = "`t`t`tval = char_ini:r_float_ex(section_table[i],`"cam_dispersion`") or 0"
if (-not $t.Contains($old)) { throw "upgrades patch: recoil anchor not found" }
$t = $t.Replace($old, @'
			val = char_ini:r_float_ex(section_table[i],"pattern_factor") or char_ini:r_float_ex(section_table[i],"zoom_pattern_factor") or 0
			if (val ~= 0) then -- [GW IX] change of the pattern recoil, in % of the gun's own
				local base = sysini:section_exist(actual_section) and sysini:r_float_ex(actual_section,"pattern_factor") or 0.035
				sum = sum + val/(base > 0 and base or 0.035)*100
			end
'@.Replace("`r`n", "`n") + "`n" + $old)
[IO.File]::WriteAllText((Join-Path $warCore "scripts\inventory_upgrades.script"), $t, [Text.Encoding]::GetEncoding(1251))

# 4w. IX's alife_storage_manager with the war's safe .scoc writing (war_saves)
python (Join-Path $PortDir "tools\gen_storage.py") (Join-Path $core "scripts\alife_storage_manager.script") (Join-Path $warCore "scripts\alife_storage_manager.script")
if ($LASTEXITCODE) { throw "gen_storage.py failed" }
# 4w1. IX's main menu with the war's buttons, keys and saving rules (war_menu)
python (Join-Path $PortDir "tools\gen_main_menu.py") (Join-Path $core "scripts\ui_main_menu.script") (Join-Path $warCore "scripts\ui_main_menu.script")
if ($LASTEXITCODE) { throw "gen_main_menu.py failed" }
python (Join-Path $PortDir "tools\gen_smart_terrain.py") (Join-Path $core "scripts\smart_terrain.script") (Join-Path $warCore "scripts\smart_terrain.script")
if ($LASTEXITCODE) { throw "gen_smart_terrain.py failed" }

# 4r. GW oggs whose comment header is split in two packets: IX's libvorbis rejects them (silence, and they used
#     to throw in NPC spawn). Repaired copies (made once into out\ogg_fix, delete it to redo) go to the compat layer.
$oggFix = Join-Path $PortDir "out\ogg_fix"
if (-not (Test-Path $oggFix)) {
    python (Join-Path $PortDir "tools\fix_ogg_headers.py") (Join-Path $GwRoot "gamedata\sounds") (Join-Path $oggFix "sounds")
    if ($LASTEXITCODE) { throw "fix_ogg_headers.py failed" }
}
Copy-Item -Path (Join-Path $oggFix "*") -Destination $compat -Recurse -Force

# 4s. HUD statics IX's engine asks for (nv_tunnel when night vision is on) that GW's ui_custom_msgs.xml
#     lacks: copy the missing top-level nodes from IX's file
$cmIx = Join-Path $core "configs\ui\ui_custom_msgs.xml"
$cmGw = Join-Path $war "configs\ui\ui_custom_msgs.xml"
$ixT = [IO.File]::ReadAllText($cmIx, [Text.Encoding]::GetEncoding(1251))
$gwT = [IO.File]::ReadAllText($cmGw, [Text.Encoding]::GetEncoding(1251))
$added = 0
foreach ($m in [regex]::Matches(($ixT -replace '</?header>', ''), '(?ms)^\s*<(\w+)\b[^>]*>.*?</\1>')) {
    $tag = $m.Groups[1].Value
    if ($tag -eq 'header' -or $gwT -match "<$tag[\s>]") { continue }
    $gwT = $gwT.Replace('</header>', "`t" + $m.Value.Trim() + "`r`n</header>"); $added++
}
if ($added -lt 1) { throw "ui_custom_msgs merge: nothing added (nv_tunnel expected)" }
[IO.File]::WriteAllText($cmGw, $gwT, [Text.Encoding]::GetEncoding(1251))

# 4u. context menus: GW calls ui_dyn_msg_box.context_menu(owner, pos, items, "context_list") with items as
#     {str_id=, func=} records (or str_id -> func); IX's takes (owner, pos, funcs, str_id...). Accept both.
$dm = Join-Path $core "scripts\ui_dyn_msg_box.script"
$t = [IO.File]::ReadAllText($dm, [Text.Encoding]::GetEncoding(1251))
$old = "function context_menu:FillList(action_list,...)`r`n`tself.list_box:RemoveAll()`r`n"
if (-not $t.Contains($old)) { $old = $old.Replace("`r`n", "`n") }
if (-not $t.Contains($old)) { throw "context_menu patch: anchor not found" }
$gw = $old + @"
	-- [GW IX] Global War's form: a list of {str_id=, func=} records, or str_id -> func
	if type(action_list) == "table" and (type(action_list[1]) == "table" or (action_list[1] == nil and next(action_list) and type(next(action_list)) == "string")) then
		self.choices = {}
		local n = 0
		if type(action_list[1]) == "table" then
			for _, it in ipairs(action_list) do n = n + 1; self:AddItemToList(n, it.str_id, it.func) end
		else
			for str_id, func in pairs(action_list) do n = n + 1; self:AddItemToList(n, str_id, func) end
		end
		return
	end
"@
[IO.File]::WriteAllText($dm, $t.Replace($old, $gw.Replace("`r`n", "`n")), [Text.Encoding]::GetEncoding(1251))

# 4t. player's wish: the actor takes 10x less damage (all four difficulties, every hit type)
$al = Join-Path $war "configs\creatures\actor.ltx"
$t = [IO.File]::ReadAllText($al, [Text.Encoding]::GetEncoding(1251))
$rx = [regex]'(?ms)^\[actor_immunities_gd_\w+\].*?(?=^\[)'
$n = 0
$t = $rx.Replace($t, { param($m)
    ([regex]'(?m)^(\w+_immunity\s*=\s*)([0-9.]+)').Replace($m.Value, { param($v)
        $script:n++; $v.Groups[1].Value + ([double]::Parse($v.Groups[2].Value, [Globalization.CultureInfo]::InvariantCulture) / 10).ToString([Globalization.CultureInfo]::InvariantCulture) + ' ; [GW IX] /10' }) })
if ($n -ne 36) { throw "actor damage patch: $n values changed, expected 36" }
[IO.File]::WriteAllText($al, $t, [Text.Encoding]::GetEncoding(1251))

# 4t2. player's difficulty levels: Novice takes what Stalker took so far (the /10 values above), Stalker +50%,
#      Veteran +100%, Master +150%, from every hit type. NPC accuracy against the actor no longer depends on the
#      difficulty (all at the old Stalker value), so the damage multiplier is the only difference.
$base = @{}
$ms = ([regex]'(?ms)^\[actor_immunities_gd_stalker\].*?(?=^\[)').Match($t).Value
foreach ($m in ([regex]'(?m)^(\w+_immunity)\s*=\s*([0-9.]+)').Matches($ms)) { $base[$m.Groups[1].Value] = [double]::Parse($m.Groups[2].Value, [Globalization.CultureInfo]::InvariantCulture) }
if ($base.Count -ne 9) { throw "difficulty patch: $($base.Count) stalker immunities, expected 9" }
$mult = @{ novice = 1.0; stalker = 1.5; veteran = 2.0; master = 2.5 }
$n = 0
$t = ([regex]'(?ms)^\[actor_immunities_gd_(\w+)\].*?(?=^\[)').Replace($t, { param($m)
    $k = $mult[$m.Groups[1].Value]
    ([regex]'(?m)^(\w+_immunity)(\s*=\s*)[0-9.]+[^\r\n]*').Replace($m.Value, { param($v)
        $script:n++
        $v.Groups[1].Value + $v.Groups[2].Value + ($base[$v.Groups[1].Value] * $k).ToString([Globalization.CultureInfo]::InvariantCulture) + " ; [GW IX] difficulty x$k of Stalker/10" }) })
if ($n -ne 36) { throw "difficulty patch: $n values changed, expected 36" }
$t = ([regex]'(?m)^(hit_probability_gd_\w+\s*=\s*)[0-9.]+').Replace($t, '${1}0.6')
[IO.File]::WriteAllText($al, $t, [Text.Encoding]::GetEncoding(1251))

# 4y. new-game loadout screen: no condition bars there (only in the inventory)
foreach ($x in @("ui_mm_faction_select.xml", "ui_mm_faction_select_16.xml")) {
    $xp = Join-Path $war "configs\ui\$x"
    if (Test-Path $xp) {
        $xt = [IO.File]::ReadAllText($xp, [Text.Encoding]::GetEncoding(1251))
        [IO.File]::WriteAllText($xp, $xt.Replace('condition_progress_bar="1"', 'condition_progress_bar="0"'), [Text.Encoding]::GetEncoding(1251))
    }
}

# 4z. "Everything from IX, only the war gameplay from GW": IX's own UI files win over GW's
#     (listed in ix_ui_files.txt, paths relative to IX gamedata; gamedata_coc overrides gamedata)
$ixUi = Join-Path $OutRoot "ixr_addons\12_ix_ui"
if (Test-Path $ixUi) { Remove-Item $ixUi -Recurse -Force }
New-Item -ItemType Directory -Force $ixUi | Out-Null
Set-Content -Path (Join-Path $ixUi "addon.init") -Encoding utf8 -Value "name: ix_ui"
$ixUiCount = 0
foreach ($rel in (Get-Content (Join-Path $PortDir "ix_ui_files.txt") | Where-Object { $_ -and -not $_.StartsWith('#') })) {
    foreach ($layer in @("gamedata", "gamedata_coc")) {
        Get-ChildItem (Join-Path $IxRoot "$layer\$(Split-Path $rel)") -Filter (Split-Path $rel -Leaf) -File -ErrorAction SilentlyContinue | ForEach-Object {
            $dst = Join-Path $ixUi (Join-Path (Split-Path $rel) $_.Name)
            New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
            Copy-Item $_.FullName $dst -Force; $ixUiCount++
        }
    }
}
Write-Host "ix_ui: $ixUiCount files"
python (Join-Path $PortDir "gen_ix_options.py") $ixUi
if ($LASTEXITCODE) { throw "gen_ix_options.py failed" }
# gen_actor_menu.py / gen_hud.py: replaced by gen_cop_ui.py (IX inventory and HUD with CoP textures)
python (Join-Path $PortDir "gen_news_icons.py") (Join-Path $GwRoot "gamedata") $ixUi
if ($LASTEXITCODE) { throw "gen_news_icons.py failed" }
$copBase = Join-Path $PortDir "cop_base"
if (Test-Path $copBase) {
    python (Join-Path $PortDir "gen_cop_ui.py") (Join-Path $IxRoot "gamedata") $copBase (Join-Path $OutRoot "ixr_addons\00_ixray_core") $ixUi
    if ($LASTEXITCODE) { throw "gen_cop_ui.py failed" }
} else { Write-Warning "cop_base missing: unpack CoP UI first (tools\xdb_unpack.py)" }

# 4b. GW per-item icons -> IX-Ray atlas params (generated once, delete the file to regenerate)
$iconPatch = Join-Path $PortDir "generated\mod_system_gw_icons.ltx"
if (-not (Test-Path $iconPatch)) { & (Join-Path $PortDir "gen_icon_patch.ps1") -GwData $gwData -Out $iconPatch }
Copy-Item $iconPatch (Join-Path $compat "configs\mod_system_gw_icons.ltx") -Force

# 4c. STCoP Weapon Pack in place of GW's weapons (out\gw_stcop is rebuilt when missing)
& (Join-Path $PortDir "assemble_stcop.ps1") -PortDir $PortDir -OutRoot $OutRoot

# 4d. Clean glass and thin frames of non-magnified sights (generated from STCoP's files into our own layer above it)
$sights = Join-Path $PortDir "out\gw_sights"
if (-not (Test-Path (Join-Path $sights "addon.init"))) { & python (Join-Path $PortDir "gen_gw_sights_assets.py") (Join-Path $OutRoot "ixr_addons\15_stcop_assets") $sights }
$sightsLayer = Join-Path $OutRoot "ixr_addons\25_gw_sights"
if (Test-Path $sightsLayer) { Remove-Item $sightsLayer -Recurse -Force }
Copy-Item $sights $sightsLayer -Recurse -Force
Write-Host "gw_sights copied"

# 4e. Weapon modules: items, icons, texts, traders
$modsLayer = Join-Path $OutRoot "ixr_addons\30_gw_mods"
python (Join-Path $PortDir "gen_gw_mods.py") (Join-Path $OutRoot "ixr_addons\20_gw_stcop") $modsLayer
if ($LASTEXITCODE) { throw "gen_gw_mods.py failed" }
python (Join-Path $PortDir "gen_gw_inventory.py") $ixUi $modsLayer
if ($LASTEXITCODE) { throw "gen_gw_inventory.py failed" }

# 4e1. Factions that aren't from S.T.A.L.K.E.R. leave the war, two get the names and patches of the Ward and the Spark; no bolts
python (Join-Path $PortDir "gen_gw_factions.py") (Join-Path $OutRoot "ixr_addons")
if ($LASTEXITCODE) { throw "gen_gw_factions.py failed" }

# 4f. One look for the whole interface: repaints the atlases of all layers above into the last one
$uiLayer = Join-Path $OutRoot "ixr_addons\40_gw_ui"
python (Join-Path $PortDir "gen_gw_ui.py") (Join-Path $OutRoot "ixr_addons") (Join-Path $OutRoot "gamedata") $uiLayer
if ($LASTEXITCODE) { throw "gen_gw_ui.py failed" }
# the pictures of the levels for the loading screen, made once
$loading = Join-Path $PortDir "out\gw_loading"
if (-not (Test-Path (Join-Path $loading "textures\intro"))) {
    python (Join-Path $PortDir "gen_gw_loading.py") (Join-Path $OutRoot "gamedata") $loading
    if ($LASTEXITCODE) { throw "gen_gw_loading.py failed" }
}
robocopy (Join-Path $loading "textures\intro") (Join-Path $uiLayer "textures\intro") /E /NFL /NDL /NJH /NJS | Out-Null

# 4g. Every base gets a trader, a mechanic, a medic and a guide (gw_base_staff.script), old saves too
$staffLayer = Join-Path $OutRoot "ixr_addons\45_gw_base_staff"
if (Test-Path $staffLayer) { Remove-Item $staffLayer -Recurse -Force }
Copy-Item (Join-Path $PortDir "gw_base_staff") $staffLayer -Recurse -Force
Write-Host "gw_base_staff copied"

# 4h. graphics mods made for Anomaly/GAMMA: layers 50-52, 58 (gen_gw_gamma.py) 53-57 (gen_gw_gamma_textures.py) and 60 (gen_gw_gamma_weather.py)
if ($GammaMods) {
    python (Join-Path $PortDir "gen_gw_gamma.py") $GammaMods (Join-Path $OutRoot "ixr_addons") (Join-Path $gd "particles.xr")
    if ($LASTEXITCODE) { throw "gen_gw_gamma.py failed" }
    python (Join-Path $PortDir "gen_gw_gamma_textures.py") $GammaMods $OutRoot
    if ($LASTEXITCODE) { throw "gen_gw_gamma_textures.py failed" }
    python (Join-Path $PortDir "gen_gw_gamma_weather.py") $GammaMods (Join-Path $OutRoot "ixr_addons")
    if ($LASTEXITCODE) { throw "gen_gw_gamma_weather.py failed" }
}

# 5. engine binaries
if ($IxBin -and (Test-Path $IxBin)) {
    robocopy $IxBin (Join-Path $OutRoot "bin") /MIR /XF *.ilk /NFL /NDL /NJH /NJS | Out-Null
    Write-Host "bin synced from $IxBin"
}
Write-Host "Done: $OutRoot"
