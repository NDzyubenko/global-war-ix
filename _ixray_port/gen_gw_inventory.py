# The inventory after the reference (inventory_reference.png): bag on the left, equipment and stats in the middle,
# a card for each weapon slot on the right with cells for the sight and the modules. Only for 16:9 screens
# (gw_inventory_16.xml); 4:3 keeps the old one. Trade, search and repair keep actor_menu.xml.
# Goes into the 30_gw_mods layer. usage: python gen_gw_inventory.py <12_ix_ui layer> <30_gw_mods layer>
import os, re, sys
from PIL import Image, ImageDraw

IXUI, OUT = sys.argv[1:3]
KX, KY = 1920 / 1024, 1080 / 768                # virtual units -> pixels of a 1920x1080 screen

# ---------------------------------------------------------------- layout, virtual units (1024x768)
BAG = (9, 50, 275, 690)
COL_L, COL_R, COL_W = 370, 554, 90
ROWS = [(50 + i * 106, 103) for i in range(4)]
STATS = (370, 481, 274, 183)
QUICK = [(370 + i * 69, 676, 67, 64) for i in range(4)]
CARD_X, CARD_W, CARD_H = 731, 284, 182
CARDS = [(2, 50), (3, 236), (16, 422)]          # inventory slot, y
GREN = (731, 608, 104, 132)
BELT = (839, 608, 176, 132)
CELL_W, CELL_H, CELL_Y = 36, 47, 129            # module cells of a card
CELL_X = [22 + i * 51 for i in range(5)]

# ---------------------------------------------------------------- picture
sheet = Image.new('RGBA', (2048, 2048))


def px(r):
    return [round(r[0] * KX), round(r[1] * KY), round((r[0] + r[2]) * KX), round((r[1] + r[3]) * KY)]


def rounded(box, radius, fill, line, width=1.2):
    """a flat plate, 4 times larger inside for smooth corners"""
    x0, y0, x1, y1 = box
    w, h, k = x1 - x0, y1 - y0, 4
    im = Image.new('RGBA', (w * k, h * k), fill[:3] + (0,))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius * k, fill=fill)
    top = Image.new('RGBA', im.size, line[:3] + (0,))
    ImageDraw.Draw(top).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius * k, outline=line, width=round(width * k))
    return Image.alpha_composite(im, top).convert('RGBa').resize((w, h), Image.BOX).convert('RGBA')


def put(box, im):
    sheet.paste(Image.alpha_composite(sheet.crop(box), im), box[:2])


def panel(r, alpha=226):
    box = tuple(px(r))
    put(box, rounded(box, 10, (14, 17, 18, alpha), (236, 240, 236, 34)))


def line(x0, y0, x1, y1, col=(236, 240, 236, 30)):
    ImageDraw.Draw(sheet).line([round(x0 * KX), round(y0 * KY), round(x1 * KX), round(y1 * KY)], fill=col, width=1)


def keybox(x, y, w=20, h=24):
    box = tuple(px((x, y, w, h)))
    put(box, rounded(box, 6, (214, 178, 92, 40), (214, 178, 92, 150)))


panel(BAG, alpha=244)
line(BAG[0] + 4, BAG[1] + 40, BAG[0] + BAG[2] - 4, BAG[1] + 40)
line(BAG[0] + 4, BAG[1] + 658, BAG[0] + BAG[2] - 4, BAG[1] + 658)
for y, h in ROWS:
    panel((COL_L, y, COL_W, h))
    panel((COL_R, y, COL_W, h))
src = Image.open(os.path.join(IXUI, 'textures', 'ui', 'ixcop', 'ui_ui_actor_menu.dds')).convert('RGBA')
s = px(STATS)
sheet.paste(src.crop((341, 539, 341 + 343, 539 + 183)).resize((s[2] - s[0], s[3] - s[1]), Image.LANCZOS), (s[0], s[1]))
for r in QUICK:
    panel(r)
for slot, y in CARDS:
    panel((CARD_X, y, CARD_W, CARD_H))
    line(CARD_X + 4, y + 32, CARD_X + CARD_W - 4, y + 32)
    keybox(CARD_X + 7, y + 6)
panel(GREN)
keybox(GREN[0] + 7, GREN[1] + 6)
panel(BELT)
for i in range(5):
    box = tuple(px((BELT[0] + 5.5 + i * 33, BELT[1] + 56, 32, 43)))
    put(box, rounded(box, 6, (5, 7, 8, 235), (236, 240, 236, 34)))

