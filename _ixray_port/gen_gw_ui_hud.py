# battle screen, news, capture cards, main menu, fonts: part of gen_gw_ui.py (uses its names)
# sizes are written in pixels of a 1920x1080 screen, the markup wants 1024x768 units
KX, KY, Z = 1.875, 1.40625, 1.5                  # Z: how much larger than on 1080p the pictures are
HEALTH, ARMOR = (226, 58, 46), (96, 146, 214)
parts = {}                                       # id -> picture


def shape(w, h, f):
    """f(draw, k): k turns pixels of a 1080p screen into those of the drawing"""
    k = Z * K
    im = Image.new('RGBA', (round(w * k), round(h * k)), LIGHT + (0,))
    f(ImageDraw.Draw(im), lambda *v: [x * k for x in v])
    return shrink(im, round(w * Z), round(h * Z))


def pane_z(w, h, alpha=.5, **kv):
    """glass of w x h pixels of the screen, larger by Z"""
    return glass(round(w * Z), round(h * Z), alpha, u=Z, **kv)


def over(im, *more):
    for x, y, top in more:
        layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
        layer.paste(top, (round(x * Z), round(y * Z)))
        im = Image.alpha_composite(im, layer)
    return im


def pill(w, h, col):
    return shape(w, h, lambda d, k: d.rounded_rectangle(k(0, 0, w, h - .3), h * Z * K / 2, fill=col))


def solid(col):
    return Image.new('RGBA', (8, 8), col)


def track(w, h, step=8):
    """the dark cells of a bar"""
    return segments(round(w * Z), round(h * Z), step * Z, on=False, gap=2 * Z)


def seg(w, h, step=8):
    return segments(round(w * Z), round(h * Z), step * Z, gap=2 * Z)


TRACK = LIGHT + (40,)
WW, WH, BAR = 236, 126, 100                      # the panel of the weapon and its two bars
parts['gw_hud_weapon'] = over(pane_z(WW, WH, .56, t=6, seed=52, cracks=((.97, .05, 40, 0),)).image(), (14, 100, track(BAR, 8)), (14, 113, pill(WW - 28, 3, TRACK)))
parts['gw_hud_armor'] = track(BAR, 8)
parts['gw_hud_bar'] = seg(BAR, 8)
parts['gw_hud_tile'] = pane_z(70, 70, .5, t=4, seed=41, dirt=.6).image()


def bullets(n):
    """n cartridges at the right end of 96 x 32"""
    k = Z * K
    im = Image.new('RGBA', (round(96 * k), round(32 * k)), (0, 0, 0, 0))
    W, H = round(12 * k), round(32 * k)
    xx, yy = grid(W, H)
    x, y = (xx + .5) / W * 2 - 1, (yy + .5) / H * 32
    half = np.select([y < 11, y < 13.5, y < 27.5, y < 28.8], [.62 * np.sqrt(np.clip(1 - np.clip((11 - y) / 11, 0, 1) ** 2.1, 0, 1)), .62 + (y - 11) / 2.5 * .3, .92 + 0 * y, .74 + 0 * y], .96)
    q = np.clip(x / np.maximum(half, .01), -1, 1)
    light = .34 + .62 * np.exp(-((q + .35) / .38) ** 2) + .20 * np.exp(-((q - .75) / .16) ** 2) - .12 * (q > .3)
    brass, copper = np.array([222, 172, 78.]), np.array([196, 108, 62.])
    col = np.where((y < 11)[..., None], copper, brass) * light[..., None] * 1.12
    col = np.where(((y > 27.5) & (y < 28.8))[..., None], col * .4, col)
    col = np.where((np.abs(y - 11) < .35)[..., None], col * .5, col)
    one = Image.fromarray(np.dstack([np.clip(col, 0, 255), (np.abs(x) < half) * 255.]).astype(np.uint8), 'RGBA')
    for i in range(n):
        im.paste(one, (round((96 - 13.5 * (n - i)) * k), 0))
    return shrink(im, round(96 * Z), round(32 * Z))


