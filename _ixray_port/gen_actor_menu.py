# GW's actor_menu*.xml describes the equipment slots the OpenXRay/CoC way (dragdrop_pistol,
# inv_slot2_highlight, ...). IX reads them only from <inventory_slot_wnd><slot>..., one <slot> per
# slot id, so with GW's XML the slots don't exist and nothing shows as equipped. Add that block,
# built from GW's own nodes (positions and art unchanged).
# usage: gen_actor_menu.py <GW gamedata> <layer dir>
import os, re, sys

GW, OUT = sys.argv[1], sys.argv[2]

# IX slot ids 1..13, in order: (GW dragdrop node, GW highlight node)
SLOTS = [
    ('dragdrop_knife', 'inv_slot1_highlight'),        # 1 knife
    ('dragdrop_pistol', 'inv_slot2_highlight'),       # 2 pistol
    ('dragdrop_automatic', 'inv_slot3_highlight'),    # 3 rifle
    ('dragdrop_grenade', 'grenade_slot_highlight'),   # 4
    ('dragdrop_binocular', 'binocular_slot_highlight'),  # 5
    (None, None),                                     # 6 bolt: not shown (user asked, CoP doesn't either)
    ('dragdrop_outfit', 'outfit_slot_highlight'),     # 7
    ('dragdrop_pda', 'pda_slot_highlight'),           # 8
    ('dragdrop_detector', 'detector_slot_highlight'), # 9
    ('dragdrop_torch', 'torch_slot_highlight'),       # 10
    (None, None),                                     # 11 artefact (belt list)
    ('dragdrop_helmet', 'helmet_slot_highlight'),     # 12
    ('dragdrop_backpack', 'backpack_slot_highlight'), # 13
]


def node(s, name):
    m = re.search(r'<%s\b[^>]*?/>' % name, s, re.S) or re.search(r'<%s\b.*?</%s\s*>' % (name, name), s, re.S)
    return m.group(0) if m else None


def renamed(xml, old, new):
    xml = re.sub(r'^<%s\b' % old, '<' + new, xml)
    return re.sub(r'</%s\s*>$' % old, '</%s>' % new, xml)


n = 0
for fn in ('actor_menu.xml', 'actor_menu_16.xml'):
    src = os.path.join(GW, 'configs', 'ui', fn)
    s = open(src, 'rb').read().decode('cp1251')
    if '<inventory_slot_wnd' in s:
        continue
    parts = ['\t<!-- [GW compat] equipment slots in IX format, from the dragdrop_* nodes below -->', '\t<inventory_slot_wnd>']
    for dd, hl in SLOTS:
        parts.append('\t\t<slot>')
        d = node(s, dd) if dd else None
        if d:
            parts.append('\t\t\t' + renamed(d, dd, 'slot_dragdrop'))
            h = node(s, hl)
            if h:
                parts.append('\t\t\t' + renamed(h, hl, 'slot_highlight'))
            n += 1
        parts.append('\t\t</slot>')
    parts.append('\t</inventory_slot_wnd>')
    i = s.rindex('</w>')
    s = s[:i] + '\n'.join(parts) + '\n' + s[i:]
    dst = os.path.join(OUT, 'configs', 'ui', fn)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(s.encode('cp1251'))
print('gen_actor_menu: %d slots converted' % n)
