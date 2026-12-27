# Assembles "Global War IX": IX-Ray engine + Global War content.
# Original GW install is NOT modified: its gamedata is mounted read-only via junction,
# IX-Ray files and our fixes are layered on top as ixr_addons.
#
# Usage: powershell -ExecutionPolicy Bypass -File assemble.ps1 [-IxBin <path to built bin>]
param(
    [string]$GwRoot  = "D:\Games\Global War",
    [string]$IxRoot  = "D:\Games\ixray-1.6-stcop",
    [string]$OutRoot = "D:\Games\Global War IX",
    [string]$IxBin   = ""
)
$ErrorActionPreference = "Stop"
$PortDir = Join-Path $GwRoot "_ixray_port"

New-Item -ItemType Directory -Force $OutRoot | Out-Null

# 1. gamedata: junctions to GW's folders, except configs which is copied.
#    GW scripts write into configs (axr_options.ltx, alife.ltx, faction editor's
#    misc\simulations\default_custom.ltx...): those writes must stay in this overlay.
$gd = Join-Path $OutRoot "gamedata"
$gwGd = Join-Path $GwRoot "gamedata"
$gdItem = Get-Item $gd -ErrorAction SilentlyContinue
if ($gdItem -and $gdItem.LinkType -eq "Junction") {
    cmd /c rmdir "$gd" | Out-Null      # removes only the link, never the target
}
New-Item -ItemType Directory -Force $gd | Out-Null
foreach ($dir in Get-ChildItem $gwGd -Directory) {
    $dst = Join-Path $gd $dir.Name
    if ($dir.Name -eq "configs") { continue }
    if (-not (Test-Path $dst)) { New-Item -ItemType Junction -Path $dst -Target $dir.FullName | Out-Null }
}
Get-ChildItem $gwGd -File | ForEach-Object { Copy-Item $_.FullName (Join-Path $gd $_.Name) -Force }
# /XO: files the game rewrote here are newer than GW's and are kept
robocopy (Join-Path $gwGd "configs") (Join-Path $gd "configs") /E /XO /NFL /NDL /NJH /NJS | Out-Null

# 2. fsgame.ltx + .xrignore
Copy-Item (Join-Path $PortDir "fsgame.ltx") (Join-Path $OutRoot "fsgame.ltx") -Force
Copy-Item (Join-Path $PortDir ".xrignore")  (Join-Path $OutRoot ".xrignore")  -Force

# 3. IX-Ray core layer: only files GW does not have, plus all IX shaders
$core = Join-Path $OutRoot "ixr_addons\00_ixray_core"
if (Test-Path $core) { Remove-Item $core -Recurse -Force }
New-Item -ItemType Directory -Force $core | Out-Null
Set-Content -Path (Join-Path $core "addon.init") -Encoding utf8 -Value "name: ixray_core"