def grenade():
    """the launcher under the barrel"""
    k = Z * K
    im = Image.new('RGBA', (round(96 * k), round(32 * k)), (0, 0, 0, 0))
    W, H = round(22 * k), round(32 * k)
    xx, yy = grid(W, H)
    x, y = (xx + .5) / W * 2 - 1, (yy + .5) / H * 32
    half = np.select([y < 15, y < 21, y < 22], [.95 * np.sqrt(np.clip(1 - ((15 - y) / 15) ** 2, 0, 1)), .95 + 0 * y, .7 + 0 * y], .80)
    q = np.clip(x / np.maximum(half, .01), -1, 1)
    light = .34 + .62 * np.exp(-((q + .35) / .38) ** 2) + .18 * np.exp(-((q - .75) / .16) ** 2)
    col = np.where((y < 21)[..., None], np.array([150, 156, 96.]), np.array([222, 172, 78.])) * light[..., None] * 1.12
    col = np.where((np.abs(y - 15) < .5)[..., None] | (np.abs(y - 21.5) < .5)[..., None], col * .4, col)
    im.paste(Image.fromarray(np.dstack([np.clip(col, 0, 255), (np.abs(x) < half) * 255.]).astype(np.uint8), 'RGBA'), (round(72 * k), 0))
    return shrink(im, round(96 * Z), round(32 * Z))


for i in (1, 2, 3, 4):                           # one shot, two, three, a burst without end
    parts['gw_fire_%d' % i] = bullets(i)
parts['gw_fire_gl'] = grenade()
parts['gw_hud_white'] = solid((255, 255, 255, 255))
n = Sheet(8, 62)                                 # the engine stretches it to the text: only what may be stretched
n.over(PANE, .52)
lines(n, 0, 62, 5)
m = Image.new('L', (8, 62), 0)
ImageDraw.Draw(m).rectangle((0, 0, 8, 2), fill=255)
ImageDraw.Draw(m).rectangle((0, 59, 8, 61), fill=255)
n.over((52, 56, 54), np.asarray(m) / 255)
n.over((122, 130, 126), (grid(8, 62)[1] == 0) * .7)
n.over((0, 0, 0), ((grid(8, 62)[1] == 61) | (grid(8, 62)[1] == 3)) * .6)
parts['gw_news_back'] = n.image()
n = Sheet(48, 62)                                # the lamp at its left end
n.over((58, 62, 60), (grid(48, 62)[0] < 3) * 1.)
lamps(n, 3, 5, 48, 57, .8, 40, 4, 'l')
parts['gw_news_stripe'] = n.image()
R = 368                                          # the ring around the minimap and the clock under it
parts['gw_hud_radar'] = shape(R, R, lambda d, k: (d.ellipse(k(R / 2 - 126, R / 2 - 126, R / 2 + 126, R / 2 + 126), outline=LIGHT + (180,), width=round(2.2 * Z * K)),
                                                  d.rounded_rectangle(k(R / 2 - 40, R - 47, R / 2 + 40, R - 21), 13 * Z * K, fill=BG + (165,))))
parts['gw_hud_me'] = shape(40, 52, lambda d, k: (d.polygon([tuple(k(*q)) for q in ((20, 3), (37, 48), (20, 38), (3, 48))], fill=(6, 8, 9, 230)),
                                              d.polygon([tuple(k(*q)) for q in ((20, 11), (31.5, 42), (20, 34.5), (8.5, 42))], fill=GOLD + (255,))))
parts['gw_hud_north'] = shape(280, 280, lambda d, k: d.arc(k(3, 3, 277, 277), 250, 290, fill=GOLD + (255,), width=round(4 * Z * K)))


def man(w, h, limbs, head):
    def f(d, k):
        for x0, y0, x1, y1, t in limbs:
            d.line(k(x0, y0, x1, y1), fill=LIGHT + (235,), width=round(t * Z * K))
            for x, y in ((x0, y0), (x1, y1)):
                d.ellipse(k(x - t / 2, y - t / 2, x + t / 2, y + t / 2), fill=LIGHT + (235,))
        d.ellipse(k(head[0] - 6, head[1] - 6, head[0] + 6, head[1] + 6), fill=LIGHT + (235,))
    return shape(w, h, f)


