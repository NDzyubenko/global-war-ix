# IX's own inventory and HUD (actor_menu*, maingame*) on top of GW.
# GW replaced CoP's UI textures (same file names, other pictures and atlas rects) and redefined many
# texture ids, so IX's xml can't use them as they are. Here CoP's original textures (unpacked from the
# user's CoP install into cop_base) go to textures\ui\ixcop\, their ids get an "ixc_" prefix in a
# textures_descr file of our own, and IX's xml is rewritten to those ids. GW's own UI keeps its textures.
# usage: gen_cop_ui.py <IX gamedata> <cop_base> <IX core addon> <layer dir>
import glob, os, re, shutil, sys

IXG, COP, IXCORE, OUT = sys.argv[1:5]
FILES = ['actor_menu.xml', 'actor_menu_16.xml', 'actor_menu_item.xml', 'actor_menu_item_16.xml',
         'maingame.xml', 'maingame_16.xml']
PFX = 'ixc_'
FRAME_SFX = {'lt', 't', 'rt', 'l', 'back', 'r', 'lb', 'b', 'rb', 'e', 'd', 'h', 'n'}


def read_descr(dirs):
    d = {}
    for dd in dirs:
        for f in sorted(glob.glob(os.path.join(dd, '*.xml'))):
            s = open(f, 'rb').read().decode('cp1251', 'replace')
            s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
            for fm in re.finditer(r'<file\s+name="([^"]+)"\s*>(.*?)</file>', s, re.S):
                for t in re.finditer(r'<texture\s+([^>]*?)/?>', fm.group(2)):
                    a = dict(re.findall(r'(\w+)="([^"]*)"', t.group(1)))
                    if 'id' in a:
                        d[a['id'].lower()] = (fm.group(1), a)
    return d


# CoP's rects, with IX's changes and additions on top
IXC = os.path.join(os.path.dirname(IXG.rstrip('/\\')), 'gamedata_coc')   # IX's CoC variant wins
descr = read_descr([os.path.join(COP, 'configs', 'ui', 'textures_descr'),
                    os.path.join(IXG, 'configs', 'ui', 'textures_descr'),
                    os.path.join(IXCORE, 'configs', 'ui', 'textures_descr')])


def cop_tex(path):
    p = os.path.join(COP, 'textures', path.replace('\\', os.sep) + '.dds')
    return p if os.path.exists(p) else None


used_files, used_ids = set(), {}


def new_file(path):
    return 'ui\\ixcop\\' + path.replace('\\', '_')


def map_tex(name):
    key = name.strip()
    low = key.lower()
    if low in descr:
        f, a = descr[low]
        if cop_tex(f):
            used_files.add(f)
            used_ids[low] = (f, a)
            return PFX + a["id"]
        return key
    # frame windows / frame lines name a base id and use base_lt, base_t, ... base_b, base_e
    parts = [k for k in descr if k.startswith(low + '_') and k[len(low) + 1:] in FRAME_SFX]
    if parts and all(cop_tex(descr[k][0]) for k in parts):
        for k in parts:
            f, a = descr[k]
            used_files.add(f)
            used_ids[k] = (f, a)
        return PFX + key
    if cop_tex(key):          # a texture file named directly
        used_files.add(key)
        return new_file(key)
    return key


def rewrite(s):
    s = re.sub(r'(<texture\b[^>]*>)([^<]+)(</texture>)', lambda m: m.group(1) + map_tex(m.group(2)) + m.group(3), s)
    s = re.sub(r'(\btexture=")([^"]+)(")', lambda m: m.group(1) + map_tex(m.group(2)) + m.group(3), s)
    return s


EXTRA_IDS = []   # (id, file, x, y, w, h)


