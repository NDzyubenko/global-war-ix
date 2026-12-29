# One look for every window: dirty lined glass in dark metal with warm lamps, after the main menu of Call of Pripyat
# (drawn by gen_gw_ui_glass.py; what is plain, thin lines and strips, is drawn here).
# Every atlas of the interface is repainted in place: the same files, ids and rectangles, so the markup of the
# windows stays valid. Goes into the top layer 40_gw_ui; the HUD and the fonts are done by gen_gw_ui_hud.py.
# usage: python gen_gw_ui.py <ixr_addons folder> <base gamedata> <40_gw_ui layer>
import os, re, sys
from collections import defaultdict
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ADDONS, BASE, OUT = sys.argv[1:4]
K = 4                                            # supersampling
BG, LIGHT, GOLD, RED = (14, 17, 18), (236, 240, 236), (236, 176, 60), (226, 96, 80)
LAYERS = [BASE] + [os.path.join(ADDONS, d) for d in sorted(os.listdir(ADDONS)) if os.path.join(ADDONS, d) != os.path.normpath(OUT)
                   and not d.startswith('40_')]


def effective(sub, ext):
    """relative path -> file of the highest layer"""
    r = {}
    for layer in LAYERS:
        base = os.path.join(layer, sub)
        for root, _, files in os.walk(base, followlinks=True):
            for f in files:
                if f.lower().endswith(ext):
                    p = os.path.join(root, f)
                    r[os.path.relpath(p, base).replace('\\', '/').lower()] = p
    return r