parts['gw_stance_stand'] = man(52, 62, [(26, 21, 26, 36, 10), (23, 38, 22, 57, 6), (29, 38, 30, 57, 6), (19, 21, 17, 36, 5), (33, 21, 35, 36, 5)], (26, 8))
parts['gw_stance_crouch'] = man(52, 62, [(25, 32, 21, 45, 10), (21, 47, 34, 44, 6), (34, 44, 33, 57, 6), (22, 48, 14, 57, 6), (29, 33, 39, 38, 5)], (28, 18))
parts['gw_stance_prone'] = man(52, 62, [(17, 51, 32, 53, 9), (32, 54, 47, 56, 6), (17, 53, 9, 57, 5)], (8, 46))
W, H = 380, 84                                   # a card of a point being captured; the clamps stick out by 8
CB = (26, 42, W - 52, 10)                        # its bar


def card(hot):
    s = Sheet(round(W * Z), round(H * Z))
    s.pic(pane_z(W - 16, H, .54, t=6, seed=21, cracks=((.93, .82, 62, 0),) if hot else (), lamp=1. if hot else 0,
                 lamp_box=tuple(v * Z for v in (7, 35, W - 23, 59))).image(), round(8 * Z))
    for x in (0, W - 16):
        m = Image.new('L', (s.w, s.h), 0)
        q = [(v[0] * Z, v[1] * Z) for v in ((x + 3, 30), (x + 12, 30), (x + 15, 33), (x + 15, 61), (x + 12, 64), (x + 3, 64), (x, 61), (x, 33))]
        ImageDraw.Draw(m).polygon(q, fill=255)
        metal(s, m, random.Random(x), 56, Z)
    if hot:
        halo(s, 15 * Z, 35 * Z, (W - 15) * Z, 59 * Z, .5, 12 * Z)
    rivets(s, [(v * Z, 47 * Z) for v in (7.5, W - 8.5)], 3 * Z)
    return over(s.image(), (CB[0], CB[1], track(CB[2], CB[3], 10)))


parts['gw_capture_card'], parts['gw_capture_card_hot'] = card(False), card(True)
parts['gw_capture_bar'] = seg(CB[2], CB[3], 10)
fade = Image.new('L', (256, 1))
fade.putdata([min(70, int((i / 255) ** .8 * 95)) for i in range(256)])
shade = Image.new('RGBA', (256, 8), (8, 10, 11, 0))
shade.putalpha(fade.resize((256, 8)))
parts['gw_menu_shade'] = shade
fade = Image.new('L', (1, 252))                  # under the text of the loading screen
fade.putdata([min(240, int((i / 251) ** 1.08 * 262)) for i in range(252)])
shade = Image.new('RGBA', (8, 252), (6, 8, 9, 0))
shade.putalpha(fade.resize((8, 252)))
parts['gw_load_shade'] = shade
parts['gw_load_bar'] = solid(GOLD + (255,))
MW, MH, ROW = 480, 554, 66                       # the panel of the main menu and a line of it, as drawn
MENU = .7                                        # and how much of that size it takes on the screen
u = 1.25
parts['gw_menu_panel'] = glass(round(MW * u), round(MH * u), .42, 13, True, u, ((.17, .10, 95, 0), (.90, .955, 170, 26)), seed=23, dirt=1., base=36).image()
s_ = Sheet(round((MW + 28) * u), round(78 * u))  # the chosen line: it lies over the text, so its middle is almost clear
xx, yy = grid(s_.w, s_.h)
box_ = [round(v * u) for v in (27, 9, MW + 1, 69)]
inside = (xx >= box_[0]) & (xx < box_[2]) & (yy >= box_[1]) & (yy < box_[3])
s_.over((168, 206, 198), inside * np.clip(1 - (yy - box_[1]) / (box_[3] - box_[1]), 0, 1) ** 1.6 * .24)
s_.over((150, 200, 190), inside * (yy < box_[1] + 1.5) * .7)
s_.over((0, 0, 0), inside * (yy >= box_[3] - 2) * .7)
lamps(s_, box_[0], box_[1] + 2, box_[2], box_[3] - 2, 1., 120 * u, 9 * u)
for x in (0, MW + 1):
    m = Image.new('L', (s_.w, s_.h), 0)
    ImageDraw.Draw(m).polygon([(v[0] * u, v[1] * u) for v in ((x + 5, 0), (x + 22, 0), (x + 27, 5), (x + 27, 73), (x + 22, 77), (x + 5, 77), (x, 73), (x, 5))], fill=255)
    metal(s_, m, random.Random(x), 56, u)