# module cells and the outlines of what goes there
ids = {'gw_inv_back': (0, 0, 1920, 1080)}
CW, CH = round(CELL_W * KX), round(CELL_H * KY)


def tile(name, im):
    n = len(ids) - 1
    x, y = 4 + n % 16 * (CW + 8), 1100 + n // 16 * (CH + 8)
    sheet.paste(im, (x, y))
    ids[name] = (x, y, CW, CH)


im = rounded((0, 0, CW, CH), 7, (5, 7, 8, 225), (236, 240, 236, 40))
tile('gw_inv_cell', im)
im = rounded((0, 0, CW, CH), 7, (214, 178, 92, 60), (214, 178, 92, 255), 1.6)
tile('gw_inv_cell_light', im)
mods = Image.open(os.path.join(OUT, 'textures', 'ui', 'ui_icon_gw_mods.dds')).convert('RGBA')
text = open(os.path.join(OUT, 'configs', 'gw_weapon_mods.ltx'), encoding='cp1251').read()


def icon(sec):
    b = re.search(r'^\[gw_mod_%s\](.*?)(?=^\[|\Z)' % sec, text, re.S | re.M)[1]
    x, y = (int(re.search(r'inv_grid_%s\s*=\s*(\d+)' % c, b)[1]) for c in 'xy')
    return mods.crop((x * 100, y * 100, x * 100 + 100, y * 100 + 100))


def scope_icon():
    im = Image.new('RGBA', (400, 400))
    d = ImageDraw.Draw(im)
    d.rectangle([110, 160, 290, 220], fill=(255,) * 4)
    d.polygon([(40, 130), (110, 155), (110, 225), (40, 250)], fill=(255,) * 4)
    d.polygon([(360, 145), (290, 160), (290, 220), (360, 235)], fill=(255,) * 4)
    d.rectangle([185, 125, 225, 160], fill=(255,) * 4)
    d.rectangle([140, 220, 170, 270], fill=(255,) * 4)
    d.rectangle([230, 220, 260, 270], fill=(255,) * 4)
    d.rectangle([110, 270, 290, 290], fill=(255,) * 4)
    return im.resize((100, 100), Image.LANCZOS)


