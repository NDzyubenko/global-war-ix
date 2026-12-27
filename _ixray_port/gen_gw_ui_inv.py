# inventory, trade, search, repair: part of gen_gw_ui.py (uses its names)
PLATE = (11, 14, 15, 244)                        # the whole screen of the menu, one tone without seams
HIGHLIGHT = dict(radius=5, fill=GOLD + (34,), line=GOLD + (150,))


def cells(a, list_, radius=7, **kv):
    """dark boxes on the plate"""
    kv = kv or dict(fill=(5, 7, 8, 235), line=LIGHT + (34,))
    for x, y, w, h in list_:
        cur = a.im.crop((x, y, x + w, y + h))
        a.put((x, y), Image.alpha_composite(cur, rounded(w, h, radius, **kv)))


a = menu = atlas('ixcop/ui_ui_actor_menu')
a.im.paste(PLATE, (0, 0, 1024, 768))
for x in (0, 683):                               # the two sides: who, money, face, things, weight
    cells(a, [(x + 10, 10, 190, 56), (x + 10, 70, 190, 28), (x + 205, 10, 126, 88), (x + 12, 108, 318, 610), (x + 12, 730, 318, 26)])
cells(a, [(352, 11, 94, 368), (460, 11, 104, 115), (460, 136, 104, 180), (460, 326, 102, 55), (577, 11, 94, 368)])
cells(a, [(x, 394, 78, 66) for x in (352, 433, 514, 594)] + [(x, 471, 60, 60) for x in (352, 417, 482, 547, 612)])
cells(a, [(352, 598, 320, 130)])
condition(a.im, 341, 539, 343 / 274, 183 / 183)
# strips of the bars: white, the markup colours them
for x, y, w, h, t in ((341, 776, 58, 5, 3), (341, 789, 214, 16, 6)):
    a.im.paste((255, 255, 255, 0), (x, y, x + w, y + h))
    a.im.paste((255, 255, 255, 255), (x, y + (h - t) // 2, x + w, y + (h - t) // 2 + t))
# between the two lists of the trade
r = a.get('ixc_ui_ingame2_center_trade_devider')
a.im.paste(PLATE[:3] + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
a.im.paste(PLATE[:3] + (255,), (r[0], r[1] + 54, r[0] + r[2], r[1] + 104))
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
a.im.paste(PLATE, (0, 0, 256, 768))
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
    a.im.paste(PLATE, (x, y, x + r[2], y + r[3]))
    split = round(w * .6)
    cells(a, [(x + 20, 20, split - 20, 112), (x + 20, 140, split - 20, 56), (x + split + 10, 20, w - split - 32, 176), (x + 24, 216, w - 46, 1296)], 12)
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
        a.im.paste(PLATE, (r[0], r[1], r[0] + r[2], r[1] + r[3]))

# our own inventory: its condition block comes from the picture above
a = atlas('ui_gw_inventory')
x0, y0, x1, y1 = (round(v) for v in (370 * 1.875, 481 * 1.40625, 644 * 1.875, 664 * 1.40625))
a.im.paste(BG + (0,), (x0, y0, x1, y1))
a.put((x0, y0), rounded(x1 - x0, y1 - y0, 10, BG + (226,), LIGHT + (34,)))
condition(a.im, x0, y0, 1.875, 1.40625)

# the window of a new game: the same places, flat plates
a = atlas('new_game/ui_new_game_main')
W0, W1 = dict(radius=10, fill=BG + (226,), line=LIGHT + (40,)), dict(radius=7, fill=(5, 7, 8, 150), line=LIGHT + (26,))
a.im.paste(BG + (0,), (0, 0, 1024, 1024))
for x, y, w, h in ((456, 0, 220, 272), (681, 0, 220, 272), (456, 278, 445, 95), (184, 384, 717, 239)):
    w = min(w, 899 - x)
    a.put((x, y), rounded(w, h, **W0))
# the character and the list of relations under it are one plate; the two pictures are drawn below it and show through holes
m = Image.new('L', (444 * K, 623 * K), 0)
d = ImageDraw.Draw(m)
d.rounded_rectangle([0, 0, 444 * K - 1, 373 * K - 1], 10 * K, fill=255)
d.rounded_rectangle([0, 0, 181 * K - 1, 623 * K - 1], 10 * K, fill=255)
edge = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(2 * K + 1)))
pic = Image.new('RGBA', m.size, W0['fill'][:3] + (0,))
pic.putalpha(m.point(lambda v: W0['fill'][3] if v else 0))
line = Image.new('RGBA', m.size, LIGHT + (0,))
line.putalpha(edge.point(lambda v: W0['line'][3] if v else 0))
pic = shrink(Image.alpha_composite(pic, line), 444, 623)
for x in (7, 93):
    pic.paste(BG + (0,), (x, 525, x + 84, 589))
a.im.alpha_composite(pic, (0, 0))
cells(a, [(188, 272, 248, 34), (188, 309, 248, 28), (464, 243, 204, 24), (689, 243, 202, 24)], 6, fill=(5, 7, 8, 150), line=LIGHT + (26,))
for x, w in ((8, 428), (464, 204), (689, 202)):
    a.draw((x, 30, w, 2), lambda d, k: d.line(k(0, 1, w, 1), fill=LIGHT + (34,), width=K))
a = atlas('new_game/ui_new_game_popup_1')
r = a.get('ui_new_game_popup_faction_icons')
a.im.paste(BG + (0,), (0, 0, a.im.width, a.im.height))
a.put((r[0] + 8, r[1] + 8), rounded(r[2] - 16, r[3] - 16, 12, BG + (244,), LIGHT + (40,)))