halo(s_, box_[0], box_[1], box_[2], box_[3], .6, 17 * u)
rivets(s_, [(v * u, 39 * u) for v in (13.5, MW + 14.5)], 4 * u)
parts['gw_menu_line'] = s_.image()
for s_, c in zip('ehtd', (LIGHT + (200,), GOLD + (255,), GOLD + (255,), LIGHT + (70,))):    # the arrow of a drop-down list
    im = Image.new('RGBA', (26 * K, 30 * K), c[:3] + (0,))
    ImageDraw.Draw(im).line([(6.5 * K, 12 * K), (13 * K, 18.5 * K), (19.5 * K, 12 * K)], fill=c, width=round(2 * K), joint='curve')
    parts['ui_inGame2_combobox_arrow_' + s_] = shrink(im, 26, 30)

sheet, at, row = Image.new('RGBA', (2048, 2048), BG + (0,)), [2, 2], 0
rows = []
for i, im in sorted(parts.items(), key=lambda p: -p[1].height):
    if at[0] + im.width + 2 > sheet.width:
        at, row = [2, at[1] + row + 2], 0
    sheet.paste(im, tuple(at))
    # one pixel less at each side of a plain colour, the neighbours must not shine through
    e, e2 = 2 if im.width == 8 else 0, 2 if im.size == (8, 8) else 0
    rows.append('\t\t<texture id="%s" x="%d" y="%d" width="%d" height="%d" />\n' % (i, at[0] + e, at[1] + e2, im.width - 2 * e, im.height - 2 * e2))
    at[0] += im.width + 2
    row = max(row, im.height)
bottom = at[1] + row
assert bottom <= 2048, bottom
os.makedirs(os.path.join(OUT, 'textures', 'ui'), exist_ok=True)
sheet.save(os.path.join(OUT, 'textures', 'ui', 'ui_gw_kit.dds'))


def write(path, text):
    p = os.path.join(OUT, 'configs', *path.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='cp1251', newline='\n') as f:
        f.write(text)


def source(path):
    for layer in reversed(LAYERS):
        p = os.path.join(layer, 'configs', *path.split('/'))
        if os.path.exists(p):
            return open(p, 'rb').read().decode('cp1251').replace('\r\n', '\n')
    raise SystemExit('no ' + path)


def once(s, pattern, new):
    s, n = re.subn(pattern, lambda m: new, s, count=1, flags=re.S)
    assert n == 1, pattern
    return s


write('ui/textures_descr/ui_gw_kit.xml', '<w>\n\t<file name="ui\\ui_gw_kit">\n%s\t</file>\n</w>\n' % ''.join(rows))


def box(x, y, w, h):
    return 'x="%.2f" y="%.2f" width="%.2f" height="%.2f"' % (x / KX, y / KY, w / KX, h / KY)


INK, GREY, ACC = 'r="236" g="240" b="236"', 'r="236" g="240" b="236" a="150"', 'r="236" g="176" b="60"'
GREYT = 'r="170" g="174" b="171"'                # grey where the alpha is driven by an animation


def text(font, col, align='l', body='', v='c'):
    return '<text font="%s" %s align="%s" vert_align="%s" complex_mode="0">%s</text>' % (font, col, align, v, body)


