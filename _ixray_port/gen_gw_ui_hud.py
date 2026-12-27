# battle screen, news, capture cards, main menu, fonts: part of gen_gw_ui.py (uses its names)
# sizes are written in pixels of a 1920x1080 screen, the markup wants 1024x768 units
KX, KY, Z = 1.875, 1.40625, 1.5                  # Z: how much larger than on 1080p the pictures are
HEALTH, ARMOR = (206, 72, 62), (120, 160, 196)
parts = {}                                       # id -> picture


def shape(w, h, f):
    """f(draw, k): k turns pixels of a 1080p screen into those of the drawing"""
    k = Z * K
    im = Image.new('RGBA', (round(w * k), round(h * k)), LIGHT + (0,))
    f(ImageDraw.Draw(im), lambda *v: [x * k for x in v])
    return shrink(im, round(w * Z), round(h * Z))


def plate(w, h, radius, a=150, line=26):
    return shape(w, h, lambda d, k: d.rounded_rectangle(k(0, 0, w, h - .5), radius * Z * K, fill=BG + (a,), outline=LIGHT + (line,), width=round(1.2 * Z * K)))


def over(im, *more):
    for x, y, top in more:
        layer = Image.new('RGBA', im.size, top.getpixel((0, 0))[:3] + (0,))
        layer.paste(top, (round(x * Z), round(y * Z)))
        im = Image.alpha_composite(im, layer)
    return im


def pill(w, h, col):
    return shape(w, h, lambda d, k: d.rounded_rectangle(k(0, 0, w, h - .3), h * Z * K / 2, fill=col))


def solid(col):
    return Image.new('RGBA', (8, 8), col)


TRACK = LIGHT + (40,)
parts['gw_hud_weapon'] = over(plate(396, 152, 10, 158), (20, 126, pill(172, 7, TRACK)), (20, 139, pill(356, 3, TRACK)))
parts['gw_hud_armor'] = pill(166, 7, TRACK)
parts['gw_hud_tile'] = plate(70, 70, 8, 158)
parts['gw_hud_pip'] = shape(8, 28, lambda d, k: d.rounded_rectangle(k(0, 0, 8, 28), 2 * Z * K, fill=(255, 255, 255, 255)))
parts['gw_hud_white'] = solid((255, 255, 255, 255))
parts['gw_news_back'] = solid(BG + (165,))
parts['gw_news_stripe'] = solid(GOLD + (255,))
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
W, H = 356, 76                                   # a card of a point being captured
parts['gw_capture_card'] = over(plate(W, H, 10, 165), (14, 38, pill(W - 28, 6, TRACK)))
fade = Image.new('L', (256, 1))
fade.putdata([min(225, int((i / 255) ** .8 * 300)) for i in range(256)])
shade = Image.new('RGBA', (256, 8), (8, 10, 11, 0))
shade.putalpha(fade.resize((256, 8)))
parts['gw_menu_shade'] = shade
parts['gw_menu_line'] = over(shape(420, 44, lambda d, k: d.rounded_rectangle(k(0, 0, 420, 43.5), 6 * Z * K, fill=GOLD + (44,))),
                             (0, 0, shape(4, 44, lambda d, k: d.rounded_rectangle(k(0, 0, 4, 44), 2 * Z * K, fill=GOLD + (255,)))))

sheet, at, row = Image.new('RGBA', (1024, 2048), BG + (0,)), [2, 2], 0
lines = []
for i, im in sorted(parts.items(), key=lambda p: -p[1].height):
    if at[0] + im.width + 2 > sheet.width:
        at, row = [2, at[1] + row + 2], 0
    sheet.paste(im, tuple(at))
    # one pixel less at each side of a plain colour, the neighbours must not shine through
    e = 2 if im.size == (8, 8) else 0
    lines.append('\t\t<texture id="%s" x="%d" y="%d" width="%d" height="%d" />\n' % (i, at[0] + e, at[1] + e, im.width - 2 * e, im.height - 2 * e))
    at[0] += im.width + 2
    row = max(row, im.height)
bottom = at[1] + row
sheet = sheet.crop((0, 0, 1024, 512 if bottom <= 512 else 1024 if bottom <= 1024 else 2048))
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