def add_torch_slot(s, fn):
    """CoP has no torch cell (IX leaves slot 10 empty): cut the pistol column short and put a cell
    for the torch under it, drawn with a copy of the detector cell from the background atlas."""
    num = r'"([\d.]+)"'
    m = re.search(r'<auto_static x=' + num + r' y="0" width=' + num + r'[^>]*>\s*<texture>ixc_ui_inGame2_inventory_back</texture>', s)
    bx, bw = float(m.group(1)), float(m.group(2))
    f, a = descr['ui_ingame2_inventory_back']
    ax, aw = float(a['x']), float(a['width'])
    sx = aw / bw
    det = re.search(r'<!-- Detector -->\s*<slot_dragdrop x=' + num + r' y=' + num + r' width=' + num + r' height=' + num, s)
    dx, dy, dw, dh = (float(det.group(i)) for i in range(1, 5))
    pis = re.search(r'(<!-- Pistol -->.*?</slot>)', s, re.S)
    px, pw = (float(v) for v in re.search(r'<slot_dragdrop x=' + num + r' y="14" width=' + num, pis.group(1)).groups())
    cell = 'ixc_gw_torch_cell' + ('_16' if fn.endswith('_16.xml') else '')
    EXTRA_IDS.append((cell, f, ax + (dx - bx) * sx, dy - 12, dw * sx, dh + 12))   # with the frame above
    used_files.add(f)
    top = dy - 10                      # pistol column ends above the torch cell
    p = pis.group(1)
    p = re.sub(r'(<slot_highlight x="[\d.]+" y="17" width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"' % (top - 27), p)
    p = re.sub(r'(<slot_dragdrop x="[\d.]+" y="14" width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"' % (top - 14), p)
    p = re.sub(r'rows_num="6"', 'rows_num="5"', p)
    p = re.sub(r'(<slot_progress x="[\d.]+" y=)"[\d.]+"', r'\g<1>"%d"' % (top - 8), p)
    s = s.replace(pis.group(1), p, 1)
    torch = ('''<!-- Torch -->
			<slot_dragdrop x="%(x)g" y="%(y)g" width="%(w)g" height="%(h)g"
				cell_width="33" cell_height="41" rows_num="1" cols_num="2"
				custom_placement="0" a="0" virtual_cells="1" vc_vert_align="c"
				vc_horiz_align="c"/>
			<slot_highlight x="%(hx)g" y="%(hy)g" width="%(hw)g" height="%(hh)g" stretch="1">
				<texture>ixc_ui_inGame2_detector_highlighter</texture>
			</slot_highlight>''' % dict(x=px, y=dy, w=pw, h=dh, hx=px + 3, hy=dy + 2, hw=pw - 6, hh=dh - 7))
    s = s.replace('<!-- Torch -->', torch, 1)
    back = m.group(0)
    end = s.index('</auto_static>', s.index(back)) + len('</auto_static>')
    s = s[:end] + ('''
	    <auto_static x="%g" y="%g" width="%g" height="%g" stretch="1">
		    <texture>%s</texture>
	    </auto_static>''' % (px, dy - 12, pw, dh + 12, cell)) + s[end:]
    return s


SLOT_XML = '''
			<slot_dragdrop x="%(x)g" y="%(y)g" width="%(w)g" height="%(h)g"
				cell_width="%(cw)d" cell_height="%(ch)d" rows_num="%(rows)d" cols_num="2"
				custom_placement="0" a="0" virtual_cells="1" vc_vert_align="c"
				vc_horiz_align="c"/>
			<slot_highlight x="%(hx)g" y="%(hy)g" width="%(hw)g" height="%(hh)g" stretch="1">
				<texture>ixc_ui_inGame2_detector_highlighter</texture>
			</slot_highlight>'''
CELL_XML = '''
	    <auto_static x="%g" y="%g" width="%g" height="%g" stretch="1">
		    <texture>%s</texture>
	    </auto_static>'''