# ---- the battle screen
s = source('ui/maingame_16.xml')
s = once(s, r'<_auto_static.*?</_auto_static>', '\n    '.join('<auto_static %s stretch="1"><texture>gw_hud_tile</texture></auto_static>' % box(24 + 78 * i, 986, 70, 70) for i in range(4)))
for i in range(4):
    s = once(s, r'<quick_slot%d .*?</quick_slot%d>' % (i, i), '''<quick_slot%d %s stretch="1">
	    <counter %s format="x%%d">
			<window_name>counter</window_name>
	        %s
	    </counter>
    </quick_slot%d>''' % (i, box(24 + 78 * i + 12, 986 + 13, 48, 48), box(-6, 33, 58, 20), text('letterica16', INK, 'r'), i))
    s = once(s, r'<quick_slot%d_text .*?</quick_slot%d_text>' % (i, i), '<quick_slot%d_text %s>%s</quick_slot%d_text>'
             % (i, box(24 + 78 * i + 7, 988, 40, 20), text('letterica16', GREY, 'l', 'quick_use_str_%d' % (i + 1)), i))
for i, n in enumerate(('psy', 'radia', 'chem', 'wound', 'weight', 'health', 'power', 'rad')):
    s = once(s, r'<indicator_booster_%s x="\d+" y="\d+"' % n, '<indicator_booster_%s x="%d" y="705"' % (n, 330 + 32 * i))
PX, PY = 1920 - 24 - WW, 930                               # the panel of the weapon
hud = ['<hud_states x="0" y="0" width="1024" height="768" stretch="1" group_ammo_reserves="1">',
       ] + ['<indik_%s x="%d" y="236" width="29" height="33" stretch="1"/>' % (n, 24 + 36 * i) for i, n in enumerate(('rad', 'fire', 'psi', 'acid'))] + [
    '<back %s stretch="1"><texture>gw_hud_weapon</texture></back>' % box(PX, PY, WW, WH),
    '<static_weapon %s show="weapon">%s</static_weapon>' % (box(PX + 14, PY + 4, WW - 28, 20), text('letterica18', GREY)),
    '<static_fire_mode %s mode="icon" stretch="1">%s%s</static_fire_mode>' % (box(PX + WW - 14 - 96, PY + 43, 96, 32), text('letterica16', ACC, 'r'),
        ''.join('<mode_mapping text="%s" icon="gw_fire_%s"/>' % q for q in (('1', '1'), ('2', '2'), ('3', '3'), ('4', '3'), ('5', '3'), ('A', '4'), ('a', '4'), ('GL', 'gl')))),
    '''<static_ammo_adaptive %s separator="/" total_gap="4" low="0.25" empty="0">
			<clip_text x="0" y="0" width="60" height="36">%s</clip_text>
			<total_text %s>%s</total_text>
			<low_color r="226" g="96" b="80" a="255"/>
			<empty_color r="226" g="96" b="80" a="255"/>
		</static_ammo_adaptive>''' % (box(PX + 14, PY + 29, 180, 52), text('graffiti50', INK), box(60, 17, 110, 28), text('graffiti22', GREY)),
    '<static_ammo_name %s>%s</static_ammo_name>' % (box(PX + 110, PY + 24, WW - 124, 18), text('letterica16', GREY, 'r')),
    '<static_health %s>%s</static_health>' % (box(PX + 14, PY + 79, 90, 18), text('letterica16', GREY, 'l', 'gw_hud_health')),
    '<static_health_value %s>%s</static_health_value>' % (box(PX + 14 + BAR - 50, PY + 79, 50, 18), text('letterica16', INK, 'r')),
    '''<progress_bar_health %s horz="1" min="0" max="1" pos="0"><progress stretch="1"><texture r="%d" g="%d" b="%d">gw_hud_bar</texture></progress></progress_bar_health>'''
    % ((box(0, 100 - 79, BAR, 8),) + HEALTH),
    '<static_armor %s stretch="1"><texture>gw_hud_armor</texture>%s</static_armor>' % (box(PX + WW - 14 - BAR, PY + 100, BAR, 8),
        '<text x="0" y="%.2f" font="letterica16" %s align="l" vert_align="t" complex_mode="0">gw_hud_armor_name</text>' % (-22.4 / KY, GREY)),
    '<static_armor_value %s>%s</static_armor_value>' % (box(PX + WW - 14 - 50, PY + 79, 50, 18), text('letterica16', INK, 'r')),
    '<progress_bar_armor %s horz="1" min="0" max="1" pos="0"><progress stretch="1"><texture r="%d" g="%d" b="%d">gw_hud_bar</texture></progress></progress_bar_armor>'
    % ((box(PX + WW - 14 - BAR, PY + 100, BAR, 8),) + ARMOR),
    '<progress_bar_stamina %s horz="1" min="0" max="1" pos="0"><progress stretch="1"><texture r="236" g="240" b="236" a="210">gw_hud_white</texture></progress></progress_bar_stamina>'
    % box(PX + 14, PY + 113, WW - 28, 3),
    '<static_stance %s stretch="1" stand="gw_stance_stand" crouch="gw_stance_crouch" prone="gw_stance_prone"><texture>gw_stance_stand</texture></static_stance>' % box(PX - 62, PY + WH - 66, 52, 62),
    '</hud_states>']