def num(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


rects = defaultdict(dict)                        # atlas -> id -> (x, y, w, h)
for p in effective('configs/ui/textures_descr', '.xml').values():
    s = re.sub(r'<!--.*?-->', '', open(p, 'rb').read().decode('cp1251', 'replace'), flags=re.S)
    for name, body in re.findall(r'<file\s+name="([^"]+)"[^>]*>(.*?)</file>', s, re.S):
        for t in re.findall(r'<texture\s+([^>]*?)/?>', body):
            a = dict(re.findall(r'(\w+)="([^"]*)"', t))
            r = tuple(num(a.get(k)) for k in ('x', 'y', 'width', 'height'))
            if a.get('id') and r[2] > 0 and r[3] > 0:
                rects[re.sub(r'^ui/', '', name.lower().replace('\\', '/'))][a['id'].lower()] = r
textures = effective('textures/ui', '.dds')


def rounded(w, h, radius=8, fill=BG + (232,), line=LIGHT + (34,), lw=1.0, corners=None):
    """a plate of w x h pixels"""
    im = Image.new('RGBA', (w * K, h * K), (fill if fill[3] or not line else line)[:3] + (0,))
    r = min(radius, w / 2 - 0.01, h / 2 - 0.01)
    corners = corners or (True,) * 4
    d = ImageDraw.Draw(im)
    if fill[3]:
        d.rounded_rectangle([0, 0, w * K - 1, h * K - 1], r * K, fill=fill, corners=corners)
    if line and line[3]:
        top = Image.new('RGBA', im.size, line[:3] + (0,))
        ImageDraw.Draw(top).rounded_rectangle([0, 0, w * K - 1, h * K - 1], r * K, outline=line, width=max(1, round(lw * K)), corners=corners)
        im = Image.alpha_composite(im, top)
    return shrink(im, w, h)


def shrink(im, w, h):
    """keeps the colour of the transparent pixels: no dark rims after filtering"""
    a = im.getchannel('A').resize((w, h), Image.BOX)
    small = im.convert('RGBa').resize((w, h), Image.BOX).convert('RGBA')
    flat = Image.new('RGBA', (w, h), im.getpixel((w * K // 2, h * K // 2))[:3] + (0,))
    small = Image.composite(small, flat, a.point(lambda v: 255 if v else 0))
    small.putalpha(a)
    return small


class Atlas:
    def __init__(self, name):
        self.name, self.ids = name, rects[name]
        self.old = Image.open(textures[name + '.dds']).convert('RGBA')
        self.im = self.old.copy()
        self.used = set()

    def get(self, i):
        self.used.add(i)
        return self.ids.get(i.lower())

    def put(self, r, pic):
        self.im.paste(pic, (r[0], r[1]))

    def box(self, i, **kv):
        r = self.get(i)
        if r:
            self.put(r, rounded(r[2], r[3], **kv))
        return r

    def clear(self, x, y, w, h):
        self.im.paste((0, 0, 0, 0), (x, y, x + w, y + h))

    def spot(self, i, level=60):
        """where the picture really is inside the rectangle of an id"""
        r = self.get(i)
        if not r:
            return None, None
        b = self.old.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])).getchannel('A').point(lambda v: 255 if v > level else 0).getbbox()
        return r, b

    def frame(self, base, **kv):
        """nine pieces"""
        P = {s: self.get(base + '_' + s) for s in ('lt', 't', 'rt', 'l', 'back', 'r', 'lb', 'b', 'rb')}
        if not (P['lt'] and P['rb'] and P['back']):
            return
        lw, tw, rw = P['lt'][2], P['t'][2], P['rt'][2]
        th, mh, bh = P['lt'][3], P['l'][3], P['lb'][3]
        mh2 = max(mh, P['back'][3])
        tw2 = max(tw, P['back'][2])
        im = rounded(lw + tw2 + rw, th + mh2 + bh, **kv)
        at = {'lt': (0, 0), 't': (lw, 0), 'rt': (lw + tw2, 0), 'l': (0, th), 'back': (lw, th), 'r': (lw + tw2, th),
              'lb': (0, th + mh2), 'b': (lw, th + mh2), 'rb': (lw + tw2, th + mh2)}
        for s, (x, y) in at.items():
            r = P[s]
            if r:
                self.put(r, im.crop((x, y, x + r[2], y + r[3])))

    def strip(self, base, vertical=False, pad=0, **kv):
        """begin, middle, end"""
        b, m, e = (self.get(base + '_' + s) for s in ('b', 'back', 'e'))
        if not (b and m and e):
            return
        k, o = (3, 2) if vertical else (2, 3)
        size = [0, 0]
        size[k - 2] = b[k] + m[k] + e[k]
        size[o - 2] = max(b[o], m[o], e[o])
        im = Image.new('RGBA', size, BG + (0,))
        im.paste(rounded(size[0] - (2 * pad if vertical else 0), size[1] - (0 if vertical else 2 * pad), **kv), (pad, 0) if vertical else (0, pad))
        at = 0
        for r in (b, m, e):
            box = (0, at, r[2], at + r[3]) if vertical else (at, 0, at + r[2], r[3])
            self.put(r, im.crop(box))
            at += r[k]

    def button(self, base, r=5, inset=(0, 0), active='e'):
        """e - normal, h - under the cursor, t - pressed or chosen, d - disabled (a tab: chosen)"""
        for s in 'tdhe' if active != 't' else 'dhte':       # when two states share a place, the later look wins
            q = self.get('%s_%s' % (base, s))
            if q and q[2] > 12:
                self.state(q, s, r, inset)

    def state(self, q, s, r=5, inset=(0, 0)):
        look = {'e': (LIGHT + (20,), LIGHT + (44,)), 'h': (GOLD + (56,), GOLD + (170,)),
                't': (GOLD + (96,), GOLD + (230,)), 'd': (LIGHT + (8,), LIGHT + (18,))}[s]
        im = Image.new('RGBA', q[2:], BG + (0,))
        w, h = q[2] - 2 * inset[0], q[3] - 2 * inset[1]
        plate = rounded(w, h, r, BG + (190,), None)
        top = rounded(w, h, r, *look)
        im.paste(Image.alpha_composite(plate, top), inset)
        self.put(q, im)

    def draw(self, r, f):
        """free drawing over a rectangle, coordinates in its pixels"""
        im = Image.new('RGBA', (r[2] * K, r[3] * K), LIGHT + (0,))
        f(ImageDraw.Draw(im), lambda *v: [x * K for x in v])
        cur = self.im.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))
        self.put(r, Image.alpha_composite(cur, shrink(im, r[2], r[3])))

    def arrow(self, i, way, state=None, back=True):
        r = self.get(i)
        if not r:
            return
        s = state or i[-1]
        self.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
        if back:
            self.state(r, s, 4)
        c = {'e': LIGHT + (200,), 'h': GOLD + (255,), 't': GOLD + (255,), 'd': LIGHT + (70,)}[s]
        n = min(r[2], r[3]) * 0.24
        cx, cy = r[2] / 2, r[3] / 2
        p = {'up': [(-1, .5), (0, -.6), (1, .5)], 'down': [(-1, -.5), (0, .6), (1, -.5)],
             'left': [(.5, -1), (-.6, 0), (.5, 1)], 'right': [(-.5, -1), (.6, 0), (-.5, 1)]}[way]
        self.draw(r, lambda d, k: d.line([(k(cx + x * n)[0], k(cy + y * n)[0]) for x, y in p], fill=c, width=int(1.7 * K), joint='curve'))

    def check(self, base, size=16):
        """a box and a tick; the place of the box is taken from the old picture"""
        for s in 'dthe':
            r, b = self.spot('%s_%s' % (base, s))
            if not r:
                continue
            _, common = self.spot(base + '_e')
            b = common or b or (0, 0, r[2], r[3])
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            n = min(size, r[2], r[3]) / 2 - 0.5
            self.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
            on = s == 't'

            def f(d, k):
                d.rounded_rectangle(k(cx - n, cy - n, cx + n, cy + n), 3.5 * K, fill=GOLD + (255,) if on else BG + (215,),
                                    outline=(GOLD if on or s == 'h' else LIGHT) + (255 if on else 190 if s == 'h' else 110 if s == 'e' else 50,), width=int(1.3 * K))
                if on:
                    d.line([(k(cx - n * .5)[0], k(cy + n * .02)[0]), (k(cx - n * .1)[0], k(cy + n * .45)[0]), (k(cx + n * .55)[0], k(cy - n * .4)[0])],
                           fill=BG + (255,), width=int(2 * K), joint='curve')
            self.draw(r, f)

    def save(self):
        p = os.path.join(OUT, 'textures', 'ui', self.name + '.dds')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        self.im.save(p)


