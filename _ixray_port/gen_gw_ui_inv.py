# inventory, trade, search, repair: part of gen_gw_ui.py (uses its names)
PLATE = (11, 14, 15, 244)


def plate_of(a, box, alpha=.66, period=5):
    """the whole screen of a menu: glass without edges, its neighbours continue it"""
    a.im.paste(lined(box[2] - box[0], box[3] - box[1], alpha, period), box[:2])


HIGHLIGHT = dict(radius=5, fill=GOLD + (34,), line=GOLD + (150,))


def cells(a, list_, radius=7, scale=None, **kv):
    """dark boxes on the plate"""
    kv = kv or dict(fill=(5, 7, 8, 120), line=LIGHT + (34,))
    for x, y, w, h in list_:
        cur = a.im.crop((x, y, x + w, y + h))
        a.put((x, y), Image.alpha_composite(cur, rounded(w, h, radius, scale=scale, **kv)))


a = menu = atlas('ixcop/ui_ui_actor_menu')
plate_of(a, (0, 0, 1024, 768))
for x in (0, 683):                               # the two sides: who, money, face, things, weight
    cells(a, [(x + 10, 10, 190, 56), (x + 10, 70, 190, 28), (x + 205, 10, 126, 88), (x + 12, 108, 318, 610), (x + 12, 730, 318, 26)])
