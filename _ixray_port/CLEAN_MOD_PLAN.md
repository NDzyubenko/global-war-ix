# Global War как чистый мод на IX: разбор и план

## Что такое GW по скриптам

GW собран поверх Call of Chernobyl (CoC). У IX есть свой вариант CoC (`gamedata_coc`), поэтому GW удобно сравнивать именно с ним.

- 421 скрипт GW, из них 324 есть в CoC от IX (правлены), 97 добавлены самим GW.
- Чистая логика GW, то есть то, что нужно перенести, укладывается примерно в 25 тысяч строк. Ещё 20 тысяч строк занимает одна таблица имён (`sim_tables_faction_names`).

## Что переносим (война, захват, симуляция)

Ядро войны:
`sim_smart`, `sim_squad`, `sim_brain`, `sim_tables`, `sim_tables_faction_names`, `sim_levels`, `sim_factions`, `sim_combat_manager`, `sim_garrison_pack`, `sim_offline_control`, `sim_offline_to_online`, `sim_smart_capture`, `sim_squad_leader_faction`, `sim_script_to_text`, `gw_location_pack_data`, `util_generate_spawn_locations`, `util_relations`, `release_ids_manager`.

Лидеры, приказы, награды, охотники:
`gm_faction_leaders`, `gm_faction_leaders_dialog`, `gm_faction_leaders_events_after_dead`, `gm_orders`, `gm_reward`, `gm_armament`, `gm_find_tardets_for_smarts`, `gm_actor_hunter`, `dialogs_actor_hunter`, `dialogs_buy_squads`, `dialogs_spawn_trader_on_smart`, `dialogs_common_logic`.

Экраны и интерфейс войны:
`ui_mm_faction_select`, `ui_mm_faction_select_wnd`, `ui_mm_faction_select_mode_wnd`, `ui_mm_faction_editor`, `ui_addon_azazel_faction_chooser`, `ui_smart_capture_info`, `ui_smart_show_info`, `ui_pda_factions_tab`, `pda_pda_flagger`, настройки войны (`ui_mm_opt_capturing`, `ui_mm_opt_alife`, `ui_mm_opt_events`).

Режимы и новости войны:
`azazel_mode`, `ironman_manager`, `zone_news_main`, `zone_new`, `savegame_conditions`, `savegame_timer`.

Правки GW в общих скриптах CoC, их надо перенести аккуратно, по месту:
`sim_squad_scripted`, `smart_terrain`, `_g`, `utils`, `xr_effects`, `xr_conditions`, `game_relations`, `gulag_general`, `dialogs`, `bind_stalker`, `pda`, `surge_manager`.

## Что не переносим (в IX своё или это не война)

- Графика и оружейные эффекты: `ssfx_*` (12 скриптов), `ssfx_weapons_dof`.
- Свой худ и маски: `mask_hud`, `ui_hitmark`, `outfit_marauder`, `flashlight`, `quickdraw`.
- Радио: `trx_radio`, `trx_radio_options`, `ui_pda_radio_tab`, `ui_mm_opt_radio`.
- Мелкие механики: `lootmoney`, `taunts`, `jam`, `ajam`, `plastin_degradation`, `sound_on_belt_item_use`, `npc_death_sound`, `dialogs_yantar_transmutation*`, `dialogs_explorer`.
- Отладка: `squad_debug_log`, `ui_main_menu_debug`, `command_registry`, `check_bip01_spine`.
- Свои меню настроек графики и погоды: `ui_mm_opt_optimizations`, `ui_mm_opt_interface`, `ui_mm_opt_weather`, `ui_mm_opt_night`, `ui_mm_opt_mutants`.

Что из этого вернуть, решаешь ты: например, радио или лутание денег можно оставить, если они нравятся.

## Что не переносим из ассетов

Оружие, артефакты, детекторы, анимации рук, интерфейс, худ, шейдеры берём из IX (оружие из STCoP). Из GW нужны только конфиги, без которых война не работает: группировки и их отношения, отряды, смарт-террейны, спавн, тексты, иконки группировок и карты.

## Порядок работы

1. Новая сборка: IX `gamedata_coc` как основа, поверх только скрипты и конфиги войны GW.
2. Перенести правки GW в общие скрипты CoC по месту, а не заменять файлы целиком.
3. Автотесты: новая игра за несколько группировок, захват точки, смерть лидера, сохранение и загрузка, торговец.
4. Старая сборка остаётся рядом, пока новая не догонит её по возможностям.

## Progress (2026-12-18)
- `assemble_clean.ps1` builds `D:\Games\Global War IX Clean`: 00_ixray_core = IX gamedata + gamedata_coc,
  05_gw_war = GW scripts and configs minus `gw_war_exclude.txt` and `gw_war_take_ix.txt`,
  then the same compat/UI/STCoP layers as the old build. gamedata = junctions to GW's assets only.
- `tools/script_funcdiff.py` compares GW and IX scripts per function (formatting and equivalent
  Lua idioms ignored) -> `out/script_funcdiff.tsv`; scripts with no real change are taken from IX
  (`gw_war_take_ix.txt`, 134 of them).
- `tools/append_ix_funcs.py` adds back IX functions that GW's copies dropped but IX still calls.
- UI forms with no war content come from IX (see gw_war_exclude.txt).

### GW scripts reduced to the war (2026-12-18)
- `tools/war_classify.py` sorts the GW scripts with real edits (out/script_funcdiff.tsv):
  - war scripts (list inside the tool): GW copy;
  - no GW change touches the war, adds a callback/option string other GW scripts use, or is called elsewhere,
    and IX's copy calls nothing GW's modules lack -> `gw_war_prefer_ix.txt` (IX copy);
  - the rest -> `tools/merge_war.py`: IX copy + GW's war functions, checked with LuaJIT, into out/gw_merged
    (report.txt says why a script stayed GW). `assemble_clean.ps1` runs it; `GW_NO_MERGE=1` skips the copy.
- Lesson: GW fires its own `actor_on_update_fast/slow` from bind_stalker_ext; the IX copy of that file left
  traders and mechanics unspawned. IX xr_wounded calls xr_meet.RestoreTrade, which GW's xr_meet lacks.