def add_pda_backpack_slots(s, fn):
    """GW has PDA and backpack slots, CoP's inventory shows neither: the rifle column is cut short like
    the pistol one for a backpack cell under it, the outfit cell gives room for a PDA cell above the
    detector. Both cells reuse the torch cell picture."""
    num = r'"([\d.]+)"'
    det = re.search(r'<!-- Detector -->\s*<slot_dragdrop x=' + num + r' y=' + num + r' width=' + num + r' height=' + num, s)
    dx, dy, dw, dh = (float(det.group(i)) for i in range(1, 5))
    cell = 'ixc_gw_torch_cell' + ('_16' if fn.endswith('_16.xml') else '')
    top = dy - 10
    auto = re.search(r'(<!-- Auto -->.*?</slot>)', s, re.S)
    ax, aw = (float(v) for v in re.search(r'<slot_dragdrop x=' + num + r' y="14" width=' + num, auto.group(1)).groups())
    p = auto.group(1)
    p = re.sub(r'(<slot_highlight x="[\d.]+" y="17" width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"' % (top - 27), p)
    p = re.sub(r'(<slot_dragdrop x="[\d.]+" y="14" width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"' % (top - 14), p)
    p = p.replace('rows_num="6"', 'rows_num="5"')
    p = re.sub(r'(<slot_progress x="[\d.]+" y=)"[\d.]+"', r'\g<1>"%d"' % (top - 8), p)
    s = s.replace(auto.group(1), p, 1)
    py = dy - dh - 10
    out = re.search(r'(<!-- Outfit -->.*?</slot>)', s, re.S)
    o = out.group(1)
    oy = float(re.search(r'<slot_dragdrop x="[\d.]+" y=' + num, o).group(1))
    obot = py - 10
    o = re.sub(r'(<slot_dragdrop x="[\d.]+" y="[\d.]+" width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"' % (obot - oy), o)
    rows = int(re.search(r'rows_num="(\d+)"', o).group(1))      # cells must fit, or the cell gets a scrollbar
    o = re.sub(r'cell_height="\d+"', 'cell_height="%d"' % ((obot - oy) // rows), o, 1)
    o = re.sub(r'(<slot_progress x="[\d.]+" y=)"[\d.]+"', r'\g<1>"%d"' % (obot - 6), o)
    hy = float(re.search(r'<slot_highlight x="[\d.]+" y=' + num, o).group(1))
    o = re.sub(r'(<slot_highlight x="[\d.]+" y="[\d.]+" width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"' % (obot - 12 - hy), o)
    s = s.replace(out.group(1), o, 1)

    def slot(x, y, w, h, rows=1):     # cells of the usual size; a backpack is 2x2
        return SLOT_XML % dict(cw=33 if rows == 1 else w // 2, ch=41 if rows == 1 else h // 2, rows=rows, x=x, y=y, w=w, h=h, hx=x + 3, hy=y + 2, hw=w - 6, hh=h - 7)
    s = s.replace('<slot> <!-- PDA -->', '<slot> <!-- PDA -->' + slot(dx, py, dw, dh), 1)
    s = s.replace('<slot> <!-- Backpack -->', '<slot> <!-- Backpack -->' + slot(ax, dy, aw, dh, 2), 1)
    back = re.search(r'<auto_static [^>]*>\s*<texture>' + cell + r'</texture>\s*</auto_static>', s)
    s = s[:back.end()] + ''.join(CELL_XML % (x, y - 12, w, dh + 12, cell)
                                 for x, y, w in ((ax, dy, aw), (dx, py, dw))) + s[back.end():]
    return s

def add_knife_binoc_slots(s, fn):
    """Knife and binocular cells on top of the pistol and rifle columns (same row as the helmet)."""
    num = r'"([\d.]+)"'
    cell = 'ixc_gw_torch_cell' + ('_16' if fn.endswith('_16.xml') else '')
    det = re.search(r'<!-- Detector -->\s*<slot_dragdrop x=' + num + r' y=' + num + r' width=' + num + r' height=' + num, s)
    dh = float(det.group(4))
    cy = 26                              # cell top; its frame is drawn from cy - 12
    wy = cy + dh + 10                    # weapon column starts below it
    added = []
    for col, name in (('Pistol', 'Knife'), ('Auto', 'Binoc')):
        blk = re.search(r'(<!-- ' + col + r' -->.*?</slot>)', s, re.S)
        b = blk.group(1)
        x, w, h = (float(v) for v in re.search(r'<slot_dragdrop x=' + num + r' y="14" width=' + num + r' height=' + num, b).groups())
        bot = 14 + h
        b = re.sub(r'(<slot_dragdrop x="[\d.]+" y=)"14"( width="[\d.]+" height=)"[\d.]+"', r'\g<1>"%d"\g<2>"%d"' % (wy, bot - wy), b)
        b = re.sub(r'(<slot_highlight x="[\d.]+" y=)"17"( width="[\d.]+" height=)"([\d.]+)"',
                   lambda m: m.group(1) + '"%d"' % (wy + 3) + m.group(2) + '"%d"' % (float(m.group(3)) - (wy - 14)), b)
        # the longest guns are 6 cells: the column keeps 6 rows, just smaller ones
        b = re.sub(r'cell_height="\d+" rows_num="\d+"', 'cell_height="%d" rows_num="6"' % ((bot - wy) // 6), b, 1)
        s = s.replace(blk.group(1), b, 1)
        s = s.replace('<slot> <!-- %s -->' % name, '<slot> <!-- %s -->' % name +
                      SLOT_XML % dict(cw=33, ch=41, rows=1, x=x, y=cy, w=w, h=dh, hx=x + 3, hy=cy + 2, hw=w - 6, hh=dh - 7), 1)
        added.append((x, cy, w))
    back = re.search(r'<auto_static [^>]*>\s*<texture>' + cell + r'</texture>\s*</auto_static>', s)
    s = s[:back.end()] + ''.join(CELL_XML % (x, y - 12, w, dh + 12, cell) for x, y, w in added) + s[back.end():]
    return s

os.makedirs(os.path.join(OUT, 'configs', 'ui', 'textures_descr'), exist_ok=True)
for fn in FILES:
    src = os.path.join(IXG, 'configs', 'ui', fn)   # vanilla CoP layout (gamedata_coc's is made for CoC's textures)
    s = open(src, 'rb').read().decode('latin-1')   # byte-exact round trip
    s = rewrite(s)
    if fn.startswith('actor_menu') and 'item' not in fn:
        s = add_torch_slot(s, fn)
        s = add_pda_backpack_slots(s, fn)
        s = add_knife_binoc_slots(s, fn)
    open(os.path.join(OUT, 'configs', 'ui', fn), 'wb').write(s.encode('latin-1'))

tex_out = os.path.join(OUT, 'textures', 'ui', 'ixcop')
os.makedirs(tex_out, exist_ok=True)
for f in used_files:
    shutil.copyfile(cop_tex(f), os.path.join(OUT, 'textures', new_file(f).replace('\\', os.sep) + '.dds'))

by_file = {}
for low, (f, a) in used_ids.items():
    by_file.setdefault(f, []).append(a)
x = ['<w>']
for f, lst in sorted(by_file.items()):
    x.append('\t<file name="%s">' % new_file(f))
    for a in lst:
        attrs = ' '.join('%s="%s"' % (k, (PFX + v) if k == 'id' else v) for k, v in a.items())
        x.append('\t\t<texture %s />' % attrs)
    for cid, cf, cx, cy, cw, ch in EXTRA_IDS:
        if cf == f:
            x.append('\t\t<texture id="%s" x="%d" y="%d" width="%d" height="%d" />' % (cid, cx, cy, cw, ch))
    x.append('\t</file>')
x.append('</w>')
open(os.path.join(OUT, 'configs', 'ui', 'textures_descr', 'ixcop_ui.xml'), 'wb').write(
    ('\n'.join(x) + '\n').encode('cp1251'))
print('gen_cop_ui: %d xml, %d textures, %d ids' % (len(FILES), len(used_files), len(used_ids)))
