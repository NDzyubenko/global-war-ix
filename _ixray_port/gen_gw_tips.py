# Tips of the loading screen: about this game. The ones IX has are about Call of Chernobyl (companions, achievements, places that aren't here).
# Writes ui_st_loadscreen.xml (whole file, over GW's) and loadscreen.script with the right number of tips.   gen_gw_tips.py <gw_ixray_compat>
import os, sys
T = [
("Точка ваша, пока на ней стоят ваши люди. Захватив её, не уводите всех сразу: бывший хозяин может вернуться через несколько часов.",
 "A point is yours while your people hold it. After a capture don't take everyone away: its former owner may come back in a few hours."),
("Правый щелчок по своей точке на карте в ПДА даёт приказ: держать оборону или наступать на ближайшую точку врага.",
 "Right click on your own point on the PDA map gives an order: hold it or attack the nearest enemy point."),
("У торговца можно купить отряд для атаки. Он появится прямо у выбранной точки и сразу начнёт её захват.",
 "A trader sells attack squads. A squad appears right at the chosen point and starts to capture it."),
("В режиме «Гегемония» убитый лидер отдаёт победителю всё: точки и отряды его группировки на всех локациях переходят к вам.",
 "In Hegemony a killed leader gives everything to the winner: the points and squads of the faction on every level become yours."),
("Режим «Последний рубеж» начинается после победы в войне: на ваши точки обрушатся пять волн врага. Оставьте людей в охране.",
 "Last Stand begins after the war is won: five waves of enemies land on your points. Leave people to guard them."),
("Лидеры группировок намного крепче обычных бойцов, и чем выше сложность, тем больше у них здоровья.",
 "Faction leaders are much tougher than common fighters, and the higher the difficulty, the more health they have."),
("Чем выше ранг бойца, тем больше у него здоровья. В опытных лучше стрелять очередями и целиться в голову.",
 "The higher the rank of a fighter, the more health they have. Use bursts against the experienced ones and aim for the head."),
("Зомбированные не воюют за базы, они бродят по логовам. Если отключить мутантов в настройках Global War, исчезнут и они.",
 "The zombied don't fight for bases, they wander between lairs. Turn mutants off in the Global War options and they are gone too."),
("Отдача уводит ствол вверх, тяните мышь вниз. Советское оружие бьёт жёстко, западное мягче.",
 "Recoil climbs, so pull the mouse down. Soviet guns kick hard, western ones are softer."),
("Компенсатор, рукоятка и увеличенный магазин ставятся прямо в инвентаре на карточку оружия. С ними автоматом заметно легче управлять.",
 "A compensator, a grip and a bigger magazine go on the weapon card in the inventory. They make a rifle much easier to control."),
("У коллиматоров и голографов во время прицеливания колесо вверх меняет рисунок сетки, колесо вниз меняет её цвет.",
 "While aiming through a reflex or holographic sight, wheel up changes the shape of the reticle and wheel down its colour."),
("Прицел 6х меняет кратность колесом мыши от трёх до шести. У прицелов 3х и 4х колесо меняет сетку и цвет.",
 "The 6x scope zooms from three to six with the mouse wheel. On 3x and 4x scopes the wheel changes the mark and its colour."),
("Лёжа удобнее целиться и прятаться за низким укрытием. Клавиша «Лечь» назначается в настройках управления.",
 "Lying down helps to aim and to stay behind low cover. The key for it is set in the controls options."),
("Клавиши Q и E наклоняют корпус: можно стрелять из-за угла, почти не выходя из укрытия.",
 "Q and E lean: you can shoot around a corner and hardly leave cover."),
("Обыскивайте тела: кроме нашивки там бывают патроны, еда, медикаменты и ремонтные наборы.",
 "Search the bodies: besides a patch there may be ammo, food, medicine and repair kits."),
("Ремонтный набор чинит самое изношенное оружие или броню, но не всё подряд: слишком разбитое снаряжение несите технику.",
 "A repair kit fixes the most worn gun or suit, but not everything: take badly broken gear to a mechanic."),
("Задания лидера в ПДА приносят деньги и свежие отряды: захватите точку, удержите её или устраните чужого лидера.",
 "Tasks of the leader in the PDA bring money and fresh squads: capture a point, hold it or kill a foreign leader."),
("Сложность можно сменить в любой момент: Опции, Игра, Сложность. Она сразу меняет урон по вам и здоровье лидеров.",
 "The difficulty can be changed at any time: Options, Game, Difficulty. It changes the damage you take and the leaders' health at once."),
("Артефакты не лежат на виду. Возьмите в руки детектор и держитесь края аномалии.",
 "Artefacts don't lie in plain sight. Take a detector in your hand and keep to the edge of the anomaly."),
("Если игра вылетела, файл с логом лежит в папке игры: appdata_ix, затем logs. Самый новый файл и есть нужный.",
 "If the game crashed, the log file is in the game folder: appdata_ix, then logs. The newest file is the right one."),
]
D = sys.argv[1]
for lang, k, head, num in (('rus', 0, 'Подсказки сталкера', 'Подсказка №'), ('eng', 1, 'Tips', 'Tip #')):
    row = lambda i, t: f'\t<string id="{i}">\n\t\t<text>{t}</text>\n\t</string>\n'
    s = '<?xml version="1.0" encoding="utf-8" ?>\n<string_table>\n' + row('ls_header', head) + row('ls_tip_number', num)
    s += ''.join(row(f'ls_tip_{i}', t[k]) for i, t in enumerate(T, 1)) + '</string_table>\n'
    d = os.path.join(D, 'configs', 'text', lang); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'ui_st_loadscreen.xml'), 'w', encoding='utf-8', newline='\r\n').write(s)
open(os.path.join(D, 'scripts', 'loadscreen.script'), 'w', encoding='ascii', newline='\r\n').write(
'''-- [GW] written by gen_gw_tips.py. The first call comes before the others seed the generator
local tip_count = %d

function get_tip_number(level_name)
	-- autotest: -gw_tip N shows that one
	local n = command_line():match("%%-gw_tip (%%d+)")
	if n then return tonumber(n) end
	math.randomseed(os.time())
	return math.random(1, tip_count)
end

function get_mp_tip_number(level_name)
	return get_tip_number(level_name)
end
''' % len(T))
print('tips', len(T), 'longest', max(len(t[0]) for t in T))