old_rounded = rounded
for part in ('gen_gw_ui_icons.py', 'gen_gw_ui_glass.py'):
    part = os.path.join(os.path.dirname(os.path.abspath(__file__)), part)
    exec(compile(open(part, encoding='utf-8').read(), part, 'exec'))
done = []


def atlas(name):
    a = Atlas(name)
    done.append(a)
    return a


GLASS = dict(fill=BG + (176,), line=LIGHT + (30,))
DEEP = dict(fill=(8, 10, 11, 150), line=LIGHT + (26,))
CLEAR = dict(fill=BG + (0,), line=LIGHT + (40,))
WINDOW = dict(radius=12, fill=BG + (240,), line=LIGHT + (40,))


# ------------------------------------------------------------------ menus and settings
a = atlas('ui_actor_multiplayer_game_menu')
for i in ('ui_ingame2_main_window', 'ui_ingame2_main_window_small'):
    a.box(i, **WINDOW)
a.box('ui_ingame2_picture_window', radius=8, **DEEP)
a.frame('ui_ingame2_listbox', radius=8, **DEEP)
for i in ('ui_ingame2_checkbox_2', 'ui_new_game_btn_checkbox', 'ui_radio', 'ui_ingame2_checkbox'):
    a.check(i, 17)
for i in ('ui_ingame2_text_leyer', 'ui_ingame2_text_leyer_1'):
    a.box(i, radius=4, fill=LIGHT + (14,), line=None)