cells(a, [(352, 11, 94, 368), (460, 11, 104, 115), (460, 136, 104, 180), (460, 326, 102, 55), (577, 11, 94, 368)])
cells(a, [(x, 394, 78, 66) for x in (352, 433, 514, 594)] + [(x, 471, 60, 60) for x in (352, 417, 482, 547, 612)])
cells(a, [(352, 598, 320, 130)])
condition(a.im, 341, 539, 343 / 274, 183 / 183)
# strips of the bars: white, the markup colours them
for x, y, w, h, t in ((341, 776, 58, 5, 3), (341, 789, 214, 16, 6)):
    a.im.paste((255, 255, 255, 0), (x, y, x + w, y + h))
    a.im.paste(segments(w, t, 5, gap=1), (x, y + (h - t) // 2))
# between the two lists of the trade
r = a.get('ixc_ui_ingame2_center_trade_devider')
a.im.paste(PLATE[:3] + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
a.im.paste((14, 17, 16, 255), (r[0], r[1] + 54, r[0] + r[2], r[1] + 104))
for y in (54, 104):
    a.draw((r[0] + 12, r[1] + y - 1, 318, 2), lambda d, k: d.line(k(0, 1, 318, 1), fill=LIGHT + (34,), width=K))
cells(a, [(r[0] + 151, r[1] + 66, 179, 30)], 6)
for i in ('ixc_ui_ingame2_helmet_blocker', 'ixc_ui_ingame2_artefact_blocker'):
    r = a.get(i)
    a.put(r, rounded(r[2], r[3], 7, (5, 7, 8, 235), LIGHT + (20,)))
    a.draw(r, lambda d, k: d.line(k(r[2] * .4, r[3] * .4, r[2] * .6, r[3] * .6), fill=LIGHT + (60,), width=2 * K))
    a.draw(r, lambda d, k: d.line(k(r[2] * .4, r[3] * .6, r[2] * .6, r[3] * .4), fill=LIGHT + (60,), width=2 * K))
SOFT = ('e', 'h', 't')


def soft_button(a, base, radius=6):
    """d and e share a place, the buttons lie close to each other"""
    for s in SOFT:
        q = a.get('%s_%s' % (base, s))
        if q:
            a.state(q, s, radius, (1, 1))


soft_button(a, 'ixc_ui_ingame2_inventory_button')
soft_button(a, 'ixc_ui_ingame2_big_inventory_button')

a = atlas('ixcop/ui_ui_actor_sleep_screen')
for i in ('weapon', 'helmet', 'quick_item', 'artefakt', 'armor', 'detector'):
    a.box('ixc_ui_ingame2_%s_highlighter' % i, **HIGHLIGHT)
a = atlas('ixcop/ui_ui_actor_widescreen_sidepanels')
plate_of(a, (0, 0, 256, 768))
a = atlas('ixcop/ui_ui_actor_mp_screen')
a.frame('ixc_ui_ingame2_demo_player_info_window', radius=8, fill=BG + (240,), line=LIGHT + (46,))
for name, p in (('ixcop/ui_ui_actor_hint_wnd', 'ixc_'), ('ui_actor_hint_wnd', '')):
    a = next((q for q in done if q.name == name), None) or atlas(name)
    a.frame(p + 'ui_ingame2_hint_wnd_main_window', radius=9, fill=BG + (240,), line=LIGHT + (46,))
    for n, old in (('blood', 'bleeding'), ('radiation', 'radiation')):     # the badges of the condition block, lit
        for s, c in (('green', GREEN), ('yellow', GOLD), ('red', RED)):
            r = a.get('%sui_ingame2_%s_inv_%s' % (p, old, s))
            if r:
                a.put(r, badge(r[2], r[3], n, c, fill=c + (40,), line=220))
    for i in ('information', 'properties', 'upgrades'):
        r = a.get(p + 'ui_ingame2_hint_wnd_' + i)
        a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
        a.draw(r, lambda d, k: d.line(k(0, 3.5, r[2], 3.5), fill=LIGHT + (46,), width=K))
    for i, c in (('ui_ingame2_hint_wnd_bar', 255), ('ui_ingame2_hint_wnd_bar_alfa_line', 50)):
        r = a.get(p + i)
        a.im.paste((255, 255, 255, 0), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
        a.im.paste((255, 255, 255, c), (r[0], r[1] + 2, r[0] + r[2], r[1] + 7))

a = atlas('ui_actor_menu')                       # the repair screen and the talk still use GW's pictures
for i, w in (('ui_ingame2_repair_panel', 682), ('ui_ingame2_repair_panel_16', 938)):
    r = a.get(i)
    if not r:
        continue
    x, y = r[:2]
    plate_of(a, (x, y, x + r[2], y + r[3]), .72, 10)
    split = round(w * .6)
    cells(a, [(x + 20, 20, split - 20, 112), (x + 20, 140, split - 20, 56), (x + split + 10, 20, w - split - 32, 176), (x + 24, 216, w - 46, 1296)], 12, scale=(1, 1))
r = a.get('ui_ingame2_inventory_progress_bar')
a.im.paste((255, 255, 255, 0), (r[0] - 200, r[1], r[0] + r[2] + 120, r[1] + r[3]))
a.im.paste((255, 255, 255, 255), (r[0] - 200, r[1] + 10, r[0] + r[2] + 120, r[1] + 22))
a.im.paste((255, 255, 255, 0), (1620, 1552, 1736, 1562))
a.im.paste((255, 255, 255, 255), (1620, 1554, 1736, 1560))
for i in ('ui_ingame2_repair_button', 'ui_ingame2_inventory_button', 'ui_ingame2_big_inventory_button'):
    for s in SOFT + (('d',) if 'repair' in i else ()):
        q = a.get('%s_%s' % (i, s))
        if q:
            a.state(q, s, 11, (2, 2))
a = atlas('ui_actor_widescreen_sidepanels')
for i in ('ui_ingame2_widescreen_sidepanels_left', 'ui_ingame2_widescreen_sidepanels_right'):
    r = a.get(i)
    if r:
        plate_of(a, (r[0], r[1], r[0] + r[2], r[1] + r[3]))

# our own inventory: every pane of it, by the places from gen_gw_inventory.py (units of the markup)
a = atlas('ui_gw_inventory')
a.im.paste(BG + (0,), (0, 0, 1920, 1080))


def pane_at(x, y, w, h, alpha=.60, **kv):
    p = [round(v) for v in (x * 1.875, y * 1.40625, (x + w) * 1.875, (y + h) * 1.40625)]
    a.put(p, glass(p[2] - p[0], p[3] - p[1], alpha, **kv).image())
    return p


def key_lamp(x, y):                              # the number of a slot, lit
    p = [round(v) for v in (x * 1.875, y * 1.40625, (x + 20) * 1.875, (y + 24) * 1.40625)]
    top = glass(p[2] - p[0], p[3] - p[1], .5, 3, lamp=1., sides='l', dirt=.3, seed=x)
    a.im.alpha_composite(top.image(), tuple(p[:2]))


def rule(x, y, w):
    y, x0, x1 = round(y * 1.40625), round(x * 1.875), round((x + w) * 1.875)
    a.im.paste((4, 6, 5, 230), (x0, y, x1, y + 1))
    a.im.paste((92, 100, 96, 170), (x0, y + 1, x1, y + 2))


pane_at(9, 50, 275, 690, .66, t=11, big=True, seed=3, cracks=((.14, .87, 160, 0), (.90, .955, 105, 15)))
rule(17, 90, 259)
rule(17, 708, 259)
for i in range(4):                               # what is worn
    for x in (370, 554):
        n = i * 2 + (x > 400)
        pane_at(x, 50 + i * 106, 90, 103, t=6, seed=60 + n, cracks=((.2, .75, 75, 0),) if n == 4 else ())
for i in range(4):
    pane_at(370 + i * 69, 676, 67, 64, t=5, seed=80 + i)
for n, y in enumerate((50, 236, 422)):
    pane_at(731, y, 284, 182, t=8, seed=91 + n, cracks=((.92, .76, 95, 0),) if n == 1 else ((.06, .9, 60, 0),) if n == 2 else ())
    rule(737, y + 32, 272)
    key_lamp(738, y + 6)
pane_at(731, 608, 104, 132, t=7, seed=95)
key_lamp(738, 614)
pane_at(839, 608, 176, 132, t=7, seed=96)
for i in range(5):
    p = [round(v) for v in ((844.5 + i * 33) * 1.875, 664 * 1.40625, 60, 60)]
    a.im.alpha_composite(glass(60, 60, .35, 3, seed=100 + i, dirt=.4).image(), tuple(p[:2]))
x0, y0 = pane_at(370, 481, 274, 183, .66, t=9, seed=12, cracks=((.93, .9, 95, 0),))[:2]
condition(a.im, x0, y0, 1.875, 1.40625, bars=True)
for i, on in (('gw_inv_cell', 0), ('gw_inv_cell_light', 1)):
    r = a.get(i)
    a.put(r, glass(r[2], r[3], .4, 4, seed=7, dirt=.4, lamp=.7 * on, lift=.2 * on).image())

# the window of a new game: the same places, flat plates
a = atlas('new_game/ui_new_game_main')
W0, W1 = dict(radius=10, fill=BG + (226,), line=LIGHT + (40,)), dict(radius=7, fill=(5, 7, 8, 150), line=LIGHT + (26,))
a.im.paste(BG + (0,), (0, 0, 1024, 1024))
for x, y, w, h in ((456, 0, 220, 272), (681, 0, 220, 272), (456, 278, 445, 95), (184, 384, 717, 239)):
    w = min(w, 899 - x)
    a.put((x, y), rounded(w, h, **W0))
# the character, and the list of relations under it; the two pictures are drawn below it and show through holes
a.put((0, 0), rounded(444, 373, **W0))
low = rounded(181, 246, **W0)
for x in (7, 93):
    low.paste(BG + (0,), (x, 525 - 377, x + 84, 589 - 377))
a.put((0, 377), low)
cells(a, [(188, 272, 248, 34), (188, 309, 248, 28), (464, 243, 204, 24), (689, 243, 202, 24)], 6, fill=(5, 7, 8, 150), line=LIGHT + (26,))
for x, w in ((8, 428), (464, 204), (689, 202)):
    a.draw((x, 30, w, 2), lambda d, k: d.line(k(0, 1, w, 1), fill=LIGHT + (34,), width=K))
a = atlas('new_game/ui_new_game_popup_1')
r = a.get('ui_new_game_popup_faction_icons')
a.im.paste(BG + (0,), (0, 0, a.im.width, a.im.height))
a.put((r[0] + 8, r[1] + 8), rounded(r[2] - 16, r[3] - 16, 12, BG + (244,), LIGHT + (40,)))