s = once(s, r'<hud_states .*</hud_states>', '\n\t\t'.join(hud))
write('ui/maingame_16.xml', s)

# ---- minimap
write('ui/zone_map.xml', '''<window>
	<minimap>
		<level_frame x="0.1435" y="0.1435" width="0.2315" height="0.2315" stretch="1" alignment="c"/>
		<background width="%.4f" height="%.4f" stretch="1" alignment="c">
			<texture>gw_hud_radar</texture>
		</background>
		<clock_wnd x="0.5" y="%.4f" width="43" height="18" alignment="c">
			%s
		</clock_wnd>
		<compass x="0.5" y="0.5" width="%.2f" height="%.2f" heading="1" stretch="1" alignment="c">
			<texture>gw_hud_north</texture>
		</compass>
		<center width="10" height="13" alignment="c" stretch="1">
			<texture>gw_hud_me</texture>
		</center>
		<static_counter x="0.66" y="%.4f" width="24" height="18" alignment="c">
			<text_static width="24" height="18">
				%s
			</text_static>
		</static_counter>
	</minimap>
</window>
''' % (R / 1080, R / 1080, (R - 34) / R, text('letterica16', INK, 'c'), 280 / KX, 280 / KY, (R - 34) / R, text('letterica16', ACC, 'c')))

# ---- news: a card with a stripe, the engine fits the plate to the text
NEWS = '''<w>
	<back_static x="0" y="0" width="150" height="20" pad_x="8" pad_y="5" stretch="1"><texture>gw_news_back</texture></back_static>
	<stripe_static x="0" y="0" width="25.6" height="20" stretch="1"><texture>gw_news_stripe</texture></stripe_static>
	<icon_static x="10" y="5" width="46" height="28" stretch="1"/>
	<time_static x="63" y="4" width="35" height="14">
		<text font="letterica16" %s/>
	</time_static>
	<caption_static x="98" y="4" width="490" height="14">
		<text font="letterica16" %s/>
	</caption_static>
	<msg_static x="63" y="19" width="480" height="14" complex_mode="1">
		<text font="letterica16" %s/>
	</msg_static>
</w>
''' % (GREYT, ACC, INK)
write('ui/maingame_pda_msg.xml', NEWS)
write('ui/maingame_pda_msg_16.xml', NEWS)
s = source('ui/messages_window.xml')
s = once(s, r'<sp_log_list x="15" y="365" width="800" height="270" always_show_scroll="0" vert_interval="3"', '<sp_log_list x="12.8" y="380" width="800" height="306" always_show_scroll="0" vert_interval="4"')
write('ui/messages_window.xml', s)

# ---- capture of points and the health of a boss
s = source('ui/ui_custom_msgs.xml')
for i in (1, 2, 3):
    s = once(s, r'<cs_smart_capture_%d .*?</cs_smart_capture_%d>' % (i, i), '''<cs_smart_capture_%d %s stretch="1">
		<text font="letterica18" x="-14" y="8" %s align="r"/>
		<texture>gw_capture_card</texture>
	</cs_smart_capture_%d>''' % (i, box(1896 - W, 40 + (H + 8) * (i - 1), W, H), ACC, i))
