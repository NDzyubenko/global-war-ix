# Own health / stamina / armor HUD for GW (the user didn't like GW's red strip; IX's own HUD needs
# CoP's original UI textures). Draws a small texture atlas and rewrites GW's maingame_16.xml
# <hud_states> bars to use it. hud_states is stretched over 1024x768, so on 16:9 one virtual unit is
# 1.875 px across and 1.40625 px down: the art is drawn in screen pixels and placed with that scale.
# usage: gen_hud.py <GW gamedata> <layer dir>
import os, re, sys
from PIL import Image, ImageDraw

GW, OUT = sys.argv[1], sys.argv[2]
SX, SY = 1920 / 1024.0, 1080 / 768.0

PANEL = (282, 64)            # px
BAR_X, BAR_W = 32, 236       # px inside the panel
ROWS = {'health': (10, 14), 'stamina': (30, 9), 'armor': (45, 9)}   # y, h in px
AMMO = (276, 58)
PANEL_POS = (12, 712)        # virtual
AMMO_POS = (870, 720)        # virtual

atlas = Image.new('RGBA', (512, 256), (0, 0, 0, 0))
d = ImageDraw.Draw(atlas)


def panel(x, y, w, h):
    d.rounded_rectangle([x, y, x + w - 1, y + h - 1], 6, fill=(12, 13, 12, 175), outline=(120, 118, 104, 150))
    d.line([x + 6, y + 1, x + w - 7, y + 1], fill=(255, 255, 240, 40))


def track(x, y, w, h):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=(0, 0, 0, 160), outline=(70, 70, 64, 200))


def fill(y, h, c0, c1):
    for i in range(BAR_W):
        t = i / (BAR_W - 1.0)
        c = tuple(int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3)) + (235,)
        d.line([i, y, i, y + h - 1], fill=c)
    d.line([0, y, BAR_W - 1, y], fill=(255, 255, 255, 70))
    d.line([0, y + h - 1, BAR_W - 1, y + h - 1], fill=(0, 0, 0, 90))


# left panel with tracks and icons baked in
panel(0, 0, *PANEL)
ic = (205, 203, 190, 230)
for name, (ry, rh) in ROWS.items():
    track(BAR_X - 1, ry - 1, BAR_W + 2, rh + 2)
    cy = ry + rh // 2
    if name == 'health':      # cross
        d.rectangle([12, cy - 2, 22, cy + 2], fill=ic)
        d.rectangle([15, cy - 5, 19, cy + 5], fill=ic)
    elif name == 'stamina':   # lightning
        d.polygon([(19, cy - 6), (13, cy + 1), (17, cy + 1), (15, cy + 6), (22, cy - 1), (18, cy - 1)], fill=ic)
    else:                     # shield
        d.polygon([(12, cy - 5), (22, cy - 5), (22, cy), (17, cy + 6), (12, cy)], fill=ic)

FILL_Y = {'health': 72, 'stamina': 90, 'armor': 104}
fill(FILL_Y['health'], ROWS['health'][1], (150, 28, 24), (222, 62, 46))
fill(FILL_Y['stamina'], ROWS['stamina'][1], (170, 150, 70), (232, 212, 120))
fill(FILL_Y['armor'], ROWS['armor'][1], (70, 105, 145), (125, 168, 210))
panel(0, 120, *AMMO)

tex_dir = os.path.join(OUT, 'textures', 'ui', 'hud')
os.makedirs(tex_dir, exist_ok=True)
atlas.save(os.path.join(tex_dir, 'gw_ix_hud.dds'))

tid = {
    'gw_ix_hud_panel': (0, 0) + PANEL,
    'gw_ix_hud_ammo': (0, 120) + AMMO,
    'gw_ix_hud_health': (0, FILL_Y['health'], BAR_W, ROWS['health'][1]),
    'gw_ix_hud_stamina': (0, FILL_Y['stamina'], BAR_W, ROWS['stamina'][1]),
    'gw_ix_hud_armor': (0, FILL_Y['armor'], BAR_W, ROWS['armor'][1]),
}
x = ['<w>', '\t<file name="ui\\hud\\gw_ix_hud">']
x += ['\t\t<texture id="%s" x="%d" y="%d" width="%d" height="%d" />' % ((k,) + v) for k, v in tid.items()]
x += ['\t</file>', '</w>']
dd = os.path.join(OUT, 'configs', 'ui', 'textures_descr')
os.makedirs(dd, exist_ok=True)
open(os.path.join(dd, 'gw_ix_hud.xml'), 'w').write('\n'.join(x) + '\n')


def v(px, py=None):
    return px / SX if py is None else py / SY


px0, py0 = PANEL_POS


def bar(node, row, tex, expr):
    ry, rh = ROWS[row]
    return ('\t\t<%s x="%.2f" y="%.2f" width="%.2f" height="%.2f" horz="1" min="0" max="100" pos="0"%s>\n'
            '\t\t\t<progress stretch="1"><texture>%s</texture></progress>\n'
            '\t\t</%s>' % (node, px0 + BAR_X / SX, py0 + ry / SY, BAR_W / SX, rh / SY,
                          (' expression="%s"' % expr) if expr else '', tex, node))


new = '\n'.join([
    '\t\t<!-- [GW compat] gen_hud.py -->',
    '\t\t<back x="%.2f" y="%.2f" width="%.2f" height="%.2f" stretch="1"><texture>gw_ix_hud_panel</texture></back>'
    % (px0, py0, PANEL[0] / SX, PANEL[1] / SY),
    '\t\t<back_v x="%.2f" y="%.2f" width="%.2f" height="%.2f" stretch="1"><texture>gw_ix_hud_ammo</texture></back_v>'
    % (AMMO_POS[0], AMMO_POS[1], AMMO[0] / SX, AMMO[1] / SY),
    bar('progress_bar_health', 'health', 'gw_ix_hud_health', None),
    bar('progress_bar_stamina', 'stamina', 'gw_ix_hud_stamina', None),
    bar('progress_bar_armor', 'armor', 'gw_ix_hud_armor', 'floor(fltPlayerArmor * 100.0)'),
])

fn = 'maingame_16.xml'
s = open(os.path.join(GW, 'configs', 'ui', fn), 'rb').read().decode('cp1251')
s, n1 = re.subn(r'[ \t]*<back\b.*?</back>', '', s, count=1, flags=re.S)
s, n2 = re.subn(r'[ \t]*<progress_bar_health\b.*?</progress_bar_health>', '', s, count=1, flags=re.S)
s, n3 = re.subn(r'[ \t]*<progress_bar_stamina\b.*?</progress_bar_stamina>', '', s, count=1, flags=re.S)
assert n1 == n2 == n3 == 1, (n1, n2, n3)
i = s.index('</hud_states>')
s = s[:i] + new + '\n\t' + s[i:]
dst = os.path.join(OUT, 'configs', 'ui', fn)
open(dst, 'wb').write(s.encode('cp1251'))
atlas.save(os.path.join(OUT, '..', '..', '_ixray_port_hud_preview.png')) if False else None
print('gen_hud: HUD bars generated')
