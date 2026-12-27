# Global War → IX-Ray: разведка и план порта

Дата: 2026-12-16

## Что сейчас стоит

- Движок: **OpenXRay, кастомный форк** — `ChugunovRoman/xray-16`, ветка `globalwar`, build 10071 (Sep 2026), коммит `5bc0b122`. То есть у GW **есть свои правки в C++**, а не только gamedata.
- База: Call of Chernobyl (сейвы `.scop/.scoc`, `axr_main`, `RegisterScriptCallback`, warfare-пресеты).
- Рендеры: r2, r2.5, r3, r4, rgl (OpenGL). У тебя выбран r2.5.
- Контент целиком распакован в `gamedata` (~28 ГБ, ~80k файлов), `database\` пустая.
  - 35 уровней, `all.spawn` 104 МБ, 421 скрипт, 2464 шейдера (формат OpenXRay).
- `_gw_perf_patch` — твой скриптовый перф-патч (7 скриптов), его надо будет перенести поверх.

## Что такое IX-Ray (локальные исходники `D:\Games\ixray-1.6-stcop`)

- Форк X-Ray 1.6.02, C++23, CMake, x64. Рендеры: R1/R2 (DX9) и R4 (DX11). **OpenGL нет, R2.5/R3 как отдельных нет.**
- Lua: LuaJIT + luabind. `marshal`, `lfs`, `utf8`, `ffi`, `bit` есть — это хорошо, GW их использует.
- Есть **режим CoC**: `gamedata_coc\` (354 скрипта, свой `axr_main` и т.д.) и `fsgame_coc.ltx`. В `fsgame_coc` есть папка `ixr_addons\` для оверлеев.
- Последний релиз r1.3.6 (14.09.2026), в CHANGELOG висит неопубликованный 1.4. CoC-сборки в релизах нет, придётся собирать самим.

## Несовместимости (найдено автоматическим диффом API скриптов GW против экспортов IX-Ray)

### 1. Движковые функции, которых в IX-Ray нет (это правки форка GW)
| Функция | Где в GW |
| --- | --- |
| `alife():has_enough_ids(n)`, `alife():get_available_count()` | dialogs_buy_squads, utils (контроль лимита ID — критично для warfare) |
| `level.map_change_spot_color/size/texture/texture_rect`, `level.map_set_object_spot` | sim_smart (раскраска смартов по фракциям на карте) |
| `npc:best_danger_snapshot()` | xr_danger |
| `npc:is_npc_indoors(x)` | surge_manager |
| `npc:burer_get_force_anti_aim()` | xr_conditions |
| `game.only_movekeys_allowed()`, `game.apply_string_tokens()` | ssfx_weapons_dof, utils |
| `relation_registry.community_default_relation / reset_relations_to_default` | отношения фракций |
| `xml:InitDragDropListEx`, `SetDraggingEnabled`, `AddItem*Callback`, `SelectOne`, `ResetAllSelected` | ui_mm_faction_select и др. UI |
| `outfit:set/get_outfit_faction`, `get_luminocity_hemi`, `level_vertex_light`, `reroll_fe_visual` и пр. | разное, часть уже обёрнута проверками |

### 2. Консольные команды, которых нет (~37)
- `npc_perf_*` (13 шт.) — движковые оптимизации ИИ из форка GW.
- `ssfx_*` — Screen Space Shaders (нет в IX-Ray).
- `wpn_quick_unload_*`, `g_outfit_faction`, `g_inv_cell_size`, `g_enhancend_anims`, `ai_aim_*`, `r__fakescope`, `ui_text_scale`, `snd_targets` и т.д.
- Без обработки опции меню будут сыпать `Unknown command` или падать на `get_console():get_*`.

### 3. Шейдеры
- 2464 шейдера GW под рендер OpenXRay (+ GLSL). С IX-Ray они несовместимы → удаляем, берём шейдеры IX-Ray. SSS/ssfx-эффекты теряются (или портируются отдельно, это большая отдельная задача).

### 4. Сейвы
- Сейвы OpenXRay в IX-Ray не загрузятся. Нужна новая игра.

### 5. Не проверено (проверим на первом запуске)
- Загрузка 35-уровневого `all.spawn` GW и game.graph (CoC-режим IX-Ray должен тянуть, но размер/кол-во объектов у GW больше ванильного CoC; лимит ID 65535).
- Конфиги: DLTX/синтаксис ltx и XML UI под форк OpenXRay.
- `clsid.*_s` и `script_*` — скорее всего регистрируются в рантайме, проверить по логу.

## План

1. **Окружение.** Отдельная папка `D:\Games\Global War IX` с бинарями IX-Ray (CoC-сборка из твоих исходников) и `fsgame`, который смотрит на gamedata GW. Оригинальную установку не трогаем, 28 ГБ не копируем.
2. **Движок.** Добавить в IX-Ray недостающие экспорты из п.1 (большинство — тонкие обёртки над тем, что в движке уже есть: `id_generator`, `MapManager`, `relation_registry`). Если доступен исходник форка `ChugunovRoman/xray-16@globalwar` — переносим правки оттуда 1-в-1, включая `npc_perf_*`.
3. **Скрипты.** Слой совместимости `ixr_gw_compat.script`: заглушки/фолбэки для того, что не переносим в C++; опции меню `ssfx_*`/`npc_perf_*` прячем или делаем no-op. Сверка GW `axr_main` и колбеков с IX-Ray-шным `gamedata_coc`.
4. **Шейдеры.** Убираем шейдеры GW из оверлея, ставим IX-Ray-шные; рендер по умолчанию R4.
5. **Первый запуск и отладка по логу:** меню → новая игра → загрузка уровня → переход между локациями → warfare-тики. Чиним по логу итеративно.
6. **Перф-патч** `_gw_perf_patch` переносим поверх и сравниваем FPS со старым движком.