write('ui/ui_custom_msgs.xml', s)
write('ui/ui_smart_capture_info.xml', '''<?xml version="1.0" encoding="windows-1251"?>
<window>
	<smart_capture %s horz="1" min="0" max="100">
		<progress stretch="1"><texture r="236" g="176" b="60">gw_capture_bar</texture></progress>
	</smart_capture>
	<status_text %s>%s</status_text>
	<status_text_2 %s>%s</status_text_2>
	<status_text_3 x="3000" y="0" width="100" height="20">%s</status_text_3>
</window>
''' % ((box(*CB),) + (box(26, 12, W - 110, 24), text('letterica18', INK), box(26, 57, W - 52, 20), text('letterica16', GREY), text('letterica16', GREY))))

# ---- main menu: shade at the right, the name, a plain list
s = source('ui/ui_mm_main_16.xml')
MX, MY = 1394, 336                               # the panel, in pixels of the screen


def menu_box(x, y, w, h):
    return box(x * MENU, y * MENU, w * MENU, h * MENU)


s = once(s, r'<auto_static x="100" y="0" width="819" height="768" stretch="1">.*?</auto_static>', """<auto_static x="470" y="0" width="554" height="768" stretch="1">
			<texture>gw_menu_shade</texture>
		</auto_static>
		<auto_static %s>
			%s
		</auto_static>
		<auto_static %s stretch="1">
			<texture>gw_menu_panel</texture>
		</auto_static>""" % (box(MX - 60, MY - 62, MW * MENU + 120, 50), text('graffiti32', INK, 'c', 'GLOBAL WAR'), box(MX, MY, MW * MENU, MH * MENU)))
s = once(s, r'<shniaga_wnd .*?</shniaga_wnd>', """<shniaga_wnd %s>
		<buttons_region %s always_show_scroll="0"/>
		<shniaga %s stretch="1">
			<texture>gw_menu_line</texture>
			<magnifire %s stretch="1" magnify="0">
				<y_offset>0</y_offset>
			</magnifire>
			<speed>120</speed>
		</shniaga>
	</shniaga_wnd>""" % (box(MX - 14 * MENU, MY + 46 * MENU, (MW + 28) * MENU, ROW * 7.2 * MENU), menu_box(27, 0, MW - 26, ROW * 7.2),
                              menu_box(0, -9, MW + 28, 78), menu_box(27, 6, MW - 26, ROW)))
s = once(s, r'<button h="24"/>', '<button h="%.2f"/>' % (ROW * MENU / KY))
s = re.sub(r'(<menu_(?!sound|network)\w+) btn_height="\d+" font="\w+"(?: a="255" r="255" g="255" b="255")?', r'\1 btn_height="%.2f" font="graffiti22" a="255" r="226" g="230" b="222"' % (ROW * MENU / KY), s)
s = once(s, r'<static_version .*?</static_version>', '''<static_version x="24" y="738" width="400" height="16">
		%s
	</static_version>''' % text('letterica16', GREY))
write('ui/ui_mm_main_16.xml', s)

# ---- no picture of a save: a calm plate instead of noise (textures/ui/gw_save_empty.dds: 128x128, made in the same layer)
s = source('ui/ui_mm_load_dlg_16.xml')
s = once(s, r'<texture width="128" height="128">ui\\ui_noise</texture>', r'<texture width="128" height="128">ui\gw_save_empty</texture>')     # 128 wide as the pictures of saves are: the script changes the file and keeps this frame
write('ui/ui_mm_load_dlg_16.xml', s)
_y, _x = np.mgrid[:128, :128] / 127.
_v = 1 - .45 * np.hypot(_x - .5, _y - .5)
_n = np.random.default_rng(3).normal(0, 1.2, (128, 128))
_a = np.dstack([np.clip(c * _v + _n, 0, 255) for c in (25, 28, 25)] + [np.full((128, 128), 255.)]).astype(np.uint8)
Image.fromarray(_a).save(os.path.join(OUT, 'textures', 'ui', 'gw_save_empty.dds'), pixel_format='DXT5')

