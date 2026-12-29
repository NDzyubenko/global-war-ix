# Правки в IX-Ray (`D:\Games\ixray-1.6-stcop`) для Global War

Все места помечены комментарием `[GW compat]`. Сборка: `cmake --preset Engine-x64-Windows -DIXRAY_LDEBUG=ON`,
конфиг RelWithDebInfo (`_ixray_port\build_and_test.ps1`). `IXRAY_LDEBUG` на время порта: без него luabind
не проверяет сигнатуры и любое несовпадение API превращается в безликий «C++ exception».

## Скриптовые API, которых не было

| Файл | Что |
| --- | --- |
| `src/xrGame/id_generator.h`, `src/xrGame/xrServer.h` | `free_id_count()`, `GetFreeIDCount()` |
| `src/xrGame/alife_simulator_script.cpp` | `alife():has_enough_ids(n)`, `alife():get_available_count()`; глобальные `get_path_separator`, `get_platform`, `is_enough_address_space_available`, `reload_faction_editor_config`, `IsMoveState` |
| `src/xrGame/map_location.h` | `CMapLocation::ForEachSpot()` |
| `src/xrGame/level_script.cpp` | `level.map_set_object_spot`, `map_change_spot_texture/_texture_rect/_size/_color`; `relation_registry.community_default_relation`, `reset_relations_to_default`; `game.apply_string_tokens`, `game.register_string_token`; `level.add_call` без уровня не падает |
| `src/xrGame/character_community.h/.cpp` | `default_relation()`, `reset_relations()` |
| `src/xrEngine/string_table.h/.cpp` | `ApplyStringTokens`, токены `@key@` (`RegisterStringToken`) подставляются в `translate()` |
| `src/xrGame/script_game_object_gw_compat.cpp` (новый) | `best_danger_snapshot`, `is_npc_indoors`, `burer_get_force_anti_aim`, `get_luminocity_hemi`, `set_money`, `set/get_outfit_faction`, `set_use_callback` + глобальные функции выше |
| `src/xrGame/script_game_object_script3.cpp` | регистрация методов game_object |
| `src/xrGame/console_registrator_script.cpp` | `get_console():register_integer/register_float` |
| `src/xrGame/console_commands.cpp` | cvars, которые читают скрипты GW: `npc_perf_*` (13 шт.), `g_outfit_faction`, `g_enhancend_anims`, `g_inv_cell_size`, `wpn_quick_unload_*`, `ui_text_scale`, `snd_targets` |
| `src/xrGame/ui/UIScriptSectionList.h/.cpp` (новые) | список предметов по секциям/ключам `wpn|addon|addon` для `xml:InitDragDropListEx` (лоадаут новой игры, редактор фракций) |
| `src/xrGame/ui/UIDragDropListEx.cpp` | `SetItem` не падает на ячейках без inventory item |
| `src/xrGame/ScriptXMLInit.h/.cpp` | `xml:InitDragDropListEx`, классы `CUIDragDropListEx` и `CUIDragDropItem` (`prop`) |
| `src/xrGame/Weapons/Script/WeaponScript.cpp` | `CBolt` (S_BOLT) и алиас `CWeaponSSRS` для class_registrator GW |
| `src/xrScripts/exports/fs_registrator_script.cpp` | `file_list_open_ex(path, flags)` без маски |
| `src/xrScripts/exports/script_fvector_script.cpp` | `vector2:set(x)` |
| `src/xrUI/Widgets/UIEditBox_script.cpp`, `ScriptXMLInit.cpp` | `xml:InitMultiLineEdit` (пока однострочный editbox), `SetTextFromLtxLine`/`GetTextAsLtxLine` |
| `script_game_object_gw_compat.cpp` | `set_character_name`, `rank_as_text`, `is_builded_path_failed` |
| `src/xrServerEntities/xrServer_Objects_ALife_Monsters_script.cpp` | `se_obj:set_community(name)` |
| `level_script.cpp`, `string_table.*` | `game.replace_translate_string(id, text)` |

## Поведение движка