$gwData = Join-Path $GwRoot "gamedata"
# Explicit allow-list for IX-only configs/scripts (CoP scenario stuff and MP UI are left out on purpose)
$allow = @(
    '^shaders\\',
    '^scripts\\ixray_system\\', '^scripts\\ixr_framework\\', '^scripts\\___ixr_engine_callbacks\.script$',
    '^scripts\\__ixr_override_.*\.script$', '^scripts\\__storage_mod_version\.script$',
    '^scripts\\ixray_global\.script$', '^scripts\\ixray_options_coc\.script$', '^scripts\\ixr_weather_options\.script$',
    '^scripts\\lua_extensions\.script$', '^scripts\\luaxml\.script$',
    '^configs\\engine_external\.ltx$', '^configs\\game_global\.ltx$',
    '^configs\\mod_system_ixray\.ltx$', '^configs\\mod_script_ixray\.ltx$',
    '^configs\\ixray_settings\\', '^configs\\volume_system\.ltx$',
    '^configs\\environment\\mod_environment_ixray\.ltx$',
    '^configs\\misc\\world_space_ui_elements\.ltx$',
    '^configs\\animations\\collections\\',
    '^configs\\ui\\backend\\', '^configs\\ui\\ui_ixr_options\.xml$', '^configs\\ui\\radial_menu\.xml$',
    '^configs\\ui\\compass_bar\.xml$', '^configs\\ui\\hud_group_catalog\.xml$', '^configs\\ui\\billboards\.xml$',
    '^configs\\ui\\custom_drop_amount(_16)?\.xml$', '^configs\\ui\\ui_mm_loading_screen(_16)?\.xml$',
    # single-player UI windows IX-Ray adds and GW doesn't ship
    '^configs\\ui\\(pda_spot|car_panel|encyclopedia|encyclopedia_item|pda_contacts_new|stalkers_ranking|ui_mm_opt_controller_layout)(_16)?\.xml$',
    '^configs\\ui\\(heli_progress|strelok_progress|ui_game_over|ui_numpad_wnd_16)\.xml$',
    '^configs\\ui\\textures_descr\\(ui_mm_loading_screen|ui_ixray_ex|ui_weapon_wheel|ui_radial_menu|ui_custom_drop_amount|ui_add_indicators|ui_icon_equipment)\.xml$',
    '^configs\\text\\(rus|eng)\\(ixr_global_options|mod_ui_st_other_ixray|ui_st_ixray|st_weather_options|ui_st_hud_caliber|ui_st_inventory_sort|ui_st_coc_new|st_mm_ixray_options_template)\.xml$',
    '^textures\\', '^fonts\\', '^anims\\', '^sounds\\'
)
# stale duplicates in gamedata_coc (same namespace as the system_components / ixray_options versions)
$deny = @('^scripts\\ixr_framework\\ixr_callback_binder\.script$', '^scripts\\ixr_framework\\ixr_npc_info\.script$', '^scripts\\ixr_framework\\global_options\\')
$copied = 0
foreach ($layer in @("gamedata", "gamedata_coc")) {   # coc layer overrides base
    $src = Join-Path $IxRoot $layer
    Get-ChildItem $src -Recurse -File | ForEach-Object {
        $rel = $_.FullName.Substring($src.Length + 1)
        if (-not ($allow | Where-Object { $rel -match $_ })) { return }
        if ($deny | Where-Object { $rel -match $_ }) { return }
        # shaders always from IX-Ray; everything else only if GW doesn't ship it
        if ($rel -notmatch '^shaders\\' -and (Test-Path (Join-Path $gwData $rel))) { return }
        $dst = Join-Path $core $rel
        New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
        Copy-Item $_.FullName $dst -Force
        $copied++
    }
}
Write-Host "ixray_core: $copied files"

# 3b. IX-Ray DLTX patches (mod_*_ixray.ltx) are written for CoP data: their ![section]
#     overrides would rewrite GW items with CoP values, and plain [section]s collide with
#     sections GW already has. Keep only brand-new sections that GW doesn't define.
$gwSections = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
Get-ChildItem (Join-Path $gwData "configs") -Recurse -Filter *.ltx | ForEach-Object {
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

# 4a. IX calls actor_menu.prop_box_* on right click in the inventory, GW's actor_menu.script
# replaces IX's and has no such functions (fatal) -> point the callbacks at the compat script
$gg = Join-Path $OutRoot "ixr_addons\00_ixray_core\configs\game_global.ltx"
if (Test-Path $gg) {
    (Get-Content $gg -Raw) -replace 'actor_menu\.prop_box_', 'gw_ixray_compat.prop_box_' | Set-Content $gg -Encoding ascii -NoNewline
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

# 5. engine binaries
if ($IxBin -and (Test-Path $IxBin)) {
    robocopy $IxBin (Join-Path $OutRoot "bin") /MIR /XF *.ilk /NFL /NDL /NJH /NJS | Out-Null
    Write-Host "bin synced from $IxBin"
}
Write-Host "Done: $OutRoot"