# ---- fonts: the grunge one of the original for the names, Roboto for what has to be read
write('fonts.ltx', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gw_ui_fonts.ltx'), encoding='utf-8').read())

# ---- artefacts of the belt: a small row to the right of the quick slots
write('ui/ui_slot_hud.xml', '<w>\n\t<static_slot_back %s>\n%s\t</static_slot_back>\n</w>\n' % (box(344, 1010, 230, 46), ''.join(
    '\t\t<slot_%d %s stretch="1"><texture x="0" y="0" width="25" height="25">ui_hud_icon_artefact</texture></slot_%d>\n' % (i + 1, box(46 * i, 0, 44, 44), i + 1) for i in range(5))))

# ---- warnings at the right: the sign itself is coloured, on a dark tile
a = next(q for q in done if q.name == 'ui_actor_hint_wnd')
for sign in ('hunger', 'bloodloose', 'overweight', 'gunbroken', 'helmetbroken', 'armorbroken', 'radiation'):
    g = a.ids['ui_ingame2_circle_%s_green' % sign]
    mask = a.old.crop((g[0] + 4, g[1] + 4, g[0] + g[2] - 4, g[1] + g[3] - 4)).convert('L').point(lambda v: max(0, min(255, int((95 - v) * 5))))
    for state, col in (('green', LIGHT), ('yellow', GOLD), ('orange', (226, 140, 70)), ('red', RED)):
        q = a.ids.get('ui_ingame2_circle_%s_%s' % (sign, state))
        if q:
            im = rounded(q[2], q[3], 5, BG + (170,), col + (90,))
            top = Image.new('RGBA', im.size, col + (0,))
            top.paste(Image.merge('RGBA', [Image.new('L', mask.size, c) for c in col] + [mask]), (4, 4))
            a.put(q, Image.alpha_composite(im, top))

# ---- tabs of the PDA stand side by side
s = source('ui/pda_16.xml')
for i in range(6):
    s = once(s, r'<button x="%d" y="0" width="89"' % (156 + 78 * i), '<button x="%d" y="0" width="77"' % (156 + 78 * i))
s = s.replace('width="157" height="27" font="letterica16">pda_btn_quests', 'font="letterica16">pda_btn_quests')
s = s.replace('<texture a="100">ui_icons_PDA_tooltips', '<texture>ui_icons_PDA_tooltips')
write('ui/pda_16.xml', s)
write('ui/ui_sleep_dialog_16.xml', source('ui/ui_sleep_dialog_16.xml').replace('r="80" g="80" b="80"', 'r="165" g="168" b="165"'))
for name in ('pda_ranking_16', 'pda_contacts_new_16', 'stalkers_ranking_16'):   # the hint covers the text under it
    write('ui/%s.xml' % name, re.sub(r'<texture a="\d+">ui_icons_PDA_tooltips', '<texture>ui_icons_PDA_tooltips', source('ui/%s.xml' % name)))
s = source('ui/pda_tasks_16.xml')
s = re.sub(r'<t r="120" g="120" b="120"/>', '<t r="250" g="240" b="214"/>', s)
write('ui/pda_tasks_16.xml', s)

# ---- loading: the place on the whole screen, its name, a thin line and the advice (4:3 keeps the old window)
write('ui/ui_mm_loading_screen_16.xml', """<w>
	<background width="1024" height="768">
		<auto_static %s stretch="1"><texture>gw_load_shade</texture></auto_static>
	</background>
	<loading_logo x="0" y="0" width="1024" height="768" stretch="1" first="1"/>
	<loading_level %s>%s</loading_level>
	<loading_progress_background %s stretch="1"><texture a="60">gw_hud_white</texture></loading_progress_background>
	<loading_progress %s under_background="0"><texture>gw_load_bar</texture></loading_progress>
	<loading_stage %s>%s</loading_stage>
	<loading_header %s>%s</loading_header>
	<loading_tip_number %s>%s</loading_tip_number>
	<loading_tip %s complex_mode="1"><text font="letterica18" %s align="l" complex_mode="1"/></loading_tip>
</w>
""" % (box(0, 620, 1920, 460), box(96, 850, 1100, 56), text('graffiti50', INK), box(96, 918, 1728, 4), box(96, 918, 1728, 4), box(1124, 884, 700, 22), text('letterica16', GREY, 'r'),
       box(96, 938, 900, 24), text('letterica18', ACC), box(1424, 938, 400, 24), text('letterica16', GREY, 'r'), box(96, 966, 1300, 90), GREY))