write('ui/textures_descr/ui_gw_kit.xml', '<w>\n\t<file name="ui\\ui_gw_kit">\n%s\t</file>\n</w>\n' % ''.join(lines))


def box(x, y, w, h):
    return 'x="%.2f" y="%.2f" width="%.2f" height="%.2f"' % (x / KX, y / KY, w / KX, h / KY)


INK, GREY, ACC = 'r="236" g="240" b="236"', 'r="236" g="240" b="236" a="150"', 'r="214" g="178" b="92"'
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
PX, PY = 1500, 904                               # the panel of the weapon
hud = ['<hud_states x="0" y="0" width="1024" height="768" stretch="1" group_ammo_reserves="1">',
       ] + ['<indik_%s x="%d" y="236" width="29" height="33" stretch="1"/>' % (n, 24 + 36 * i) for i, n in enumerate(('rad', 'fire', 'psi', 'acid'))] + [
    '<back %s stretch="1"><texture>gw_hud_weapon</texture></back>' % box(PX, PY, WW, WH),
    '<static_weapon %s show="weapon">%s</static_weapon>' % (box(PX + 14, PY + 5, WW - 28, 20), text('letterica18', GREY)),
    '<static_fire_mode %s mode="icon" stretch="1">%s%s</static_fire_mode>' % (box(PX + WW - 14 - 96, PY + 43, 96, 32), text('letterica16', ACC, 'r'),
        ''.join('<mode_mapping text="%s" icon="gw_fire_%s"/>' % q for q in (('1', '1'), ('2', '2'), ('3', '3'), ('4', '3'), ('5', '3'), ('A', '4'), ('a', '4'), ('GL', 'gl')))),
    '''<static_ammo_adaptive %s separator="/" total_gap="4" low="0.25" empty="0">
			<clip_text x="0" y="0" width="60" height="36">%s</clip_text>
			<total_text %s>%s</total_text>
			<low_color r="226" g="96" b="80" a="255"/>
			<empty_color r="226" g="96" b="80" a="255"/>
		</static_ammo_adaptive>''' % (box(PX + 14, PY + 26, 180, 52), text('graffiti50', INK), box(60, 17, 110, 28), text('graffiti22', GREY)),
    '<static_ammo_name %s>%s</static_ammo_name>' % (box(PX + 110, PY + 24, WW - 124, 18), text('letterica16', GREY, 'r')),
    '<static_health %s>%s</static_health>' % (box(PX + 14, PY + 81, 90, 18), text('letterica16', GREY, 'l', 'gw_hud_health')),
    '<static_health_value %s>%s</static_health_value>' % (box(PX + 14 + BAR - 50, PY + 81, 50, 18), text('letterica16', INK, 'r')),
    '''<progress_bar_health %s horz="1" min="0" max="1" pos="0"><progress stretch="1"><texture r="%d" g="%d" b="%d">gw_hud_white</texture></progress></progress_bar_health>'''
    % ((box(0, 102 - 81, BAR, 6),) + HEALTH),
    '<static_armor %s stretch="1"><texture>gw_hud_armor</texture>%s</static_armor>' % (box(PX + WW - 14 - BAR, PY + 102, BAR, 6),
        '<text x="0" y="%.2f" font="letterica16" %s align="l" vert_align="t" complex_mode="0">gw_hud_armor_name</text>' % (-22.4 / KY, GREY)),
    '<static_armor_value %s>%s</static_armor_value>' % (box(PX + WW - 14 - 50, PY + 81, 50, 18), text('letterica16', INK, 'r')),
    '<progress_bar_armor %s horz="1" min="0" max="1" pos="0"><progress stretch="1"><texture r="%d" g="%d" b="%d">gw_hud_white</texture></progress></progress_bar_armor>'
    % ((box(PX + WW - 14 - BAR, PY + 102, BAR, 6),) + ARMOR),
    '<progress_bar_stamina %s horz="1" min="0" max="1" pos="0"><progress stretch="1"><texture r="236" g="240" b="236" a="210">gw_hud_white</texture></progress></progress_bar_stamina>'
    % box(PX + 14, PY + 114, WW - 28, 3),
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
	<stripe_static x="0" y="0" width="2.2" height="20" stretch="1"><texture>gw_news_stripe</texture></stripe_static>
	<icon_static x="8" y="5" width="46" height="28" stretch="1"/>
	<time_static x="61" y="4" width="35" height="14">
		<text font="letterica16" %s/>
	</time_static>
	<caption_static x="96" y="4" width="490" height="14">
		<text font="letterica16" %s/>
	</caption_static>
	<msg_static x="61" y="19" width="480" height="14" complex_mode="1">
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
		<text font="letterica18" x="-8" y="7" %s align="r"/>
		<texture>gw_capture_card</texture>
	</cs_smart_capture_%d>''' % (i, box(1896 - W, 40 + (H + 8) * (i - 1), W, H), ACC, i))
write('ui/ui_custom_msgs.xml', s)
write('ui/ui_smart_capture_info.xml', '''<?xml version="1.0" encoding="windows-1251"?>
<window>
	<smart_capture %s horz="1" min="0" max="100">
		<progress stretch="1"><texture r="214" g="178" b="92">gw_hud_white</texture></progress>
	</smart_capture>
	<status_text %s>%s</status_text>
	<status_text_2 %s>%s</status_text_2>
	<status_text_3 x="3000" y="0" width="100" height="20">%s</status_text_3>
</window>
''' % (box(14, 38, W - 28, 6), box(14, 8, W - 90, 24), text('letterica18', INK), box(14, 49, W - 28, 20), text('letterica16', GREY), text('letterica16', GREY)))

# ---- main menu: shade at the right, the name, a plain list
s = source('ui/ui_mm_main_16.xml')
s = once(s, r'<auto_static x="100" y="0" width="819" height="768" stretch="1">.*?</auto_static>', '''<auto_static x="470" y="0" width="554" height="768" stretch="1">
			<texture>gw_menu_shade</texture>
		</auto_static>
		<auto_static x="696" y="196" width="300" height="18">
			%s
		</auto_static>
		<auto_static x="695" y="214" width="320" height="44">
			%s
		</auto_static>
		<auto_static x="696" y="262" width="300" height="18">
			%s
		</auto_static>''' % (text('letterica18', ACC, 'l', 'S.T.A.L.K.E.R.'), text('graffiti50', INK, 'l', 'GLOBAL WAR'), text('letterica18', GREY, 'l', 'gw_menu_sub')))
s = once(s, r'<shniaga_wnd .*?</shniaga_wnd>', '''<shniaga_wnd x="690" y="306" width="300" height="300">
		<buttons_region x="0" y="0" width="260" height="300" always_show_scroll="0"/>
		<shniaga x="0" y="0" width="224" height="31" stretch="1">
			<texture>gw_menu_line</texture>
			<magnifire x="0" y="0" width="224" height="31" stretch="1" magnify="0">
				<y_offset>0</y_offset>
			</magnifire>
			<speed>120</speed>
		</shniaga>
	</shniaga_wnd>''')
s = once(s, r'<button h="24"/>', '<button h="31"/>')
s = re.sub(r'(<menu_(?!sound|network)\w+) btn_height="\d+" font="\w+"(?: a="255" r="255" g="255" b="255")?', r'\1 btn_height="31" font="graffiti22" align="l" text_x="12" a="255" r="236" g="240" b="236"', s)
s = once(s, r'<static_version .*?</static_version>', '''<static_version x="24" y="738" width="400" height="16">
		%s
	</static_version>''' % text('letterica16', GREY))
write('ui/ui_mm_main_16.xml', s)

# ---- no picture of a save: a calm plate instead of noise
s = source('ui/ui_mm_load_dlg_16.xml')
s = once(s, r'<texture width="128" height="128">ui\\ui_noise</texture>', '<texture>gw_news_back</texture>')
write('ui/ui_mm_load_dlg_16.xml', s)

# ---- fonts: the grunge one becomes bold Roboto, a little smaller, it is wider
s = source('fonts.ltx')
s = once(s, r'name     = Graffiti1CTT', 'name     = RobotoCondensed\nopentype = true\nstyle    = bold\nletter_spacing = 0.3')
for old, new in ((19, 18), (22, 21), (32, 30), (50, 48), (40, 38)):
    s, n = re.subn(r'(\]:font_graffiti\nsize\s*=\s*)%d\b' % old, r'\g<1>%d' % new, s)
    assert n == 1, old
write('fonts.ltx', s)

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
