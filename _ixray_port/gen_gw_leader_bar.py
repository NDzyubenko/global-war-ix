# The bar of a faction leader: three pieces, one for each stage, on the same dirty glass as the rest of the HUD.
# usage: python gen_gw_leader_bar.py <ixr_addons folder> <base gamedata> <layer 71_gw_leaders>
import os
_here = os.path.dirname(os.path.abspath(__file__))
_s = open(os.path.join(_here, 'gen_gw_ui.py'), encoding='utf-8').read()
exec(compile(_s[:_s.index('\ndone = []\n')], os.path.join(_here, 'gen_gw_ui.py'), 'exec'))
_s = open(os.path.join(_here, 'gen_gw_ui_hud.py'), encoding='utf-8').read()
exec(compile(_s[:_s.index("\nTRACK = ")], 'gen_gw_ui_hud.py', 'exec'))

W, H = 596, 82                                   # pixels of a 1080p screen; the clamps stick out by 8
CELL, GAP = 10, 16                               # a cell of the bar; metal between the stages
PIECE = 170                                      # length of one stage
X0, Y0, BH = (W - PIECE * 3 - GAP * 2) // 2, 38, 14
COLORS = ((226, 58, 46), (112, 160, 220), (118, 190, 92))    # stage 1 health, 2 armour, 3 healing


def card(hot):
    s = Sheet(round(W * Z), round(H * Z))
    s.pic(pane_z(W - 16, H, .58, t=6, seed=77, cracks=((.96, .12, 58, 0), (.03, .9, 46, 0)) if hot else (), lamp=1. if hot else 0,
                 lamp_box=tuple(v * Z for v in (7, 33, W - 23, 57))).image(), round(8 * Z))
    for x in (0, W - 16):
        m = Image.new('L', (s.w, s.h), 0)
        q = [(v[0] * Z, v[1] * Z) for v in ((x + 3, 28), (x + 12, 28), (x + 15, 31), (x + 15, 59), (x + 12, 62), (x + 3, 62), (x, 59), (x, 31))]
        ImageDraw.Draw(m).polygon(q, fill=255)
        metal(s, m, random.Random(x + 5), 56, Z)
    if hot:
        halo(s, 15 * Z, 33 * Z, (W - 15) * Z, 57 * Z, .5, 12 * Z)
    points = [(v * Z, 45 * Z) for v in (7.5, W - 8.5)]
    for i in (1, 2):                             # a metal clip between two stages
        x = X0 + PIECE * i + GAP * (i - 1) + 3
        m = Image.new('L', (s.w, s.h), 0)
        ImageDraw.Draw(m).rounded_rectangle([x * Z, (Y0 - 4) * Z, (x + GAP - 7) * Z, (Y0 + BH + 4) * Z], 2 * Z, fill=255)
        metal(s, m, random.Random(40 + i), 74, Z)
        points.append(((x + (GAP - 7) / 2) * Z, (Y0 + BH / 2) * Z))
    rivets(s, points, 2.6 * Z)
    return over(s.image(), *[(X0 + i * (PIECE + GAP), Y0, track(PIECE, BH, CELL)) for i in range(3)])


parts = {'gw_leader_card': card(False), 'gw_leader_card_hot': card(True), 'gw_leader_bar': seg(PIECE, BH, CELL)}
sheet = Image.new('RGBA', (1024, 512), BG + (0,))
y, rows = 2, []
for i, im in parts.items():
    sheet.paste(im, (2, y))
    rows.append('\t\t<texture id="%s" x="2" y="%d" width="%d" height="%d" />\n' % (i, y, im.width, im.height))
    y += im.height + 4
os.makedirs(os.path.join(OUT, 'textures', 'ui'), exist_ok=True)
sheet.save(os.path.join(OUT, 'textures', 'ui', 'ui_gw_leader.dds'))


def write(path, text):
    p = os.path.join(OUT, 'configs', *path.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='cp1251', newline='\n') as f:
        f.write(text)


def box(x, y, w, h):
    return 'x="%.2f" y="%.2f" width="%.2f" height="%.2f"' % (x / KX, y / KY, w / KX, h / KY)


def line(name, place, font, col, align):
    return '\t\t<%s %s><text font="%s" %s align="%s" vert_align="c" complex_mode="0"></text></%s>\n' % (name, box(*place), font, col, align, name)


INK, GREY, ACC = 'r="236" g="240" b="236"', 'r="236" g="240" b="236" a="150"', 'r="236" g="176" b="60"'
bars = ''
for i, c in enumerate(COLORS):                   # the last piece of health is the leftmost: the bar runs out from the right
    bars += '\t\t<stage_%d %s horz="1" min="0" max="100"><progress stretch="1"><texture r="%d" g="%d" b="%d">gw_leader_bar</texture></progress></stage_%d>\n' % (
        (i + 1, box(X0 + (2 - i) * (PIECE + GAP), Y0, PIECE, BH)) + c + (i + 1,))
write('ui/textures_descr/ui_gw_leader.xml', '<w>\n\t<file name="ui\\ui_gw_leader">\n%s\t</file>\n</w>\n' % ''.join(rows))
write('ui/ui_gw_leader.xml', '''<?xml version="1.0" encoding="windows-1251"?>
<window>
	<card %s stretch="1">
		<texture>gw_leader_card</texture>
%s	</card>
</window>
''' % (box(960 - W / 2, 26, W, H), bars + line('name', (X0, 11, 360, 24), 'letterica18', INK, 'l') + line('percent', (W - X0 - 90, 11, 90, 24), 'letterica18', ACC, 'r')
       + line('state', (X0, 55, W - 2 * X0, 20), 'letterica16', GREY, 'l')))
