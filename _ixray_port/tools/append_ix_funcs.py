# GW's copies of some CoC scripts dropped functions that IX's engine/configs or other scripts
# still call. Appends IX's own definition of each to the GW copy in the war layer.
#   append_ix_funcs.py <ix_root> <war_layer>
import re, sys, os
ix_root, war = sys.argv[1], sys.argv[2]
NEED = {
    'xr_gulag': ['switch_to_desired_job', 'resetJob'],
    'actor_menu_inventory': ['CUIActorMenu_DonateCurrentItem'],
    'xr_effects': ['game_disconnect', 'jup_b32_place_scanner'],
}
for mod, fns in NEED.items():
    dst = os.path.join(war, 'scripts', mod + '.script')
    if not os.path.exists(dst): continue
    src = None
    for layer in ('gamedata_coc', 'gamedata'):
        p = os.path.join(ix_root, layer, 'scripts', mod + '.script')
        if os.path.exists(p): src = open(p, encoding='cp1251', errors='replace').read(); break
    have = open(dst, encoding='cp1251', errors='replace').read()
    add = []
    for fn in fns:
        if re.search(r'(?m)^\s*(?:\]\]\s*)?function\s+' + re.escape(fn) + r'\s*\(', have): continue
        m = re.search(r'(?ms)^function\s+' + re.escape(fn) + r'\s*\(.*?^end\b', src)
        if m: add.append(m.group(0))
        else: print(f'  append_ix_funcs: {mod}.{fn} not found in IX')
    if add:
        with open(dst, 'a', encoding='cp1251', errors='replace', newline='') as f:
            f.write('\n\n-- [GW IX] IX functions GW had dropped (tools/append_ix_funcs.py)\n' + '\n\n'.join(add) + '\n')
        print(f'  append_ix_funcs: {mod} +{len(add)}')