a.strip('ui_ingame2_edit_box', radius=5, **DEEP)
a.strip('ui_ingame2_edit_box_1', radius=5, **DEEP)
a.strip('ui_ingame2_edit_box_2', radius=5, **DEEP)
a.strip('ui_ingame2_empty_frame', vertical=True, radius=8, **DEEP)
a.button('ui_ingame2_button')
for way in ('left', 'right', 'up', 'down'):
    a.arrow('ui_ingame2_arrow_' + way, way, 'e', back=False)
for s in 'dteh':
    a.arrow('ui_ingame2_arrow_button_' + s, 'down')
    a.arrow('ui_ingame2_spin_box_button_top_' + s, 'up', back=False)
    a.arrow('ui_ingame2_spin_box_button_bottom_' + s, 'down', back=False)
a.strip('ui_ingame2_combobox_line', radius=4, fill=GOLD + (50,), line=None)
a.strip('ui_ingame2_combobox_linetext', radius=4, **DEEP)
a.strip('ui_ingame2_spin_box', radius=4, **DEEP)
for s in 'dteh':                                 # the spin's arrows lie over its strip
    a.arrow('ui_ingame2_spin_box_button_top_' + s, 'up', back=False)
    a.arrow('ui_ingame2_spin_box_button_bottom_' + s, 'down', back=False)

a = atlas('ui_actor_hint_wnd')
a.frame('ui_ingame2_hint_wnd_main_window', radius=9, fill=BG + (236,), line=LIGHT + (46,))
a.box('ui_ingame2_opt_main_window', **WINDOW)
a.box('ui_ingame2_opt_buttons_frame', radius=8, **DEEP)
for i in ('ui_ingame2_mp_bigbuttone', 'ui_ingame2_mp_bigbuttone_nodowncorner', 'ui_ingame2_mp_bigbuttone_noupcorner'):
    a.button(i, 6)
a.button('ui_ingame2_opt_button_1', 6)
a.button('ui_ingame2_opt_button_2', 6)
a.arrow('ui_ingame2_mp_buyscreen_back_button_t', 'left')
a.arrow('ui_ingame2_mp_buyscreen_back_button_e', 'left')
for i in ('ui_ingame2_mp_buyscreen_priceinfo_screen', 'ui_ingame2_mp_buyscreen_depositinfo_screen', 'ui_ingame2_mp_buyscreen_save_buttone_background_panel',
          'ui_ingame2_mp_buyscreen_save_buttone_background_panel_nocorner'):
    a.box(i, radius=6, **DEEP)
r = a.get('ui_ingame2_opt_slider_bar_back')
a.im.paste(LIGHT + (0,), (38, 739, 275, 755))
a.draw((38, 739, 237, 16), lambda d, k: d.rounded_rectangle(k(0, 6.5, 237, 9.5), 1.5 * K, fill=LIGHT + (70,)))
r = a.get('ui_ingame2_opt_slider_box_e')
if r:
    a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
    knob = Sheet(round(r[2] * SCREEN[0]), round(r[3] * SCREEN[1]))
    lit(knob, knob.w / 2, knob.h / 2, 7, True, .6)
    a.put(r, fit(knob.image(), r[2], r[3]))
for i in ('ui_ingame2_hint_wnd_information', 'ui_ingame2_hint_wnd_properties', 'ui_ingame2_hint_wnd_upgrades'):
    r = a.get(i)
    if r:
        a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
        a.draw(r, lambda d, k: d.line(k(0, 3.5, r[2], 3.5), fill=LIGHT + (50,), width=K))

a = atlas('ui_actor_multiplayer_background')
a.frame('ui_ingame2_servers_list_frame', radius=2, **DEEP)
a.strip('ui_ingame2_servers_list_button', radius=2, fill=LIGHT + (20,), line=None)