for name, pic in (('scope', scope_icon()), ('muzzle', icon('comp_ar')), ('grip', icon('grip_vert')),
                  ('magazine', icon('mag_ext_ar')), ('stock', icon('stock_tac'))):
    side = min(CW, CH) - 14
    a = pic.split()[3].resize((side, side), Image.LANCZOS).point(lambda v: int(max(0, v - 150) * 2.4 * 0.30))
    im = Image.new('RGBA', (CW, CH), (150, 148, 140, 0))
    full = Image.new('L', (CW, CH))
    full.paste(a, ((CW - side) // 2, (CH - side) // 2))
    im.putalpha(full)
    tile('gw_inv_empty_' + name, im)
tex = os.path.join(OUT, 'textures', 'ui', 'ui_gw_inventory.dds')
sheet.save(tex, pixel_format='DXT5')
d = os.path.join(OUT, 'configs', 'ui', 'textures_descr')
os.makedirs(d, exist_ok=True)
open(os.path.join(d, 'gw_inventory.xml'), 'w', newline='\r\n').write(
    '<w>\n\t<file name="ui\\ui_gw_inventory">\n' +
    ''.join('\t\t<texture id="%s" x="%d" y="%d" width="%d" height="%d" />\n' % ((k,) + v) for k, v in ids.items()) + '\t</file>\n</w>\n')

# ---------------------------------------------------------------- xml, made from the current inventory
x = open(os.path.join(IXUI, 'configs', 'ui', 'actor_menu_16.xml'), 'rb').read().decode('latin-1').replace('\r\n', '\n')
x = re.sub(r'<!--.*?-->', '', x, flags=re.S)


def node(name, body):
    """replace a top-level node"""
    global x
    x, n = re.subn(r'\n[ \t]*<%s\b[^>]*?(/>|>.*?</%s>)' % (name, name), lambda m: '\n' + body, x, count=1, flags=re.S)
    assert n, name


def move(name, **kv):
    """change attributes of a node's opening tag"""
    global x
    m = re.search(r'<%s\b[^>]*>' % name, x)
    assert m, name
    t = m[0]
    for k, v in kv.items():
        t, n = re.subn(r'\b%s="[^"]*"' % k, '%s="%s"' % (k, v), t, count=1)
        if not n:
            t = re.sub(r'^<%s\b' % name, '<%s %s="%s"' % (name, k, v), t)
    x = x[:m.start()] + t + x[m.end():]


def static(tag, r, texture=None, text=None, font='letterica16', align='l', color='ui_3', extra=''):
    s = '<%s x="%g" y="%g" width="%g" height="%g" stretch="1"%s>' % ((tag,) + tuple(r) + (extra,))
    if texture:
        s += '<texture>%s</texture>' % texture
    if text is not None:
        s += '<text align="%s" vert_align="c" font="%s" color="%s">%s</text>' % (align, font, color, text)
    return s + '</%s>\n' % tag


HI = 'ixc_ui_inGame2_detector_highlighter'


def slot(r, cw, ch, cols, rows, bar=None, hi=HI):
    """drag-and-drop place in the box r, its highlight and condition bar (x, y, w)"""
    s = '<slot>\n'
    s += '<slot_highlight x="%g" y="%g" width="%g" height="%g" stretch="1"><texture>%s</texture></slot_highlight>\n' % (r[0] + 3, r[1] + 3, r[2] - 6, r[3] - 6, hi)
    s += ('<slot_dragdrop x="%g" y="%g" width="%g" height="%g" cell_width="%d" cell_height="%d" rows_num="%d" cols_num="%d" '
          'custom_placement="0" a="0" virtual_cells="1" vc_vert_align="c" vc_horiz_align="c"/>\n') % (tuple(r) + (cw, ch, rows, cols))
    if bar:
        s += ('<slot_progress x="%g" y="%g" width="%g" height="4" horz="1" min="0" max="1" pos="0"><progress stretch="1">'
              '<texture r="142" g="149" b="149">ixc_ui_inGame2_inventory_status_bar</texture></progress>'
              '<min_color r="196" g="18" b="18"/><middle_color r="255" g="255" b="118"/><max_color r="107" g="207" b="119"/></slot_progress>\n') % bar
    return s + '</slot>\n'


def equip(col, row, *a, bar=False):
    y, h = ROWS[row]
    return slot((col, y, COL_W, h), *a, bar=(col + 14, y + h - 9, COL_W - 28) if bar else None)


def weapon(y):
    return slot((CARD_X + 4, y + 34, CARD_W - 8, 94), 40, 46, 6, 2, bar=(CARD_X + 12, y + 118, 56), hi='ixc_ui_inGame2_detector_highlighter')


none = '<slot></slot>\n'
slots = [none] * 17
slots[1] = equip(COL_R, 0, 40, 50, 2, 1)
slots[2], slots[3], slots[16] = (weapon(y) for _, y in CARDS)
slots[4] = slot((GREN[0] + 4, GREN[1] + 34, GREN[2] - 8, GREN[3] - 40), 44, 55, 1, 1)
slots[5] = equip(COL_R, 3, 40, 50, 2, 1)
slots[7] = equip(COL_L, 1, 28, 31, 2, 3, bar=True)
slots[8] = equip(COL_R, 1, 40, 50, 2, 1)
slots[9] = equip(COL_R, 2, 40, 50, 2, 1)
slots[10] = equip(COL_L, 3, 40, 50, 2, 1)
slots[12] = equip(COL_L, 0, 35, 43, 2, 2, bar=True)
slots[13] = equip(COL_L, 2, 38, 47, 2, 2)

cards = ''
for num, y in CARDS + [(4, GREN[1])]:
    w, h = (CARD_W, CARD_H) if num != 4 else GREN[2:]
    cards += '<gw_card slot="%d" x="%g" y="%g" width="%g" height="%g">\n' % (num, CARD_X, y, w, h)
    cards += static('key', (7, 6, 20, 24), text='', font='graffiti22' if num != 4 else 'letterica16', align='c', color='ui_1')
    cards += static('name', (33, 6, 140 if num != 4 else 66, 24), text='', font='graffiti22' if num != 4 else 'letterica16', color='ui_1')
    if num != 4:
        cards += static('caliber', (160, 6, 60, 24), text='', align='r')
        cards += static('ammo', (222, 6, 54, 24), text='', font='graffiti22', align='r', color='ui_1')
        for cx, name in zip(CELL_X, ('scope', 'muzzle', 'grip', 'magazine', 'stock')):
            r = (0, 0, CELL_W, CELL_H)
            cards += '<%s x="%g" y="%g" width="%g" height="%g">\n' % (name, cx, CELL_Y, CELL_W, CELL_H - 3)
            r = (0, 0, CELL_W, CELL_H - 3)
            cards += static('back', r, 'gw_inv_cell') + static('light', r, 'gw_inv_cell_light') + static('empty', r, 'gw_inv_empty_' + name) + '</%s>\n' % name
    cards += '</gw_card>\n'

node('main', '<main x="0" y="0" width="1280" height="768">\n' + static('auto_static', (0, 0, 1024, 768), 'gw_inv_back') +
     static('auto_static', (BAG[0] + 14, BAG[1] + 9, 100, 24), text='gw_inv_bag', font='graffiti22', color='ui_1') +
     static('auto_static', (BELT[0] + 8, BELT[1] + 6, 160, 24), text='gw_inv_belt') + '</main>\n' + cards)
node('inventory_slot_wnd', '<inventory_slot_wnd>\n' + ''.join(slots[1:]) + '</inventory_slot_wnd>\n')

OFF = -3000                                     # parts of the other screens; the menu needs the nodes
for name in ('left_background', 'actor_ch_info', 'partner_ch_info', 'partner_money_static', 'partner_weight_caption', 'partner_weight',
             'left_delimiter', 'right_delimiter', 'dragdrop_actor_trade', 'dragdrop_actor_trade_bag', 'dragdrop_partner_trade',
             'dragdrop_partner_bag', 'dragdrop_deadbody_bag', 'trade_buy_button', 'trade_sell_button', 'takeall_button',
             'putall_button', 'exit_button'):
    move(name, x=OFF)
move('actor_money_static', x=BAG[0] + 130, y=BAG[1] + 9, width=132, height=24)
move('dragdrop_bag', x=BAG[0] + 14, y=BAG[1] + 50, width=247, height=600)
x = re.sub(r'(<dragdrop_bag\b[^>]*?cell_height=")\d+("[^>]*?rows_num=")\d+', r'\g<1>40\g<2>15', x)
move('actor_weight_caption', x=BAG[0] + 14, y=BAG[1] + 665, width=90)
move('actor_weight', x=BAG[0] + 110, y=BAG[1] + 665)
move('actor_weight_max', x=BAG[0] + 146, y=BAG[1] + 665, width=110)
move('dragdrop_trash', x=COL_L + COL_W + 2, y=50, width=COL_R - COL_L - COL_W - 4, height=421, cell_width=90, cell_height=420)
q = QUICK[0]
move('dragdrop_quick_slots', x=q[0] + 17, y=q[1] + 14, width=242, height=41, cell_sp_x=36)
move('quick_slot_highlight', x=q[0] + 3, y=q[1] + 3, width=q[2] - 6, height=q[3] - 6, dx=69)
for i, r in enumerate(QUICK):
    move('quick_slot%d_text' % (i + 1), x=r[0] + 5, y=r[1] + 4)
bx, by = BELT[0] + 5, BELT[1] + 57
move('dragdrop_belt', x=bx, y=by, width=166, height=41, cell_sp_x=0)
move('artefact_slot_highlight', x=bx, y=by, width=33, height=41, dx=33)
move('belt_list_over', x=bx, y=by - 1, width=33, height=43, dx=33)
y, h = ROWS[0]
# room for the longest module name and its effects
x = x.replace('<hint_wnd x="0" y="0" width="210" height="100">', '<hint_wnd x="0" y="0" width="262" height="100">', 1)
x = x.replace('<background x="0" y="0" width="210" height="100">', '<background x="0" y="0" width="262" height="100">', 1)
x = x.replace('<text x="20" y="20" width="190" height="100">', '<text x="20" y="20" width="226" height="100">', 1)
move('helmet_over', x=COL_L, y=y, width=COL_W, height=h)
move('actor_state_info', x=STATS[0], y=STATS[1])
p = os.path.join(OUT, 'configs', 'ui', 'gw_inventory_16.xml')
open(p, 'wb').write(x.replace('\n', '\r\n').encode('latin-1'))
from xml.dom import minidom
minidom.parseString(x.encode('utf-8'))
print('gen_gw_inventory: %d ids' % len(ids))
