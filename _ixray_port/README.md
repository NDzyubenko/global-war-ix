# Порт Global War на IX-Ray

Движок: правки в `src/` этой ветки, описание в `ENGINE_CHANGES.md`. Здесь игровая часть: скрипты, конфиги, шейдеры, генераторы слоёв `ixr_addons` и сборка установщика.

| Папка | Слой в игре |
| --- | --- |
| `gw_war_core` | `06_war_core` |
| `gw_ixray_compat` (в том числе шейдеры прицелов) | `10_gw_ixray_compat` |
| `gw_base_staff` | `45_gw_base_staff` |

## Откуда что взялось

Оригинал удалён 25.12.2026, всё восстановлено 25-27.12.2026.

- `gw_war_core` и `gw_ixray_compat` взяты из установленной игры: скрипты, конфиги и шейдеры совпадают с ней байт в байт, звуки и анимация паркура совпадают по размеру. Часть файлов `assemble_clean.ps1` при сборке создаёт заново: `_g`, `alife_storage_manager`, `closecaption`, `inventory_upgrades`, `smart_terrain`, `ui_main_menu`, `mod_system_gw_icons.ltx`.
- Генераторы и скрипты сборки восстановлены по истории работы. На файлах игры проверены `gen_gw_inventory.py`, `gen_gw_recoil.py`, `gen_gw_scopes.py`, `gen_ix_options.py` (результат тот же, что в игре) и `gen_gw_sights.py` (на 19 моделях из всех). Остальные проверены только на синтаксис.
- `gw_aim_clearance.txt`, `gw_scope_glass.json` и картинки в `faction_patches` восстановлены по готовым файлам игры.

## Что нужно для полной сборки игры

`assemble_clean.ps1` ищет эту папку по пути `<GwRoot>\_ixray_port`, а рядом с ней ждёт `gamedata` оригинального Global War. Если порт лежит в репозитории движка, хватит ссылки:

    mklink /J "D:\Games\Global War\_ixray_port" "D:\Games\ixray-1.6-stcop\_ixray_port"

В репозитории нет:

- `gamedata` оригинального Global War (карты, модели, звуки);
- `out\gw_stcop`: это слой `20_gw_stcop` установленной игры, скопировать целиком. Пересобрать его нельзя, конфигов самого STCoP нет;
- `stcop_pack\ixr_addons`: ресурсы STCoP, в установленной игре это слой `15_stcop_assets` (раскладка описана в `assemble_stcop.ps1`);
- `out\alias_sections.txt`: список секций, которые патч иконок не трогает. Без него шаг пропускается;
- `cop_base`: интерфейс «Зова Припяти», распаковывается `tools\xdb_unpack.py`. Без него шаг пропускается;
- `gw_mod_icons.jpg`: исходная картинка иконок модулей. Вместо неё берётся готовый атлас `generated\ui_icon_gw_mods.dds`;
- `tools\data\grip_hold_pose.txt`: поза руки, снятая в игре. Готовый результат лежит в `generated\gw_grip_hold.ltx`.

## Графические моды из GAMMA (ветка `gamma-graphics`)

Самих модов в репозитории нет: это чужая работа. Их надо распаковать в одну папку, два скрипта возьмут оттуда нужное и соберут слои (траве нужен Pillow: `python -m pip install pillow`):

    python _ixray_port\gen_gw_gamma.py <папка с распакованными модами> <игра>\ixr_addons <игра>\gamedata\particles.xr
    python _ixray_port\gen_gw_gamma_textures.py <папка с распакованными модами> <игра> [--max 1024]
    python _ixray_port\gen_gw_gamma_weather.py <папка с распакованными модами> <игра>\ixr_addons   (нужны numpy и Pillow)

При полной сборке то же самое делает `assemble_clean.ps1 -GammaMods <папка>`.

| Слой | Мод | Что взято |
|---|---|---|
| `50_gw_anomalies` | Arrival (S.e.m.i.t.o.n.e.) | частицы, текстуры, звуки и свет аномалий. Урон, тайминги и сами типы аномалий остаются нашими |
| `51_gw_marsh_fog` | Man I Love Fog (Sickhowl) | туман на Болотах: точки и частицы из мода, скрипт свой (`gw_gamma\gw_marsh_fog.script`) |
| `52_gw_puddles` | по мотивам Glossy Puddles (Erandis) | файлов мода нет. Вода своя (`gw_gamma\gw_puddles.hlsli`): `rain_render` кладёт её на ровные места, `combine_1` добавляет отражение неба и окружения. Работает со старым освещением и PBR, `rain_mask` на картах не нужен |

| `53_gw_ixrtr` | IXRTR (diolator), версия для Anomaly | стены, металл, дерево, предметы на локациях. Персонажи, оружие и интерфейс не взяты |
| `54_gw_vehicles` | Vehicle Textures Redux | техника |
| `55_gw_terrain` | Terrain Textures Redone, трещины и песок из IXRTR | детали земли; включён рельеф земли (`USE_TERRAIN_PARALLAX`), он работает вместе с опцией steep parallax |
| `56_gw_flora` | Grass and Trees (PanceRide) | кора, ветки, камыш, плющ; растения травы разложены по местам наших атласов `build_details` |
| `57_gw_skies` | Weather Expansion | только те небеса, которые совпадают с нашими, но вдвое чётче. Настройки погоды сделаны под свет Anomaly и не взяты |
| `58_gw_light` | свои шейдеры | файлов модов нет. Глубокие тени, тёплое солнце, светлое небо в грозу, прозрачный воздух и сочные цвета (`gw_gamma\gw_light.hlsli`, сила задаётся числами в начале). Ночь не меняется. Рассчитано на старое освещение |
| `60_gw_weather` | Weather Expansion | 9 новых циклов погоды: небо из мода, свет, туман и дождь наши. Нарисованное солнце повёрнуто туда, откуда светит игра. Вид погоды днём выбирает `gw_gamma\gw_weather.script`, ночь прежняя |

Берутся только текстуры, имена которых игра уже знает. Земля, деревья и трава подгоняются по яркости под наши: в Anomaly они в 2-3 раза темнее. Размер ограничен `--max` (по умолчанию 2048). Чтобы убрать мод, достаточно удалить папку слоя.

Для проверки погоды есть `gw_gamma\gw_weather_test.script`: в сборку он не входит, кладётся отдельным слоем `59_gw_weather_test\scripts`. Numpad 4/5/7/8/9 = переменная облачность, пасмурно, гроза, дождь, ясно (ещё раз та же клавиша = следующий вид), Numpad 0 = обычная погода.

Слой 60 в самой игре пока не проверен.

## Не проверено

- Сборка движка под Windows (MSVC) и полный прогон `assemble_clean.ps1` после восстановления.
- В самой игре: исправление персонала баз (`gw_base_staff`) и исправление вечного цикла в `xrServer::Process_event_destroy`.