a = atlas('ui_actor_sleep_screen')
a.box('ui_ingame2_message_box', **WINDOW)
a.box('ui_save_load_back', radius=8, **DEEP)
a.box('ui_ingame2_panorama_window', radius=8, fill=BG + (0,), line=LIGHT + (60,))
r = a.get('ui_ingame2_marker')                   # the hour the player wakes up at
a.im.paste(GOLD + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
a.draw(r, lambda d, k: d.rectangle(k(r[2] / 2 - 1.5, 2, r[2] / 2 + 1.5, r[3] - 2), fill=GOLD + (235,)))
for i in ('ui_ingame2_weapon_highlighter', 'ui_ingame2_helmet_highlighter', 'ui_ingame2_quick_item_highlighter', 'ui_ingame2_artefakt_highlighter',
          'ui_ingame2_armor_highlighter', 'ui_ingame2_detector_highlighter'):
    a.box(i, radius=5, fill=GOLD + (34,), line=GOLD + (150,))

a = atlas('ui_actor_widescreen_sidepanels_1')
a.box('ui_ingame2_screen_4', **WINDOW)
r = a.box('ui_ingame2_screen_2', **WINDOW)
if r:                                            # list on the left, picture and buttons on the right
    for x, y, w, h in ((27, 77, 252, 300), (285, 77, 329, 300)):
        a.put((r[0] + x, r[1] + y), Image.alpha_composite(a.im.crop((r[0] + x, r[1] + y, r[0] + x + w, r[1] + y + h)), rounded(w, h, 8, **DEEP)))

a = atlas('new_game/ui_new_game_popup')
a.box('ui_new_game_popup_icon', **WINDOW)
a.box('ui_new_game_popup_faction', **WINDOW)
a.box('ui_new_game_black_back', radius=0, fill=(4, 6, 7, 242), line=None)
for s in 'dteh':                                 # lies over a portrait: only an edge
    r = a.get('ui_new_game_btn_icon_' + s)
    if r:
        a.put(r, rounded(r[2], r[3], 3, GOLD + (0,), (GOLD + (240,)) if s in 'ht' else LIGHT + (50,), 2 if s in 'ht' else 1))

a = atlas('ui_actor_main_menu2')
a.clear(0, 0, 1024, 1024)

a = atlas('ui_settings_panel')
a.box('ui_settings_panel', **WINDOW)
r = a.get('ui_settings_panel_horiz_line')
if r:
    a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
    a.draw(r, lambda d, k: d.line(k(0, r[3] / 2, r[2], r[3] / 2), fill=LIGHT + (50,), width=K))

a = atlas('ui_actor_dialog_screen')
r = a.get('ui_ingame2_dialog_main_window')
if r:                                            # the talk above, the answers below
    a.clear(*r)
    a.put((r[0] + 12, r[1] + 14), rounded(612, 494, 12, BG + (226,), LIGHT + (36,)))
    a.put((r[0] + 12, r[1] + 518), rounded(612, 226, 12, BG + (226,), LIGHT + (36,)))

a = atlas('ui_custom_elements')
a.box('ui_custom_elements_progress_bar_bg', radius=6, fill=BG + (190,), line=LIGHT + (40,))
r = a.get('ui_custom_elements_progress_bar')
a.put(r, segments(r[2], r[3], 10, gap=2))

# ------------------------------------------------------------------ PDA
a = atlas('ui_actor_pda')
r = a.get('ui_ingame2_pda_texture')
body = glass(1536, 1080, .80, 24, True, cracks=((.93, .90, 150, 0), (.02, .62, 90, 0)), seed=5, dirt=.6)
a.put(r, fit(body.image(), r[2], r[3]))
a.im.paste(BG + (0,), (0, 28, 96, 63))           # the strips behind the tabs, with all their old edges
a.im.paste(LIGHT + (0,), (18, 231, 108, 238))
for b in ('ui_ingame2_pda_buttons_leftside', 'ui_ingame2_pda_buttons_rightside', 'ui_ingame2_pda_ranking_center_caption'):
    a.strip(b, radius=0, fill=BG + (0,), line=None)
for part in ('lt', 't', 'rt', 'l', 'back', 'r', 'lb', 'b', 'rb', 'e'):    # its pieces overlap: one plain tone, no edges
    r = a.get('ui_ingame2_pda_buttons_background_' + part)
    if r:
        a.im.paste(BG + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
for s in 'eht':
    r = a.get('ui_ingame2_pda_offline_' + s)
    a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
    pic = rounded(r[2] - 2, r[3] - 2, 7, *((GOLD + (56,), GOLD + (170,)) if s != 'e' else (LIGHT + (14,), LIGHT + (44,))))
    stamp(pic, 'power', pic.width / 2, pic.height / 2, 17, 17, GOLD + (255,) if s != 'e' else LIGHT + (200,))
    a.put((r[0] + 1, r[1] + 1), pic)
for part in ('b', 'back', 'e', 'line'):
    r = a.get('ui_ingame2_pda_map_devider_' + part)
    a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
    a.im.paste(LIGHT + (40,), (r[0], r[1] + 1, r[0] + r[2], r[1] + 2))
a.button('ui_ingame2_pda_button', 6, (3, 0), active='t')
a.button('ui_ingame2_pda_smallbutton', 5)
for s, on in (('e', False), ('t', True)):        # a filter: its lamp is on or off
    a.state(a.get('ui_ingame2_pda_smallbutton_' + s), 'e', 5, bulb=on)
a.frame('ui_ingame2_pda_ranking_icon_over', radius=4, fill=GOLD + (18,), line=GOLD + (150,))
for i in ('ui_ingame2_pda_missionlist_button_leftside', 'ui_ingame2_pda_smallbuttons_rightside'):
    a.box(i, radius=4, fill=BG + (0,), line=None)
a.strip('ui_ingame2_pda_missionlist_button_rightside', radius=3, fill=BG + (0,), line=None)
a.strip('ui_ingame2_pda_missionlist_button_e', radius=4, fill=LIGHT + (16,), line=LIGHT + (36,))
a.strip('ui_ingame2_pda_missionlist_button_ht', radius=4, fill=GOLD + (80,), line=GOLD + (210,))
for s in 'dteh':
    a.arrow('ui_ingame2_pda_filtr_arrow_left_' + s, 'left')
    a.arrow('ui_ingame2_pda_filtr_arrow_right_' + s, 'right')
a.strip('ui_ingame2_pda_map_background', vertical=True, radius=8, fill=(18, 22, 23, 150), line=LIGHT + (24,))
a.strip('ui_ingame2_pda_map_frame', vertical=True, radius=8, fill=BG + (0,), line=LIGHT + (40,))
a.strip('ui_ingame2_pda_map_scrollbar_vertical_bckgrnd', vertical=True, pad=5, radius=3, fill=LIGHT + (20,), line=None)
a.strip('ui_ingame2_pda_map_scrollbar_horisontal_bckgrnd', pad=5, radius=3, fill=LIGHT + (20,), line=None)
for s, c in (('e', LIGHT + (120,)), ('h_t', GOLD + (255,))):
    a.strip('ui_ingame2_pda_map_scrollbar_horisontal_box_' + s, pad=3, radius=3, fill=c, line=None)
    a.strip('ui_ingame2_pda_map_scrollbar_vertical_box_' + s, vertical=True, pad=3, radius=3, fill=c, line=None)
for kind, ways in (('horisontal', ('left', 'right')), ('vertical', ('top', 'bottom'))):
    for way in ways:
        w = {'top': 'up', 'bottom': 'down'}.get(way, way)
        a.arrow('ui_ingame2_pda_map_scrollbar_%s_%s_arrow_e' % (kind, way), w, 'e', back=False)
        a.arrow('ui_ingame2_pda_map_scrollbar_%s_%s_arrow_h_t' % (kind, way), w, 'h', back=False)

a = atlas('ui_pda2_noice')
r = a.get('ui_pda2_noice')
a.im.paste(LIGHT + (0,), (max(0, r[0] - 3), max(0, r[1] - 3), r[0] + r[2] + 3, r[1] + r[3] + 3))

a = atlas('ui_pda2')
for i, h in (('ui_pda2_caption', 48),):
    a.box(i, radius=8, **DEEP)
r = a.get('ui_pda2_fr_delimiter_fraction')
if r:
    a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
    a.draw(r, lambda d, k: d.line(k(0, r[3] / 2, r[2], r[3] / 2), fill=LIGHT + (46,), width=K))
a.strip('ui_pda2_fr', vertical=True, radius=8, fill=(18, 22, 23, 150), line=LIGHT + (24,))

# ------------------------------------------------------------------ common parts: message boxes, scrolls, old buttons
a = atlas('ui_common')
a.box('ui_frame_error', **WINDOW)
a.box('ui_menu_options_dlg', **WINDOW)
for i in ('ui_tablist_textbox',):
    a.frame(i, radius=9, fill=BG + (150,), line=LIGHT + (36,))
a.frame('ui_icons_pda_tooltips', radius=9, fill=BG + (240,), line=LIGHT + (46,))
a.frame('ui_icons_pda_dialog', radius=9, fill=BG + (220,), line=LIGHT + (40,))
a.frame('ui_icons_pda_dialog_frame', radius=2, **DEEP)
for i in ('ui_linetext_e', 'ui_linetextsmall_e', 'ui_linetext_d', 'ui_linetextsmall_d'):
    a.strip(i, radius=5, fill=(8, 10, 11, 150 if i.endswith('e') else 90), line=LIGHT + (40 if i.endswith('e') else 20,))
a.strip('ui_cb_listline', radius=3, fill=GOLD + (50,), line=None)
for i in ('ui_listline2', 'ui_listline3'):
    a.strip(i, radius=3, fill=GOLD + (46,), line=None)
for s, k in (('e', 'e'), ('h', 'h'), ('t', 't'), ('o', 't')):
    c = {'e': LIGHT + (18,), 'h': GOLD + (56,), 't': GOLD + (96,)}[k]
    a.strip('ui_table_button_' + s, radius=4, fill=c, line=None)
for i in ('ui_button_ordinary', 'ui_button_main01', 'ui_button_main02', 'ui_button_main03', 'ui_button_tablist'):
    a.button(i, 6)
for way in ('left', 'right', 'up', 'down'):
    for s in 'dteh':
        a.arrow('ui_button_arrow_%s_%s' % (way, s), way)
a.strip('ui_scroll_back', vertical=True, pad=5, radius=0, fill=LIGHT + (20,), line=None)
a.strip('ui_scroll_box', vertical=True, pad=5, radius=0, fill=LIGHT + (110,), line=None)
a.arrow('ui_scroll_btn_up', 'up', 'e', back=False)
a.arrow('ui_scroll_btn_down', 'down', 'e', back=False)
for i in ('ui_options_tv', 'ui_options_rust_01', 'ui_options_rust_02', 'ui_options_rust_03', 'ui_options_rust_04', 'ui_options_rust_05', 'ui_options_rust_06'):
    r = a.get(i)
    if r:
        a.im.paste(LIGHT + (0,), (r[0], r[1], r[0] + r[2], r[1] + r[3]))
a.check('ui_pda_checker', 14)
for part in ('gen_gw_ui_inv.py', 'gen_gw_ui_hud.py'):
    part = os.path.join(os.path.dirname(os.path.abspath(__file__)), part)
    exec(compile(open(part, encoding='utf-8').read(), part, 'exec'))

for a in done:
    a.save()
print('gen_gw_ui: %d atlases, %d parts' % (len(done), sum(len([i for i in a.used if i.lower() in a.ids]) for a in done)))
with open(os.path.join(OUT, 'addon.init'), 'w', newline='\n') as f:
    f.write('name: gw_ui\ndepends:\n  - ixray_core\n')