| Файл | Что |
| --- | --- |
| `src/xrCore/EngineExternal.cpp` | `engine_external.ltx` читается до монтирования аддонов → берётся копия рядом с fsgame.ltx |
| `src/xrEngine/string_table.cpp` | запись без `<text>` пропускается с предупреждением (было: падение в ParseLine) |
| `src/xrScripts/script_storage.cpp` | пустой .script (0 байт) не ломает заголовок неймспейса (буфер на 1 байт короче) |
| `src/xrScripts/lua_ext.cpp` | `require("lua_extensions")` как в OpenXRay; `require("scripts.a.b")` ищет `gamedata\scripts\a\b.script` |
| `src/xrGame/GamePersistent.h/.cpp`, `script_particles.cpp`, `ParticlesObject.cpp` | `particles_object()` на уровне файла скрипта (до GamePersistent) откладывается, а не падает |
| `src/xrGame/GamePersistent.cpp` | вызов `gw_ixray_compat.init` после `ixr_framework.init` |
| `src/xrPlay/Application.cpp` | запуск без `-r2/-r4` и без годного `renderer` в user.ltx → R4, а не R1 |
| `src/xrEngine/xr_ioc_cmd.cpp` | `rs_fullscreen` есть во всех сборках, не только MASTER_GOLD (меню GW) |
| `src/xrRHI/D3D11/Device.cpp` | `DXGI_MWA_NO_ALT_ENTER`: Alt+Enter от DXGI больше не замораживает картинку |
| `src/xrCore/LocatorAPI.cpp` | `.xrignore` читается после поиска `fsgame.ltx` (раньше — из текущей папки, и запуск из `bin\` падал) |
| `src/xrEngine/string_table.cpp` | `ParseLine(nullptr)` не падает |
| `src/xrGame/ini_table_loader.h` | нет `[communities_relations]` → таблица отношений читается, как в движке GW, из `creatures\relations\<группировка>.ltx` (`actor_X` берёт строки `X`), остальное нули |
| `src/xrEngine/EngineApp.cpp` | уровень без `level.ltx` (GW `fake_start`) тоже считается уровнем |
| `src/xrGame/level_graph.cpp` | понятный assert вместо null-deref, если нет `level.ai` |
| `src/Layers/xrRender/SkeletonAnimated.cpp` | отсутствующий omf — предупреждение, не краш (модели GW ссылаются на несуществующие) |
| `src/xrEngine/SkeletonMotions.cpp` | omf, собранный под скелет с меньшим числом костей: читаются только его треки, лишние кости модели в bind pose |
| `src/Layers/xrRenderDX10/dx11Texture.cpp` | BC-текстура с размером не кратным 4 (лоадскрины GW 839x421) грузится распакованной |
| `src/Layers/xrRender/dxUIRender.cpp` | UI не падает на незагруженной текстуре |
| `src/xrEngine/ImGuiManager.cpp` | панель разработчика IX (полоска File/View/Game) скрыта у игрока: Ctrl+Alt или `-dev_panel` |
| `cmake/modules/LuaBind.cmake` + `LuaBindGWPatch.cmake` | патч luabind: Lua-число → `u32` через `long long` (`GetARGB(255,…)` отрицательное, MSVC насыщал в 0 → чёрные значки) |
| `src/xrGame/level_script.cpp` | `map_change_spot_color` берёт число как double; `map_change_spot_texture` ищет путь и в `textures\ui\` (GW срезает `ui\` у иконок смартов), ставит прямоугольник на весь файл и не подменяет иконку заглушкой `ed_not_existing_texture` (тёмные квадраты на карте) |
| `src/Layers/xrRender/SkeletonCustom.cpp` | нет LOD-модели (STCoP ссылается на `*_lod.ogf` из архивов оригинального ЗП) → предупреждение, модель без LOD |
| `src/xrGame/ui/UIMapWnd.cpp`, `UIPdaWnd.cpp` | `DrawHint` карты ПДА не падает, если окно/подсказка не создано |
| `gamedata*/shaders/d3d11/models_reflex_lens.ps.hlsl` | баг IX-Ray: не объявлен `L_dynamic_props` |

## Контент (не движок): `_ixray_port\`
- `assemble.ps1` — собирает `D:\Games\Global War IX`; `mod_*_ixray.ltx` IX-Ray фильтруются: CoP-оверрайды предметов (`![bread]`, `![wpn_pm]`…) выкинуты, остаются только новые секции, которых нет в GW.
- `gen_icon_patch.ps1` — GW рисует иконки отдельными dds (`inv_icon`), IX-Ray — ячейками атласа. Генерируется DLTX: `icons_texture = ui\<inv_icon>`, `inv_grid_x/y = 0`, `inv_scale` по реальному размеру dds (1297 секций).
- `gamedata` оверлея: junction-ы на папки GW, кроме `configs` — это копия, потому что скрипты GW пишут туда настройки (`axr_options.ltx`, файлы редактора фракций).
- `stcop\build_stcop.py` + `assemble_stcop.ps1` — STCoP Weapon Pack 3.8 вместо оружия GW: секции оружия/прицелов/глушителей/подствольников GW становятся алиасами `[gw]:stcop` (правила в `stcop\mapping.py`), патроны остаются от GW, комбинации `ствол|прицел` в `misc\armament` → STCoP-варианты с прицелом. Отчёт: `out\report.txt`.
- `ix_ui_files.txt` → слой `ixr_addons\12_ix_ui`: UI-файлы IX, которые заменяют GW-шные (сейчас меню настроек целиком). `gen_ix_options.py` кладёт туда же настройки войны GW (`gw_war_options.script`, только вкладки «Игра», «Мутанты», «Захват», «Интерфейс», «A-life», «Погода», «События», «Ночь») и кнопку «Global War» в настройках IX. Инвентарь пока GW-шный: XML инвентаря IX рассчитан на текстуры оригинального ЗП, а у GW свои атласы.
- Тексты: движок грузит `text\<язык>\*.xml`, кроме `mod_*.xml` (это XML-патчи `mod_<файл>_*.xml`), поэтому тексты STCoP лежат как `stcop_*.xml`.
- `gw_ixray_compat\` — аддон: Lua-замены движковых вещей GW (`sections_registry`, `SYS_GetParam`, `EUiMapModifier`…), отключение автолоадера IX-Ray (GW вызывает `on_game_start` сам через axr_main), `![texture_desc]`.

## Тест
`xrEngine.exe -r4 -autotest -autotest_cmd run_string gw_ixray_compat.autotest_new_game()` — новая игра через настоящий экран выбора фракции GW с дефолтами (сталкеры, Бар), кадры на уровне.

## Ещё не сделано
- Иконки аддонов на оружии в инвентаре (offset-ы прицелов/глушителей) под `inv_icon` не проверены.
- Остальные `Unknown command` из user.ltx GW: `r__fakescope`, `ssfx_*`.
- Меню «Оптимизации» GW (`ui_mm_opt_optimizations`) крутит ~70 движковых `npc_perf_*`, которых в IX-Ray нет → прятать.
- `ssfx_*`, `r__fakescope`, `ai_aim_*` — опции меню, прятать.

- `xrEngine/xr_ioc_cmd.cpp`: `rs_fullscreen` на Windows теперь включает полноэкранное окно без рамки IX (`g_BorderlessWindow`). Эксклюзивный полноэкранный режим (SDL fullscreen + DXGI swapchain Windowed=false) у пользователя ничего не показывал: окно с фокусом, а на экране рабочий стол.
- `xrEngine/EngineApp.cpp`: этапы загрузки уровня пишутся в лог со временем (`[load N ms]`, `* [load] phase time`).
- `xrEngine/Autotest.cpp`: автотест выключает полноэкранное окно без рамки (скрытое окно без рамки не имеет размера, рендер-таргеты нулевые).
- Без правок движка: `gw_ixray_compat/configs/prefetch/prefetch_single.ltx` пустой. Предзагрузка GW (~500 стволов и ~4300 моделей) занимала 46 с из 74 с загрузки, без неё 6 с.
- `gen_actor_menu.py`: слоты экипировки из разметки GW (`dragdrop_*`) переводятся в формат IX `<inventory_slot_wnd><slot>`.
- `UILines.cpp`: незнакомое имя цвета `%c[name]` в тексте пишется в лог и оставляет текущий цвет, а не роняет игру. Цвета `d_*`, `ui_gray_1/2` из текстов GW добавлены в `gw_ixray_compat/configs/ui/color_defs.xml`.
- `gen_news_icons.py`: иконки `ui_icon_news_<группировка>` (их ищут скрипты GW, но в его textures_descr их нет) = эмблема группировки из faction_editor_config.
- `stcop/build_stcop.py` rewrite_addon_refs: в misc и plugins обвесы GW заменены на секции STCoP, обвесы без аналога убраны.
- HUD IX (maingame.xml) не берём: атлас ui_actor_hint_wnd у GW перерисован, и с ним разметка IX ломается. Без текстур оригинального ЗП не взять.
- `gen_hud.py`: свой худ здоровья/выносливости/брони (атлас `textures/ui/hud/gw_ix_hud.dds` рисуется скриптом, `maingame_16.xml` GW с заменёнными back/progress_bar_*; броня через `progress_bar_armor`, `fltPlayerArmor`).
- `xrScripts/script_callback_ex.h`, `script_storage.cpp`: ошибка Lua в колбэке движка пишет в лог текст и traceback и больше не фатальна (на движке GW так и было).
- `xrGame/script_game_object_script3.cpp`: перегрузка `give_game_news(caption, news, icon, faction, delay, show_time)` из движка GW (её зовёт `utils.news_faction`; без неё падала новость о захвате, и полоска захвата не показывалась).
- `xrGame/alife_storage_manager.cpp`: при загрузке сохранения сбрасывается `g_start_game_vertex_id` (стартовая точка новой игры из `set_start_position_from_smart` переносила игрока на базу после загрузки).
- `xrUI/Widgets/UILines.cpp`: текст не в UTF-8 (cp1251 из скриптов GW, в т.ч. склеенный с UTF-8) перекодируется побайтно.
- `xrGame/Artefact.cpp`: нет кости для партиклов артефакта -> партиклы на объекте вместо assert (cev_plastin_*).
- `gen_cop_ui.py` + `tools/xdb_unpack.py`: инвентарь и худ IX (gamedata_coc) на оригинальных текстурах ЗП, распакованных в `cop_base` из установленной ЗП; текстуры лежат в `textures/ui/ixcop`, id с префиксом `ixc_`, чтобы не конфликтовать с текстурами GW.

## Detector in hands (GW hand animations)
- assemble.ps1 appends `globalwar_weapons\wpn_hand_animations\barry_devices_hud_hands` (only this file: the rest of that folder has weapon omfs whose bones the hands lack, fatal "bone body is missing") to PlayerHudOmfAdditional in both engine_external.ltx copies (the one in 00_ixray_core\configs wins). GW's detector hand motions (barry_echo_*_hands) live there.
- xrGame/HudItem.cpp, ePrepareDetector: if the prepare motion is missing, finish the state at once; on its end, bring the device up if the "Left" motion mark didn't (GW motions have no marks).
- xrGame/CustomDevice.cpp, eShowing: if the show motion is missing, finish showing at once instead of staying stuck invisible.

## Edit boxes typing
- xrUI/UIXmlInit.cpp InitCustomEdit: the `utf8` attribute defaults to 1 for plain text boxes (not file_name_mode/num_only/read_only), max 64 chars. IX delivers typed characters only to utf8 edit boxes; GW's xml has no utf8 attribute, so the nickname box took no letters and Backspace cut Cyrillic letters in half.

## Artefact particles on missing bones
- xrGame/ParticlesPlayer.cpp GetBonePos: a bone id the model lacks (BI_NONE or out of range, GW artefacts list such particles_bones) uses the object origin instead of reading past the bone array (access violation on spawn, e.g. near traders).

## Item uses getters without error spam (xrGame/script_game_object3.cpp)
CoC's death_manager/itms_manager ask every item for `get_max_uses()` / `get_remaining_uses()`;
IX logged "cannot be cast to CEatableItem" for each non-eatable one (900+ lines per hour of play).
The getters now return 0 silently, like CoC's engine. The setters still log.

## DLSS wrapper destructor (xrRenderPC_R4/OverlayAPI/DLSSWrapper.cpp)
`g_DLSSWrapper` is a static object; its destructor called NGX at process exit, after the driver
had unloaded NGX, and crashed (seen when the game is closed with its console). CRender::destroy()
already releases DLSS on a normal shutdown, so the destructor does nothing now.

## Textures without hitches during play (xrRenderDX10/dx11Texture.cpp, xrRender/SH_Texture.cpp, xrGame/Level.cpp, xrEngine/IGame_Persistent.*)
NPC weapons are spawned when the NPC comes online, and their 4K STCoP textures (BC7, ~22 MB each)
were loaded on the main thread: 0.1-0.2 s per texture, up to 0.85 s per weapon.
- `CTexture::Load` during play (no load screen) for a .dds of 1 MB or more: the texture gets a
  placeholder (4x4 gray, or ed_dummy_bump / ed_dummy_bump#) and is queued; a worker thread runs
  `CRender::texture_load` (already thread-safe, level load runs it in parallel), `GWAsyncApply()`
  in `CRender::OnFrame` swaps the real surface in. Console: `r__gw_async_textures on|off`.
- `CLevel::OnFrame` every 4 s names the visuals of alife objects within 350 m (`GW_PrefetchVisual`);
  the same worker reads their .ogf (OGF_TEXTURE, OGF_CHILDREN) and loads their textures ahead,
  up to 1.5 GB not yet used; `texture_load` hands those over at once. Dropped on level unload.
- `~ [stream] model|texture <name> N ms frame F` in the log: anything that still loads during play for 2 ms or more.
- Async textures skip `ui\`, `intro\`, `map\`, `wm\`, `pda\`: the load screen picture went through it and showed gray.
- `CUISectionCellItem::Update` (xrGame/ui/UIScriptSectionList.cpp): no condition bar on section cells (new-game loadout).

## Dialogs: a missing script function is skipped, not a crash (xrGame/PhraseScript.cpp, PhraseDialog.cpp/.h, PhraseDialogManager.cpp)
GW's dialog xml names ~36 functions that exist nowhere (empty dialogs_pripyat, transmutation, ...). IX's THROW3 is
a no-op in release, so the empty functor was called and crashed. Now: precondition -> false, action -> skipped,
script text -> the plain phrase text, init_func -> dialog without phrases, which is never offered.
`tools/check_dialog_funcs.py <build>` lists such references.

## Async textures: every job is released at level unload (Layers/xrRenderDX10/dx11Texture.cpp, GWPrefetchClear)
A job the worker was still loading kept its ref_texture past level_Unload and dropped the CTexture during a later
load (crash in r_dx10Texture -> resptr_base<CTexture>::_dec while the PDA map shader was created). Now the queue is
cleared, the worker is waited for, finished results released, and textures still showing a placeholder reload
synchronously (GWForceSync) before the level's resources go.

## Inventory: slot drop with a stale cell in the slot list (xrGame/ui/UIActorMenuBase_events.cpp ToSlot, UIDragDropListEx HasRoomFor)
When the slot's UI list still held a cell the inventory no longer had in that slot, SetItem asserted "there are no
free room to place item". Leftover cells now go to the bag first; if there is still no room the move is cancelled.

## Sounds: an ogg that can't be decoded no longer throws (xrSound/SoundRender_Source_loader.cpp)
R_ASSERT3(ovi) threw inside an NPC's script net_spawn (add_sound) and left the NPC half spawned (idle, not
shooting, map spots kept after death) plus hundreds of cascading Lua errors. LoadWave now returns false; load()
retries once, then falls back to $no_sound.

## PDA map hints, ranking rows, script save data name (2026-12-18)
- `ui/UIMapWnd.cpp` ShowHintSpot: hints are suppressed only while the map really moves (zoom state not idle
  AND before m_zoom_end_moving_time). Throttled `[GW compat] map ... hint spot` diagnostic Msg.
- `ui/UIRankingsCoC.cpp/.h`: rows re-read their script data every 500 ms (only via RefreshFromOwner from CUIRankingWnd, never from the list's child loop, which crashed) instead of freezing once shown,
  so dead stalkers/leaders leave the ranking.
- `alife_storage_manager.cpp`: the name given to `CALifeStorageManager_before_save`/`_load` (GW's .scoc)
  is UTF-8 on both sides (quick/auto saves used cp1251 on save, UTF-8 on load, so GW script state was lost
  on loading them); on load falls back to a .scoc under the old cp1251 name.

## Log limits, Lua GC step, territory economy (2026-12-19)

- `src/xrCore/GWLogLimit.h`: `GWLogAllow(counter, category, limit)` prints the first `limit` messages of a
  category, then one "more '<category>' messages are hidden" line. `-gw_verbose` on the command line prints all.
  Used for: detail bump / bumpmap not found (uber_deffer.cpp, TextureDescrManager.cpp), THM chunk fixed
  (ETextureParams.cpp), unaligned compressed texture (dx11Texture.cpp), duplicate string ids (string_table.cpp),
  "SV: can't find children" (xrServer.cpp). Texture stream timing (GWStreamLog.h): threshold 8 ms, limit 40.
- `xrGame/Level.cpp`, `console_commands.cpp`: `lua_gcstep 0` now means no forced per-frame GC step.
  Measured on a late-game save: about 45 Lua GC cycles a minute, long frames (25–110 ms) mostly on GC frames;
  lua_gcstep 0/1/10 and setpause 110/300/400 made no real difference. The heap churn comes from the GW scripts.
- Scripts (gw_ixray_compat): `alife_storage_manager.script` (.scoc verify, .tmp + .bak, backup load),
  `ui_load_dialog.script` (deletes .scoc/.bak/.tmp with the save), `gw_territory_economy.script` +
  `configs/misc/gw_territory_economy.ltx` (income, supplies, recruits). `[wpn_m1000]:wpn_colt1911` alias for a
  GW character_desc reference to an undefined weapon.
- 3D scopes: no STCoP mesh uses the `models\lense_scope` shader, so `allow_3d_scope` cannot be enabled without new scope models.

## Quickload in place (2026-12-19)
- `xrUI/Widgets/UIDialogHolder.*`: `ForgetAllDialogsToRender()`; `xrGame/GamePersistent.cpp` eQuickLoad calls it after
  HideShownDialogs. Loading a save of the current level restarts the script engine in place; script HUD windows
  added with AddDialogToRender were freed with the old Lua state while the game thread still updated them
  (AV in CUIWindow::Update via CDialogHolder::OnFrame). Scripts re-add their HUD after load.

## Script binder failures are logged (2026-12-19)
- `xrGame/script_binder.cpp`: a binder update that throws is still removed (keeping it corrupted the Lua state),
  but the log now says so, with the Lua error text or, for a native fault, the SEH code and the call stack as
  module+offset. Found this way: the territory economy stored a CTime in the save data; after load marshal gave
  back a broken object, `xrTime::diffSec` on it faulted in the first actor update, and the engine dropped the actor
  binder for the whole session (no war simulation, faction stats, economy or PDA updates). The economy now stores
  `game.time()` numbers; `gw_ixray_compat` also runs the actor binder update under xpcall so Lua errors stay logged
  and do not stop it.

## Artefact wear follows GW's option (2026-12-19)
- `xrGame/Actor.cpp`: `CActor::UpdateConditionArtefacts` and `HitArtefactsCondition` (IX-Ray's built-in belt
  wear, ungated) run only when the new cvar `g_artefact_degradation` is 1 (`console_commands.cpp`).
- `gw_ixray_compat/scripts/artefact_degradation.script`: follows GW's `mm_options enable_art_degrade` (default off)
  instead of the IX registry option, sets the cvar on start and on option toggles, and once per save restores
  artefacts the engine had worn out.

## Camp animpoints with GW states (2026-12-19)
- `gw_ixray_compat/scripts/xr_animpoint.script` (IX copy): adds GW's `trans_0`/`trans_1` camp states
  (monolith / deathsquadron camps from GW's sr_camp) and falls back to idle for an unknown or missing state
  (was "xr_animpoint:348 attempt to index a nil value" spam).

## Bought attack squads appear at the target (2026-12-19)
- `gw_ixray_compat/scripts/sim_smart.script` (GW copy): `spawn_attack` creates the squad at the chosen point
  (`create_squad(target, faction, target, ...)`) instead of the trader's smart; news text `st_gw_buy_attack_squad_here`.

## Faction leader name, leading another faction after the war (2026-12-20)
- `gw_ixray_compat/scripts/gw_faction_switch.script` (new): the leader shown for the actor's own faction is the actor
  when it holds `actor_leader_<faction>`; on load drops leader records with no faction, converts a cp1251 actor
  name to UTF-8 and replaces a damaged start-mode record (`actor_binder.sector`) with "default".
  After the war (no other faction owns a point) `lead_faction(f)` switches the actor to `f`, gives `f` its start
  points from `misc\simulations\<sector>.ltx` with fresh squads (no NPC leader) and makes the old faction hostile.
- `ui_pda_factions_tab.script`: after the war lists every faction that can be led and shows a "Lead" button with a
  confirmation in place of the relation controls.

## New war mechanics (scripts only)

- **Hegemony** (`gw_hegemony.script`, a check on the new game screen; games started before it keep Hegemony on): when the actor or a fighter of the actor's faction kills another faction's leader, all its points and squads on every level go to the actor's faction. Other deaths keep the faction's own leader event.
- **Orders** (`gw_orders.script`): right click on an own point on the PDA map gives "defend" (its squads stay and return) or "attack" (all squads but one go to the nearest enemy point; on a cleared level, the nearest one in the Zone). Base staff squads (traders, mechanics, medics, guides) are never moved.
- **Counterattacks** (`gw_counterattack.script`): 2-6 game hours after the actor's faction takes a point, the former owner sends up to 2 squads from its points on that level.
- **Leader tasks** (`gw_war_tasks.script`): PDA tasks to capture or hold a point, or kill an enemy leader; reward is money and fresh squads.
- **Last stand** (`gw_last_stand.script`, a check on the new game screen; off in older games): 12 game hours after the war is won, 5 waves of Monolith and zombie squads land on the actor's points; clearing them pays a reward.
- Settings for the last four: `configs\misc\gw_war_plus.ltx`. Their state is kept in the .scoc and read on the actor's first update (load_state fires before scripts register).

- The two new game checks live in the compat copies of `ui_mm_faction_select.script` and `ui_mm_faction_select(_16).xml`; the choice is stored in the .scoc as `gw_mode_hegemony` / `gw_mode_last_stand`.

## Corpse loot and Call of Chernobyl repair kits

- `gw_corpse_loot.script` + `configs\misc\gw_corpse_loot.ltx`: on the first search of a corpse, ammo for its main gun and 1-3 items from a weighted pool (food, medicine, PDAs, CoC repair kits and materials, cash notes). GW's death tables give 0 of nearly everything.
- `gw_repair_kits.script`: using a CoC kit (repair_type weapon/outfit in toolkits.ltx) repairs the most worn eligible weapon (pistol/rifle slot) or suit/helmet by repair_add_condition, within repair_min/max_condition; otherwise the use is given back.

## Scoped weapon variants can lose their scope

STCoP has ready-made scoped sections named `<parent_section>_<scope>` (wpn_ak74m_ekp). NPC loadouts and stashes spawn them directly, without the scope addon flag, so the model showed a scope the engine did not know about and it could not be detached. `CWeapon::GwScopeVariantIndex()` (Weapon.cpp) recognises such a section; on spawn its scope is marked attached (m_cur_scope set to it), and with the scope removed `UpdateAltScope()` loads the parent section's bare visual and hud.

## Difficulty levels

The player's design: Novice keeps the damage the actor took so far (the old Stalker values /10), Stalker / Veteran / Master give the actor +50% / +100% / +150% damage from every hit type (`actor_immunities_gd_*`, written by assemble_clean.ps1 step 4t2; `hit_probability_gd_*` is 0.6 on all levels so the multiplier is the only difference). Faction leaders get +75% / +150% / +200% health: `CEntityAlive::m_gw_hit_factor` scales every hit the creature takes (scripts: `set_hit_damage_factor` / `get_hit_damage_factor`), and gw_difficulty.script sets 1/(1+bonus) on online `sim_default_*_leader*` NPCs every 2 s, so a difficulty change applies at once. Options -> Global War -> Game -> Difficulty is now a working list bound to `g_game_difficulty` (gen_ix_options.py), like Options -> Game -> Difficulty.

## Climbing player recoil (gw_recoil 0 STCoP, 1 normal, 2 soft x0.6, 3 hard x1.5, 4 by weapon; default 4)
- Mode 4: strength is the 4th value of the weapon's line in gw_recoil.ltx: Soviet/Russian/AK guns 1.5, western ones 0.6 (set EAST in gen_gw_recoil.py).
- 5th value: the furthest backward kick while aiming. Without it the rear sight or receiver went through the near plane (SCAR, AKM, Val). It comes from `gw_aim_clearance.txt`, measured in the game by `autotest_hud_clearance()` (console gw_log_hud 1 logs one gun); redo it when HUD models or aim offsets change.
- Usage: `python gen_gw_recoil.py <Clean 20_gw_stcop weapons.ltx> gw_ixray_compat/configs/gw_recoil.ltx`.
- `SGwRecoil` in CameraRecoil.h / Weapon.cpp, camera part in EffectorShot.cpp (`GwShot`, `GwUpdate`, `ChangeHP`), HUD kick in `CWeapon::GwUpdateKick`.
- Values: `gw_ixray_compat/configs/gw_recoil.ltx`, generated by `gen_gw_recoil.py` (tune profiles there, rerun, then assemble_clean).
- Player only; NPCs keep the old code. 0 = STCoP's own pattern recoil.
- Recovery never goes below the point where the burst began, minus what the player already pulled down.
- STCoP recoil upgrades change `pattern_factor`, GW ones `cam_dispersion`: both ratios scale the new recoil.
- Aimed bullet spread of the weapon itself is multiplied by `ads_spread` (0.35, shotguns 1).
- Tests: `gw_ixray_compat.autotest_recoil()`, `autotest_recoil_guns(list, upgrade)`.
- Camera shake per shot (`cam_*`, `cam_fov` in gw_recoil.ltx): underdamped spring `m_gw_punch` in EffectorShot `ProcessCam`.
- GW options window: `gw_war_options.script` (part 4). The player's axr_options.ltx is kept between builds; make_release ships GW's default file.

## Reflex sights: switchable reticle (gw_reticle_dot, gw_reticle_holo = shape + 10 * colour, 0 = as made)
- Aiming + wheel up: shape (as made, dot, chevron, cross, circle+dot, holo circle). Wheel down: colour (as made, red, green, yellow, cyan, white). `CWeapon::GwSwitchReticle`, saved in user.ltx, one value for red dots and one for holographic sights.
- Which guns have such a sight: `gw_reflex_sights.ltx`, generated by `gen_gw_sights.py` from the HUD meshes (rerun when STCoP changes).
- Shader constant `gw_reticle`; reticles are drawn in `gw_ixray_compat/shaders/d3d11/models_reflex_reticle.ps.hlsl` in screen pixels: upright and of one size in any model.
- Layer `25_gw_sights` (`gen_gw_sights_assets.py`, cached in out/gw_sights: delete it to rebuild): clean lens textures, EOTech meshes with a thinner frame, fixed reticle uv on LR300 and Saiga M1.
- Test: `gw_ixray_compat.autotest_sights(list, reticles)`.

## Fast aiming (gw_fast_aim 1, default; 0 = STCoP)
- Hands move to the sight in a fixed time, `CWeapon::GwAimTime()` (0.1-0.2 s); aim_start/aim_end animations are sped up to fit it (player_hud.cpp). Never skip those animations: they bring the gun to the centre.
- While aiming: no sight lag behind the view, no strafe offset (`UpdateInertion`), no aim drift (EffectorZoomInertion), gun weight does not slow the mouse, quicker FOV change (`g_gw_fast_fov`).
- Options row "aim_style" next to the recoil one (gen_ix_options.py). Test: `gw_ixray_compat.autotest_aim(sec)`.

## Weapon modules and the inventory with weapon cards
- Modules (`gw_mod_*`) live in the gun's `m_upgrades`, so old saves stay valid. Code: GwWeaponMods.cpp, hooks in Weapon*, EffectorShot, WeaponDispersion. Attaching/detaching writes the server item at once (`GwSyncAddons`), else a save right after it brings a silencer back.
- Data: `gen_gw_mods.py` (24 modules, `[gw_mod_weapons]` = class and slots of 94 guns, icons, strings, traders) -> layer `30_gw_mods`; loot is in gw_corpse_loot.ltx.
- Climb x3 for all guns: `CLIMB` in gen_gw_recoil.py.
- Inventory: `gen_gw_inventory.py` -> `gw_inventory_16.xml` (16:9 only) and its textures. CUIGameCustom holds two CUIActorMenu: this one for the bag, actor_menu.xml for trade, search and repair. Cards: ui/UIGwInventory.cpp.
- Pistols of the player go to slot 16 (`slot_active_16`), key wpn_7, X when nothing is bound (`pistol_key`). NPCs keep slot 2.
- Tests in gw_ixray_compat: `autotest_mods`, `autotest_inv` (mouse script), `autotest_shop('trade'|'loot'|'upgrade')`. The console lowercases their arguments.
- Module icons: gw_mod_icons.jpg (made by the user in ChatGPT, 6x4 on magenta, order of `M`), cut by gen_gw_mods.py.
- NPCs and addons: xr_gather_items attaches every taken addon to the NPC's gun. The part pushed off was taken again and swapped back forever (6-12 FPS, then a hang at a trader of a captured point). `Weapon_AddonAttach` now refuses for NPCs when something would be pushed off (`GwAttachReplaces`), and traders attach nothing. Test: `autotest_trade_flood('trade_alfa',9,'sim_default_alfa_trader')`.
- CUIComboBox `SetCurrentID` = SetItemIDX (faction editor). Test: `autotest_faction_editor()`.

## Leaving the sight during a shot
- Guns with anm_idle_aim_end (33 HUD sections) stayed in the sight till the last shot's animation was over (0.38 s): `CWeapon::CanLeaveAimNow` now lets go in eFire. Test: `autotest_unaim('sec,sec','both'|'aim')`.

## Modules seen on the gun
- `CWeapon::GwModShow*` (GwWeaponMods.cpp): muzzle and grip models are drawn on the gun's body bone, in the hands (`attachable_hud_item::render`) and in the world (`CWeapon::on_renderable_Render`). A bigger magazine is the gun's own magazine bone stretched x1.3 after the bones are calculated. The muzzle flash starts at the end of the module.
- Places: `tools/gen_mod_places.py` (needs numpy; reads the ogf files, 718 models) -> `generated/gw_mod_places.ltx`, copied into the layer by gen_gw_mods.py. Rerun when STCoP changes. By hand: `BEHIND` (way from the muzzle to the grip), `OWN_GRIP` (guns with a foregrip of their own: nothing drawn).
- Look at all placements without the game: `tools/mod_places_sheet.py out.png _hud [gun ...]`. In the game: `gw_hud_turn 90` (test cvar, side view of the hands), `autotest_mod_looks('gun,gun','module,module','turn90,hip,aim,air')`.
- Models and textures are GW's own (`wpn_addon_world_models`), table `SHOW` in gen_gw_mods.py. Stocks and the quickdraw magazine have no model yet.
- Bleeding after loading: the 12-15 s stall at the end of loading was charged as lived time (hp 0.56 -> 0.10). `CEntityCondition::UpdateConditionTime` now leaves out real stalls (over 0.5 s for the player, 3 s for others). Test: `autotest_hits(sec)`, `autotest_state(sec)`.

## The left hand on the grip module
- `player_hud::GwHoldGrip` (player_hud.cpp), just before the hands are drawn: with a grip module on the gun the left arm's bones go over to the hold pose. The pose is the RPK-203's, kept relative to the top of the grip: `tools/data/grip_hold_pose.txt` -> `tools/gen_grip_hold.py` (numpy) -> `generated/gw_grip_hold.ltx`, copied by gen_gw_mods.py.
- `gw_mod_hold` of a module (HOLD in gen_gw_mods.py): 1 - round the grip, 2 - from below (angled grip: the gun's own pose moved to the grip).
- Letting go: the place of the hand in the gun's idle is remembered (`Rest`, per hud section, till the game is closed). When an animation takes the hand 2-7 cm away from it, the hand follows the animation. Before the first idle of a gun nothing is known, so on the first draw the hand takes the grip about 0.25 s after the draw ends. With a detector or an item animation in the left hand the grip is not held.
- Tests: `autotest_hold('gun,gun','grip_vert'[,true - pictures])` + `tools/hold_trace.py <log>`; `autotest_mod_looks(..., 'turn90,turn90bare,hip')`; test cvar `gw_hand_dump` (1 - bones of the arm, 2 - trace every frame).

## Modules on the remaining guns
- gen_gw_mods.py: muzzle modules for every pistol and the RPD, magazines for Saiga and Vepr (the AR ones, now 'rifle, shotgun'), grips for shotguns, machine guns, SKS, SVD, SVU, Type 63, Val, Vintorez, Kiparis, Uzi, PPSh. No grip: `NO_GRIP` (no room or a foregrip of their own), bolt rifles, guns with a built-in launcher.
- On pump guns the grip hangs on the pump: `PUMP` in tools/gen_mod_places.py, written as a 10th value of the place, `SGwModShow::GripBone`.
- After a change of the gun list run gen_gw_mods.py first, then tools/gen_mod_places.py (it reads the list from the built layer), then assemble.

## War core written anew (2026-12-23)

`gw_war_core/` -> layer `06_war_core`. 15 scripts (2.9k lines) replace 14 GW scripts (7.5k lines, listed at the end of
`gw_war_exclude.txt`). Other scripts call the core by the same names (sim_brain, sim_squad, sim_smart, sim_levels, sim_factions,
sim_offline_control, sim_garrison_pack, sim_smart_capture, util_relations, release_ids_manager); new ones: war_util (caches),
war_targets, war_battle, war_news, war_map. Save keys are the same, old saves load.

Differences from GW on purpose:
- Timers are read from a save without checking them against the clock: while a save is read the clock shows the start of the game,
  so GW threw all timers away and every loading sent out all attack and defence squads at once.
- Owner of a point: a leader, then the present owner, then the most squads (GW: depended on table order).
- "Point captured" news and priority reset work; dead squads leave the lists; map hints are built only with the PDA open.

Tests: `autotest_war_dump(again)` (state as text), `autotest_war_core()`, `autotest_capture_full()`, `autotest_profile_war(s, ms)`;
`autotest_loud()` or env GW_LOUD=1 shows errors that GW's pcall + silent printf hide (errors=0 does not count those).
Old and new were compared on a save copy and a new game: same owners and squads at all 569 points. Callbacks 32 -> 14 ms per second.

## The CoC scripts with GW edits moved onto IX's code (part 3, 2026-12-23)

IX's own scripts are used for all of them; what the war needs is put on top from `gw_war_core/`. `war_hooks.install()` (start of
every game, not the main menu) calls `install()` of war_saves, war_relations, war_points (smart_terrain), war_squads
(sim_squad_scripted), war_people (npc binders, evaluators), war_player (bind_stalker), war_logic (xr_conditions, xr_effects),
war_achievements, war_world, war_pda. Things needed in the main menu before any game must be plain functions (war_menu,
`war_relations.expected / overlay`).

Written anew under the old names: azazel_mode, axr_main_options, ui_pda_contacts_tab, ui_pda_relations_tab (+ war_pda_people).
Generated from IX's scripts at assembly: alife_storage_manager (tools/gen_storage.py), smart_terrain (tools/gen_smart_terrain.py),
ui_main_menu (tools/gen_main_menu.py), _g, closecaption, inventory_upgrades. The debug window is IX's.

Differences from GW on purpose:
- smart_terrain packs its counts as u16 (u8 overflowed with 256+ NPCs on a point).
- Rebirth looks for a body through the squads and not through 65535 ids; an error in the answer to a leader's death no longer
  leaves the player dead.
- Options: the smart icons on the map are redrawn once per Apply; combos are compared with their own items (UTF-8 / cp1251).
- Main menu: windows are built when first opened, no double full GC on "return to game". IX's "IX-Ray options" button is off
  (`war_menu.ix_options` returns nil).
- Quick save from the menu obeys the hard saving modes like the Save button.

Tests: `autotest_war_menus()` (options, PDA pages, main menu, rebirth), `autotest_war_save()` then `autotest_war_save(true)` on the
save it made: logs\war_state_a.txt and _b.txt must be equal.

## The last GW scripts: options, new game, faction editor, radio (part 4, 2026-12-23)

No GW script is left: layer 05 has no `scripts` folder. New in `gw_war_core/scripts`: sim_tables, war_faction_names, war_modes,
war_items, plastin_degradation, war_capture_hud, war_companion_menu, war_rebirth_ui, radio_player, ui_pda_radio_tab,
war_radio_options, ui_pda_factions_tab, gw_war_options, war_new_game, ui_mm_faction_select, and the faction editor:
- `war_faction_data` reads and writes all files of the editor (only what changed) and then makes the others forget what they remember.
- `ui_mm_faction_editor` is only the cached questions about factions (GetName, GetIcon, IsFactionActive...).
- `war_faction_editor` (window and pages), `war_faction_editor_popups`, `configs/ui/war_faction_editor.xml` (one XML node per
  width: buttons, inputs and sliders keep the size from XML).
- `war_faction_people` gives new fighters the model, name, money, reputation, voice and protection of the editor. In GW these
  settings had no effect in this engine.

Engine: `CUI3dStatic` for Lua; `CEntityAlive::m_gw_hit_type_factor` (`set/get_hit_type_factor`); `ini_file:truncate()`;
server objects `set_character_visual`, `character_visual`, `set_money`, `money`, `set_reputation`; voice functor
`war_faction_people.voice(id)` in CAI_Stalker::reinit; `CLocatorAPI::file_delete` deletes the real file of an addon;
CustomOutfit no longer replaces the portrait the player chose.

Differences from GW on purpose:
- Options: switches that did nothing or repeat IX's page are gone; every page has a reset button; hegemony and last stand of the
  current game can be switched there.
- The rank rule of a new game is saved with it and no longer changes other saves.
- `assemble_clean.ps1` keeps the player's faction editor files, including their absence.

Files are written to two places: the custom kits and simulation_objects_props_custom.ltx land in Clean's own `gamedata/configs`,
the rest in layer 05.

`gen_ix_options.py` takes ONE argument, the 12_ix_ui layer. On 2026-12-23 21:28 the old call in assemble.ps1 (two arguments) made it
write into the original `D:\Games\Global War\gamedata\configs\ui\ui_mm_opt.xml` and `ui_mm_opt_16.xml`: one `<btn_gw_war>` block
was added and CRLF became LF. The call is fixed; the two files were repaired at 23:37 with the user's OK (block removed, LF -> CRLF, 43013 bytes; copies of the changed ones: out/ui_mm_opt_before_restore).

Tests: `autotest_part4()`, `autotest_radio_options()`, `autotest_factions_page()`, `autotest_gw_page(page)`, `autotest_recoil_menu()`
(switching the modes), `autotest_new_game_window(what)`, `autotest_new_game_state()`, `autotest_faction_editor(page or popup)`,
`autotest_faction_save()` (WRITES the player's editor files: back them up and restore).

Measured 2026-12-23 (release stage of 2026-12-21 against the new layers, same engine, same save of Dec 20 23:42, 50 s, two runs each):
callbacks + actor update 53/46 -> 28/27 ms per second, Lua garbage 5.1/5.2 -> 3.3 MB/s, frames over 25 ms 10/8 -> 0/0, longest frame
130/132 -> 23/22 ms, average FPS the same (264 -> 268/265). The builds differ in more than the scripts (sights, modules, recoil).

## Stances, lean, neon reticles (2026-12-24)
- `kPRONE` ("prone", group _sp so it can share Z with the multiplayer-only speech_menu_1), state bit `mcProne` (1<<15, always with
  mcCrouch; fits the u16 mstate, so it is saved). Box 2 belongs to prone only: accel (walk/aim key) in a crouch narrows the spread and
  slows the step but no longer lowers the player. Crouch key or jump gets up from prone; too low to stand -> crouch. Gamepad: long
  press of crouch lies down. The third-person body still kneels: there are no lying animations.
- `[actor]` in mod_system_gw_ixray_compat.ltx: ph_box1/2, `crouch_time`, `prone_time`, `prone_camera_height`, `prone_coef`.
  Camera height eases in a fixed time (ActorCameras.cpp, cam_Update); crouch_down/up camera swings are not played.
- Lean: critically damped spring in `LookoutFunctionReplace`; `[gunslinger_base] lookout_speed` 11, `lookout_ampl_k` 1.5 (code defaults).
- Default key and the options row: assemble_clean.ps1 step 4p; text kb_gw_prone.
- Reticles (models_reflex_reticle.ps.hlsl): bright core, glow around it; the glow also dims the background, else it washes out on sky.
- Tests: `autotest_stances(here)`, `autotest_prone_save(loaded)`, `autotest_open_difficulty("keys")`, `autotest_sights(...)`.

## One UI style (2026-12-24)
Dark flat plates, white and gold, Roboto Condensed (style picture: ui_example.png). Everything lives in layer `40_gw_ui`, which
assemble_clean.ps1 step 4f generates from the layers below with `gen_gw_ui.py` (kit, menu, options, PDA atlases); it runs
`gen_gw_ui_inv.py` (inventory, trade, new game window) and `gen_gw_ui_hud.py` (HUD, news, capture cards, main menu, fonts, xml edits).
The inventory layout itself stays in `gen_gw_inventory.py`. Only the 16:9 (`_16`) markup was rearranged; 4:3 has the old layout with new textures.
A few windows load a `_16` twin silently (maingame_pda_msg): override both.
Engine, all optional and driven by xml:
- UIPdaMsgListItem: `back_static` (pad_x, pad_y) and `stripe_static`: a plate fitted to the text, measured without %c[] marks.
- UIHudStatesWnd: `static_health_value`, `static_armor_value`, `static_stance` (stand / crouch / prone), `static_weapon show="weapon"` + `static_ammo_name`.
- UIMMShniaga: `magnifire magnify="0"`, menu `align="l"`, `text_x`. fonts.ltx: `style = bold`.
- Autotest ends with TerminateProcess: exit() hung forever in the asynchronous screenshot service.
Tests: `autotest_ui('<parts of screen names>')` photographs the windows; `main_menu on` as the post command for the in-game menu.

## Second pass of the UI, factions, health of people (2026-12-24)
- `gen_gw_factions.py` (assemble_clean.ps1 step 4e1, works on the built layers): 13 factions that aren't from S.T.A.L.K.E.R. leave the war
  (their points go to kept factions, no gear of theirs in trade and loot); varyag is shown as «Варта», isg as «Искра» (ids unchanged, patches from
  `faction_patches/`). Communities, squads and looks of the removed ones stay registered but unused: an old save still opens.
- Bolts: out of trade, loot and loadouts; the engine gave one to the player itself: `game_global.ltx [actor_item] actor_bolts = false` (InventoryOwner.cpp).
- Health by rank: `gw_difficulty.script` HEALTH 2..4, leaders x2 on top of the difficulty. Two things killed people with one bullet and ignored it:
  armour of a bone below zero (`-0.3`: a man without a vest) gave (ap+0.3)/ap = infinite damage for ap 0 -> capped at x2.5 (ai_stalker_fire.cpp);
  xr_motivator set health to 0.15 when the raw hit was above the health -> it now counts `get_hit_damage_factor()` (patched by assemble_clean.ps1).
  Test `autotest_npc_health()` (kills people): rifle bullet 0.45 in the spine 1-2 -> 3-4 hits, pistol 0.15 4 -> 6.
- Signs (radiation, chemical, shock...) are drawn as shapes in `gen_gw_ui_icons.py`; the condition block is drawn at the size it is shown.
- Loading screen: `gen_gw_loading.py` makes full-screen pictures of the levels once into `out/gw_loading`; delete that folder to redo them.
  UILoadingScreen: `loading_logo first="1"` (picture under everything), `loading_level` (name of the level from intro_<level>_N).
- Weapon panel: `static_fire_mode mode="icon"` with `mode_mapping` (gw_fire_1/2/3/4/gl), `static_ammo_adaptive total_gap` (reserve right after the rounds).
- Errors: GW's options have no captions tab (closecaption.script), ui_main_menu without a gamepad legend, IXR_STORAGE read before a new game has a save.
- Tests: `autotest_ui('portraits,factions')`, `autotest_new_game_state` prints owners and squads of the war.

## The zombied are a horde, not a faction (2026-12-24)
`sim_tables.HORDE = "zombied"`: out of `sim_tables.factions` (new game, editor, PDA, relations, leaders, "vs"), their 18 points went to other factions
(`gen_gw_factions.py`). Squads keep the community "zombied", are listed in `registered_squads.zombied` and own lairs only (`sim_smart.can_hold`, `check_owner`).
- Appear in free lairs by the timer of the mutants (`spawn_horde_squad`), at most half of the mutants' limit per level, at least 1; after 2-4 game hours
  go to another lair of the level that isn't theirs (`move_horde`). Option enable_spawn_mutants off (also per level) = none of them.
- Enemies of everybody: `horde_relations` in sim_brain on every start. Mutants ignored them because of `species = zombie` in m_stalker_zombied.ltx: now human.
- Leader event "psydecay": people of the faction become zombied and leave its points. Last stand: Monolith instead of them when mutants are off.
- Tests: `autotest_horde()` (runs in the new game test), `autotest_horde_fight()`.

## Optics as in PUBG (2026-12-24, gw_scope_view 1, default; 0 = STCoP's picture over the whole screen)
- The model of the sight stays on screen while aiming, nothing is black around it, the HUD stays too. The whole view is zoomed (as in PUBG), so there is no
  second render and no loss of FPS. `CWeapon::GwScopeModel()` is the switch, binoculars and guns outside `gw_scopes.ltx` keep the old way.
- `gw_scopes.ltx` (generated by `gen_gw_scopes.py`, rerun when STCoP changes): hud section = power, hud fov, radius of the glass. Power 3 and 4 are fixed,
  6 = 3 to 6 with the wheel (up = closer, `GwScopeZoomable` in IR_OnMouseWheel). The hud fov makes the glass 0.27 of the screen height in radius
  (0.20 for eyepieces with a wide cup: 1P78, PN23, PSO, FN2000) with every model; it comes from `gw_scope_glass.json`.
- To measure again: `gw_scope_fov 20` paints the glass magenta, `autotest_optics("sec:20,sec:20", true)` takes a picture of each gun,
  `tools/scope_glass.py` turns the pictures into the json.
- `upright()` in the same script: the lens of FN2000 leans by 21 degrees, `parralax_fade` took it for a look from aside and closed most of the glass. Now it is a flat disc across the barrel.
- `see_through()` in `gen_gw_sights_assets.py`: an opaque dummy lens stood before the working one (M16, Bizon...), and the Bizon had only a splinter of it.
- At the hip the lens is dark glass (`GwScopeGlass`), it opens while aiming; with the grenade launcher it stays closed (gw_reticle.w = 2).
- `mod_system_gw_scope_parents.ltx` (same generator): M16 and SG-550 Lucky Gun variants named a foreign gun as parent, so their scope was not attached.
- Not optics of ours: Vepr with ACOG / PN23 and RPG-7 with PGO-7gs (these scopes are not in their `scopes` lists). The crossbow aims beside its sight, it keeps the picture over the screen.
- Marks are drawn by formula in `shaders/d3d11/gw_scope.hlsli` (3x: chevron with side scales, circle, fine cross; 4x: broken circle; 6x: mil cross),
  used by all `models\zoom*` shaders. Fixed powers: wheel up = mark, wheel down = colour (`gw_reticle_x3`, `gw_reticle_x4`).
  `scope_lense_mask` must ignore the mark of the texture, or it shows through.
- The visible kick of the gun is scaled down by the hud fov in optics (`GwRecoil` itself is untouched).
- Reflex sights: finer dot, lines and glow; frames half as thick (`thin()` in `gen_gw_sights_assets.py`: Kobra, EKP, Barska, Docter, Aimpoint).
- Test: `autotest_scope_play()` (wheel, power, fire, night).
- Minimap: the bed on the player came from IX's list of sleeping places: missing story ids turn into object 0 = the player. war_pda removes it on every load.

## Box loot crash (2026-12-24)
`gw_ixray_compat/scripts/xr_box.script`: artefacts and weapons of big_box_dungeons / big_box_arsenal have a chance but no line in `item_count_N` (GW's lists, the original has the same hole); count 0 to 1 is assumed. Test: `autotest_boxes()`.

## Freeze when squads come online (2026-12-24)
Cause: every person of a squad with all weapons was created in one frame, reading models, small textures, ltx and compiling shaders on the main thread (4 squads: 670 to 900 ms, twice in a row with an empty shader cache).
- `Level_network_spawn.cpp` (`GwSpawnPostpone`, `GwEventPostpone`, `GwSpawnStep`), `Level.h`: during play people, mutants and the items they get in their first 10 s wait in `m_gw_spawns`; events addressed to them wait too, in order.
  One is created when its models are read (5 s at most), then a rest as long as it took. Console: `gw_spread_spawn 0/1`.
  The queue is emptied (everything created) before a save (`ClientSave`) and before objects are removed (`remove_objects`): left over, it would appear in the loaded game with dead Lua objects and crash.
- `IGame_Persistent.cpp`, `dx11Texture.cpp`: urgent prefetch queue; the worker reads .ogf/.omf into memory (`GW_FileKeep`/`GW_FileTake` in `LocatorAPI.cpp`, 384 MB at most, each given out once), loads textures of any size, bumps named in .thm, ignores the texture budget for urgent models; unloaded textures may be prefetched again.
- `gw_ixray_compat.script` `share_logic_ini()`: `xr_logic` and `xr_motivator` share one ini object per file.
- Longest frame while 4 squads spawn: 667 -> 70 to 110 ms; empty shader cache 895 + 891 -> 194 ms once.
- Tests: `autotest_spawn_burst()`, `autotest_spawn_save()` (save and load while the queue is full; `true` = queue off). `-autotest_hitch <ms>` (Autotest.cpp) writes main-thread stacks of longer frames to logs/hitch.txt.

## Freezes after entering a level, second part (2026-12-24)
- **Voices.** The first fighter of a faction loads the list of all its voices (`CSoundPlayer::add`), hundreds of ogg files opened and parsed on the main
  thread: 0.9 s measured in the Bar. Autotests run without sound, that is why they never showed it: use `-gw_sound` with `-autotest`.
  Now `SoundRender_Source_loader.cpp` keeps length, format and distances of every loose ogg (`SGWSoundInfo`), checked by size and time of the file, read once
  by background threads and kept in `appdata_ix/gw_sounds.cache` (safe to delete). The ogg itself is opened when it is played. Sources are found by a map.
- **First opening of a file** costs 4 ms here (virus scanner), 0.04 ms later. `GW_WarmFilesBegin` (LocatorAPI.cpp) opens all loose files once
  in the background from the start of the game, about 50 s. `-gw_no_warm` turns it off (for measuring).
- **Queue** (`GwSpawnPostpone`): traders with their stock, things on the ground and loot given to the dead go through it too. An event about ownership
  holds back later events of its item (`SGwSpawn::Item`): GE_DESTROY used to overtake GE_OWNERSHIP_REJECT, the item leaked and leaving the level crashed.
- `trade_manager` shares its ltx (`share_logic_ini`): trade_generic.ltx was parsed again for every stalker.
- **Freeze recorder** in ordinary games (Autotest.cpp `PlayFrame`): a frame over 150 ms gives a line `~ [freeze]` in the log, call stacks go to
  `appdata_ix/logs/freeze.txt` when the game is closed. `-gw_freeze_ms N`, `-gw_no_freeze_log`. Ask for this file first when the user reports a freeze.
- Tests: `-gw_test_walk` (run through the Bar after another level was loaded), `-gw_test_ini` (who reads ltx in play), `-gw_test_quit N` (ordinary game that quits).

## Tips of the loading screen (2026-12-24)
- `Platform::CP_TCHAR_TO_ANSI_U8` / `TCHAR_TO_ANSI_U8` wrote into a buffer of 256 bytes: a line of more than 127 Russian letters was garbled.
- `gen_gw_tips.py` writes 20 tips about this game (rus, eng) and `loadscreen.script`; IX's ones about CoC are no longer restored. `-gw_tip N` shows one.

## Parkour (2026-12-24)
- `xrGame/GwParkour.cpp`, action `parkour` (kPARKOUR, default T, row in the controls options by step 4p of assemble_clean.ps1). Ledges 0.45 to 2.55 m
  above the feet, up to 1.3 m away. Below 1.4 m: quick, the weapon stays. Higher: both hands. Thin obstacle with ground behind: over it, else onto it.
- `GwParkourFind` looks down every 5 cm and right behind each face in front (thin fences), `GwParkourTry` checks the way, width (not a post), roof, room.
- Hands (`gw_climbing_in.omf`), camera path (`GwParkourData.h`) and sounds: `gen_gw_parkour.py` from "Ledge Climbing | Mantling" by demonized, MIT
  (licence in configs/gw_parkour_license.txt, keep it in releases). The omf is added to all hands models by PlayerHudOmfAdditional.
- While climbing the character is non interactive; `EnableCharacter()` afterwards, or it hangs in the air.
- Test: `gw_ixray_compat.autotest_parkour(shots, times)` finds high, low and vault places on the level and tries them.
- **Tests must not touch the player's saves**: with `-autotest` level changers are ignored (level_changer.cpp) and saves not named gw* are refused
  (alife_storage_manager.cpp). Before that a test teleport into a level changer overwrote the autosave of 12:10; its copy: save_backup_20261224_1210.
- **Open**: 2 of about 30 loads of the Cordon save had db.actor nil for the whole game (errors in pda.script:140), not seen again. script_binder.cpp now logs
  `! [bind]` with the reason when a script binding fails; look for it in the log if the user reports such errors.

## Promo video (2026-12-24)
- `xrEngine/Autotest.cpp` `VideoFrame`: with `-autotest -gw_video` the frames go to shared memory `gw_video_ring` while the recorder asks for them. The game stays in a hidden window.
- `tools/video` (copies, the paths inside point to a scratch folder): `gwcap.cpp` recorder (H.264 + sound of the game only), `gw_film.script` scenes (put into 10_gw_ixray_compat/scripts for a take only), `film.sh` runs one take, `gwedit.cpp` editor by an edit list (`film.edl`), `music.cpp` own track at 120 bpm, `cap.py` captions.
- GW's combat music is commercial (Doom, XCOM, Far Cry): not for public videos.
- FPS at Army Warehouses 0.57 -24.13 287.41, one turn, 1080p: average 148, 1% low 65 to 77.
- Windows Defender blocked the ORIGINAL `bin/xrEngine.exe` (Bearfoos.A!ml) on the second scripted start. Do not start it from scripts again.

## Full installer (2026-12-24)
- `make_full.ps1` + `release_files/GlobalWarIX_Full.iss`: the complete game (35 GB, 18.2 GB packed, .exe + 10 .bin), nothing from GW needed. 21 minutes to pack, 13 to install.
- Own AppId, separate from 0.1: 0.1 linked gamedata into the player's Global War, an update over the links would write there.
- VC++ runtime and vcomp140.dll (the renderers need it) are shipped in bin. `level_stat.tga`, `build.prj` are left out.
- The game crashes when its path has non-Latin letters (checked with a Russian folder name): the installer refuses such paths. Not fixed in the engine.
- `D:\STCoP Weapon Pack` is gone since 2026-12-24: assets live in `stcop_pack`, both builds link there. `assemble_stcop.ps1 -Rebuild` cannot run.

## Settings of the picture (2026-12-29)
- **Clouds** (`EnvironmentGwClouds.cpp`): the engine drives the made clouds of `gw_clouds.hlsli`, no more `gw_clouds.script`. `r4_sky_clouds off` brings the painted sky back.
- **Haze over water** (`xrGame/GwWaterHaze.cpp`): on every level. Water is found in the collision model by the name of the material (`water` in it: the flag
  `flLiquid` is on floor tiles too), a patch every 18 m, only under open sky. `configs\environment\gw_water_haze\<level>.txt` ("x y z" lines) replaces the search,
  the Marsh has one. From evening to morning, all day in foggy weather, none in rain. `r4_water_haze 0..2`.
- **Puddles** without "wet surfaces": `r4_puddles`, `r4_puddles_amount 0..2`. **Grass**: `r4_grass_height 0.3..1.6` (bounds of the details grow with it).
- **Colours**: `r4_color_exposure, saturation, red, green, blue, sharpness`, `r4_color_grade` (share of our palette). `rs_c_brightness`, `rs_c_contrast`,
  `rs_c_gamma` did nothing on DX11 (only the DX9 renderer had a gamma ramp), now they go to `gw_screen` of `gw_look.hlsli`. All of them work in `combine_2`.
- **Low latency**: `r4_low_latency` allows one frame in the queue instead of the driver's three.
- `main_menu.get_main_menu():gw_show_world(true)` draws the paused game behind the options (colour window). Sliders of options show their number at the end of the bar.
- Menu: `gen_gw_options.py`, after `gen_ix_options.py`.

## One game instead of layers (2026-12-29)
- `make_one_game.py <game> <new dir> --update DIR --engine DIR`: all layers of `ixr_addons` merged into `gamedata` as the engine would mount them, without the test layer 59.
  The rule `/gamedata/shaders/` leaves `.xrignore`: it hid GW's shaders, now ours are there. `ixr_addons` stays, empty, for mods of the player.
- The engine is built by GitHub: `.github/workflows/gw-build.yml` starts when `BUILD.txt` changes, artifacts `gw-bin-*` and `gw-pdb-*`.
