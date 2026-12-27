"""Builds the gw_stcop addon: replaces Global War's weapons and weapon addons with the
STCoP Weapon Pack 3.8 for IX-Ray.

  * every GW weapon / scope / silencer / grenade launcher section is either dropped in favour
    of the STCoP section with the same name, or becomes an empty alias of the closest STCoP
    section ([gw_name]:stcop_section), so saves, trade lists, loot and scripts keep working;
  * NPC loadouts (misc\\armament) with GW attachment combos (wpn|scope|rail) are rewritten to
    the STCoP pre-scoped variants (wpn_ak74_kobra...);
  * STCoP ammo names missing in GW are remapped to GW ammo, GW ammo stays (icons, trade);
  * STCoP's strings, scope UI and crosshair textures are merged in.

Usage: python build_stcop.py [out_dir]
Writes <out_dir>\\gw_stcop (configs addon) and <out_dir>\\report.txt
"""
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ltx import Ltx, dump_section  # noqa: E402
import mapping as M  # noqa: E402

GW_CFG = r"D:\Games\Global War\gamedata\configs"
STCOP = r"D:\STCoP Weapon Pack\ixr_addons"
ST_COP = os.path.join(STCOP, r"ixray-stcop-wp-3.8-cop\configs")
ST_BASED = os.path.join(STCOP, r"ixray-stcop-wp-3.8-based\configs")
ST_RECOIL = os.path.join(STCOP, r"ixray-pattern-recoil-stcop\configs")

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'out'))
ADDON = os.path.join(OUT, 'gw_stcop')
CFG_OUT = os.path.join(ADDON, 'configs')

report = []


def log(msg):
    report.append(msg)


def write(rel, text, encoding='cp1251'):
    p = os.path.join(CFG_OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding=encoding, errors='replace', newline='\r\n') as f:
        f.write(text)


def is_weapon_class(c):
    return c.startswith('WP_') or c in ('G_F1', 'G_RGD5', 'G_FAKE', 'G_RPG7')


ADDON_CLASSES = ('WP_SCOPE', 'WP_SILEN', 'WP_GLAUN')

SILENCERS = {
    'wpn_sil_9mm': 'sil_vityaz', 'wpn_sil_45': 'sil_45', 'wpn_sil_pbs1': 'sil_pbs1', 'wpn_sil_pbs4': 'sil_pbs4',
    'wpn_sil_tgp-a': 'sil_tgp-a', 'wpn_sil_nato': 'sil_762_nato', 'wpn_sil_kzrzp': 'sil_pbs4', 'wpn_sil_atg': 'sil_556',
    'wpn_sil_aps': 'sil_aps', 'wpn_sil_9a91': 'sil_vsk94', 'wpn_sil_6p9': 'sil_6p9', 'wpn_sil_vihr': 'sil_vihr',
    'wpn_sil_sr25': 'sil_762_nato', 'wpn_sil_57': 'sil_57', 'wpn_sil_salvo': 'sil_salvo12', 'wpn_sil_rotor': 'sil_rotor43',
    'wpn_sil_aac762': 'sil_762_nato', 'wpn_sil_tgpv': 'sil_tgp-v', 'wpn_sil_pmm': 'sil_6p9', 'wpn_sil_geks545': 'sil_pbs4',
    'wpn_sil_kek12': 'sil_salvo12', 'wpn_sil_daniel': 'sil_556', 'wpn_sil_sr1m': 'sil_vityaz', 'wpn_sil_forester': 'sil_556',
    'wpn_sil_lapu7': 'sil_sv98', 'wpn_sil_pl15': 'sil_vityaz', 'wpn_sil_spec_isg': 'sil_pbs4', 'wpn_sil_veresk': 'sil_vityaz',
    'wpn_sil_auga': 'sil_556', 'wpn_sil_m42k': 'sil_762_nato', 'wpn_sil_surfire': 'sil_556', 'wpn_sil_kac4': 'sil_556',
    'wpn_sil_kip': 'sil_kedr', 'wpn_sil_scorp': 'sil_kedr', 'wpn_sil_g28': 'sil_762_nato', 'wpn_sil_timberwolf': 'sil_sv98',
    'wpn_sil_osp9': 'sil_vityaz', 'wpn_sil_hex23': 'sil_hexagon', 'wpn_sil_hexagon': 'sil_hexagon', 'wpn_sil_apb': 'sil_6p9',
    'wpn_sil_black_box': 'sil_556', 'wpn_sil_gemtech': 'sil_45',
}
LAUNCHERS = {
    'wpn_addon_grenade_launcher_monolit': 'wpn_addon_grenade_launcher_gp34',
    'wpn_addon_grenade_launcher_groza': 'wpn_addon_grenade_launcher_gp34',
    'wpn_addon_grenade_launcher_scar': 'wpn_addon_grenade_launcher_m203',
    'wpn_addon_grenade_launcher_fn2000': 'wpn_addon_grenade_launcher_m203',
    'wpn_addon_grenade_launcher_l85': 'wpn_addon_grenade_launcher_l123a2',
}
EXTRA_SCOPES = {
    '1pn93n2_1gs': '1pn93-1', 'kp_sr2': 'kobra', 'okep77': 'okp', 'eotech_g33': 'acog', 'schmidt_bender_10x56': 'acog',
    'schmidt_bender_pm_ii_3_12x50': 'acog', 'march_shorty_1_10x24': 'acog', 'vortex_razor_hd_gen_3': 'acog',
    'leupold_mark_4_6_5_20x50': 'acog', 'trijicon_reap_ir': 'pn23', 'eotech_vudu_1_6x24_ffp': 'acog',
    'vomz_pilad_p_4x32': 'pso1m21', 'burris_fullfield_tac_30': 'acog', 'g28_microt_t1': 'aimpoint',
}
# STCoP ammo GW does not have
AMMO_MAP = {
    'ammo_12.7x55_fmj': 'ammo_12.7x55', 'ammo_338_lapua': 'ammo_338_federal', 'ammo_50ae': 'ammo_50ae_fmj',
    'ammo_5.7x28_fmj': 'ammo_5.7x28_ss190', 'ammo_7.62x25_p': 'ammo_7.62x25_fmj',
}


def main():
    if os.path.isdir(ADDON):
        shutil.rmtree(ADDON)
    os.makedirs(CFG_OUT)

    # ---- GW as the game sees it today
    gw = Ltx([GW_CFG])
    gw.load(os.path.join(GW_CFG, 'system.ltx'))
    # only the weapons.ltx tree is replaced (weapons\gl.ltx etc. are included from system.ltx)
    gww = Ltx([GW_CFG])
    gww.load(os.path.join(GW_CFG, r'weapons\weapons.ltx'))
    gw_weapon_tree = list(gww.order)

    # ---- STCoP: cop over recoil over based over GW (files the pack expects from the base game)
    st = Ltx([ST_RECOIL, ST_COP, ST_BASED, GW_CFG], fallback_from=3)
    st.load_rel(r'weapons\weapons.ltx')
    st.load_rel(r'stcop_cop\unique_weapons.ltx')
    st.load_rel(r'item_upgrades.ltx')
    # DLTX patches of the pack (pattern recoil, addon recoil) - applied on our dump
    for f in ('mod_system_wpn_pattern.ltx', 'mod_system_wpn_addon.ltx'):
        st.load_rel(f)
    st_names = set(st.order)
    st_new = [s for s in st.order if s not in gw.sections or st.sections[s].origin.lower() != gw.sections[s].origin.lower()]
    # STCoP sections that are really just the GW file seen through the fallback root
    st_from_gw = {s for s in st.order if st.resolve(st.sections[s].origin) and
                  st.resolve(st.sections[s].origin)[0].lower().startswith(GW_CFG.lower())}
    st_own = [s for s in st.order if s not in st_from_gw]
    log('STCoP sections: %d own, %d through GW files' % (len(st_own), len(st_from_gw)))

    gw_ammo = {s for s in gw.order if gw.value(s, 'class') in ('AMMO', 'AMMO_S', 'S_VOG25', 'S_OG7B', 'S_M209')}

    # ---- decide GW weapon tree sections
    alias = OrderedDict()   # gw name -> stcop name
    dropped = set()         # gw names defined by STCoP instead
    kept_gw = []
    unmapped = []
    for s in gw_weapon_tree:
        d = gw.get(s)
        cls = d.get('class', '') or ''
        if s in st_own:
            if s.startswith('ammo_'):
                kept_gw.append(s)  # GW ammo wins: GW icons, trade and loot know it
            else:
                dropped.add(s)
            continue
        if s.endswith('_hud') or not is_weapon_class(cls) or M.KEEP.match(s):
            kept_gw.append(s)
            continue
        tgt = None
        if cls == 'WP_SILEN':
            tgt = SILENCERS.get(s)
        elif cls == 'WP_GLAUN':
            tgt = LAUNCHERS.get(s)
        elif cls == 'WP_SCOPE':
            tgt = EXTRA_SCOPES.get(s) or (M.scope_item(s) if s in M.SCOPES else None)
        else:
            base, scope = M.split_scope(s)
            b = M.base_target(base)
            if b:
                if b not in st_own:
                    log('! mapping target %s for %s is not an STCoP section' % (b, s))
                tgt = M.scoped(b, scope, st_own)
        if tgt and tgt in st_own:
            alias[s] = tgt
        else:
            if cls not in ADDON_CLASSES or s in M.SCOPES or s.startswith('wpn_sil_'):
                unmapped.append((s, cls))
            kept_gw.append(s)
    log('GW weapon tree: %d sections, %d aliased to STCoP, %d replaced by STCoP sections of the same name, %d kept'
        % (len(gw_weapon_tree), len(alias), len(dropped), len(kept_gw)))
    for s, c in unmapped:
        log('  kept (no STCoP counterpart): %s [%s]' % (s, c))

    # ---- STCoP sections to emit: own ones, minus GW ammo collisions
    ammo_known = gw_ammo | {s for s in st_own if s.startswith('ammo_') and s not in gw.sections}

    def fix_ammo_list(v):
        out = []
        for a in [x.strip() for x in v.split(',') if x.strip()]:
            a = a if a in gw_ammo else AMMO_MAP.get(a, a if a in gw_ammo else None)
            if a and a not in out:
                out.append(a)
        return ', '.join(out)

    st_emit = []
    kept_set = set(kept_gw)
    for s in st_own:
        if s in kept_set or s in gw_ammo:
            continue
        if s.startswith('ammo_') and st.value(s, 'class').startswith(('AMMO', 'S_')):
            continue  # STCoP-only ammo: guns are remapped to GW ammo instead
        st_emit.append(s)
    # broken parents in the pack itself (IX-Ray treats a missing parent as fatal)
    parent_fix = {'wpn_hk21e': 'wpn_hk21', 'wpn_rpk203e': 'wpn_rpk203', 'wpn_micro_uzi_sounds': 'wpn_uzi_micro_sounds'}
    st_known = set(st_emit) | set(gw.order)
    for s in st_emit:
        sec = st.sections[s]
        fixed = []
        for p in sec.parents:
            p = parent_fix.get(p, p)
            if p in st_known:
                fixed.append(p)
            else:
                log('  %s: dropped missing parent %s' % (s, p))
        sec.parents = fixed
    for s in st_emit:
        sec = st.sections[s]
        for k in ('ammo_class', 'grenade_class'):
            if sec.items.get(k):
                sec.items[k] = fix_ammo_list(sec.items[k])

    # STCoP icons are 50px atlas cells; GW's icon patch gives base sections (default_weapon_params,
    # addon...) inv_scale = 1.28 for its own per-item dds, which STCoP sections would inherit
    for s in st_emit:
        it = st.sections[s].items
        if it.get('icons_texture') and 'inv_scale' not in it:
            it['inv_scale'] = '1'

    # ---- one ordered dump: every parent before its children
    emit = OrderedDict()
    for s in kept_gw:
        emit[s] = ('gw', gww.sections[s])
    for s in st_emit:
        emit[s] = ('st', st.sections[s])
    defined_outside = set(gw.order) - set(gw_weapon_tree)
    done, lines, missing_parents = set(), [], set()

    def visit(name, stack=()):
        if name in done or name not in emit:
            return
        if name in stack:
            log('! inheritance loop at %s' % name)
            return
        _, sec = emit[name]
        for p in sec.parents:
            if p in emit:
                visit(p, stack + (name,))
            elif p not in defined_outside and p not in alias:
                missing_parents.add((name, p))
        done.add(name)
        lines.append(dump_section(sec))

    for name in emit:
        visit(name)
    for name, tgt in alias.items():
        lines.append('[%s]:%s' % (name, tgt))
        done.add(name)
    for n, p in sorted(missing_parents):
        log('! %s: parent %s is not defined' % (n, p))
    header = ('; Generated by _ixray_port\\stcop\\build_stcop.py - do not edit.\n'
              '; Global War weapon tree with the STCoP Weapon Pack 3.8 in place of GW weapons and addons.\n')
    text = header + '\n\n'.join(lines) + '\n'
    # STCoP's [wpn_uzi] is only a parent (no wpn_uzi.ogf in the pack); saves made while GW's agram2000 was aliased
    # to it still hold wpn_uzi items, so give it the mini's model instead of crashing on load
    text = text.replace('visual = dynamics\\weapons\\wpn_uzi\\wpn_uzi.ogf', 'visual = dynamics\\weapons\\wpn_uzi\\wpn_uzi_mini.ogf')
    text = text.replace('item_visual = dynamics\\weapons\\wpn_uzi\\wpn_uzi_hud.ogf', 'item_visual = dynamics\\weapons\\wpn_uzi\\wpn_uzi_mini_hud.ogf')
    write(r'weapons\weapons.ltx', text)
    write(r'weapons\gw_stcop_aliases.txt', '\n'.join('%s = %s' % kv for kv in alias.items()) + '\n')

    # sections that other GW files reference but no longer exist
    all_defined = defined_outside | done
    refs_missing = set()
    for s in gw.order:
        if s in gw_weapon_tree:
            continue
        for p in gw.sections[s].parents:
            if p not in all_defined:
                refs_missing.add((s, p))
    for s, p in sorted(refs_missing):
        log('! GW section %s inherits missing %s' % (s, p))

    # ---- item_upgrades.ltx: GW's file, plus the STCoP upgrade files (dumped already)
    # GW's item_upgrades.ltx includes GW weapon upgrade files: those are part of the dump now
    up = open(os.path.join(GW_CFG, 'item_upgrades.ltx'), 'rb').read().decode('cp1251', 'replace')
    up_lines = []
    for line in up.splitlines():
        m = re.match(r'\s*#include\s+"weapons\\', line, re.I)
        up_lines.append(';' + line if m else line)
    write('item_upgrades.ltx', '\n'.join(up_lines) + '\n')

    # ---- DLTX of the pack that is not about the dumped sections
    stcop_mod = open(os.path.join(ST_COP, 'mod_system_stcop.ltx'), 'rb').read().decode('cp1251', 'replace')
    stcop_mod = re.sub(r'(?m)^\s*#include.*$', '', stcop_mod)
    write('mod_system_gw_stcop.ltx', stcop_mod)

    # ---- NPC loadouts
    rewrite_armament(alias, st_own, gw)

    # ---- addon items in trade, loot, stashes, start kits: STCoP's own sections only
    rewrite_addon_refs(alias, kept_gw, st_own, gw)

    # ---- strings, scope UI, crosshair textures
    copy_texts()
    scopes_xml(r'ui\scopes.xml')
    scopes_xml(r'ui\scopes_16.xml')
    merge_xml(r'ui\textures_descr\ui_ingame.xml', ST_BASED)

    with open(os.path.join(ADDON, 'addon.init'), 'w', encoding='utf-8') as f:
        f.write('name: gw_stcop\n')
    with open(os.path.join(OUT, 'alias_sections.txt'), 'w') as f:
        f.write('\n'.join(sorted(set(alias) | dropped)) + '\n')
    log('STCoP sections emitted: %d, aliases: %d' % (len(st_emit), len(alias)))
    for n, a, b in st.duplicates[:50]:
        log('  STCoP duplicate section %s (%s, %s)' % (n, a, b))
    with open(os.path.join(OUT, 'report.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(report) + '\n')
    print('\n'.join(report[:40]))
    print('... full report: %s' % os.path.join(OUT, 'report.txt'))



ADDON_REF_DIRS = ('misc', 'plugins')


def rewrite_addon_refs(alias, kept_gw, st_own, gw):
    """GW addon sections are aliases of STCoP ones ([gw_name]:stcop_name): such an item exists, but
    STCoP guns list their addons by section name, so it never fits. Items given to the player name
    the STCoP section instead; GW addons with no STCoP counterpart are removed."""
    addon_alias = {s: t for s, t in alias.items() if gw.get(s).get('class', '') in ADDON_CLASSES}
    addon_drop = {s for s in kept_gw if gw.get(s).get('class', '') in ADDON_CLASSES and s not in st_own}
    names = set(addon_alias) | addon_drop
    tok = re.compile(r'[A-Za-z0-9_.\-]+')
    n_files = n_sub = n_drop = 0
    for d in ADDON_REF_DIRS:
        root = os.path.join(GW_CFG, d)
        for dp, _, fns in os.walk(root):
            if os.path.basename(dp).lower() == 'armament':
                continue  # rewrite_armament
            for fn in fns:
                if not fn.lower().endswith('.ltx'):
                    continue
                src = os.path.join(dp, fn)
                text = open(src, 'rb').read().decode('cp1251', 'replace')
                if not any(n in text for n in names):
                    continue
                out, changed = [], False
                for line in text.splitlines():
                    code, sep, comment = line.partition(';')
                    key = code.split('=', 1)[0].strip()
                    if key in addon_drop:
                        out.append(';[gw_stcop] no STCoP counterpart: ' + line)
                        n_drop += 1; changed = True
                        continue
                    def sub(m):
                        nonlocal changed
                        w = m.group(0)
                        if w in addon_alias:
                            changed = True
                            return addon_alias[w]
                        return w
                    new_code = tok.sub(sub, code)
                    if new_code != code:
                        n_sub += 1
                    out.append(new_code + sep + comment)
                if changed:
                    rel = os.path.relpath(src, GW_CFG)
                    write(rel, '\n'.join(out) + '\n')
                    n_files += 1
    log('addon refs: %d files, %d lines renamed to STCoP addons, %d GW-only addon lines removed (%d GW-only addons)'
        % (n_files, n_sub, n_drop, len(addon_drop)))

def map_combo(token, alias, st_own, gw):
    """'wpn_ak74_n|pso2|plnk_1' -> 'wpn_ak74_pso1m21' (or the plain base)."""
    parts = [p.strip() for p in token.split('|')]
    wpn = parts[0]
    base_stcop = alias.get(wpn, wpn)
    if wpn in alias:
        b, _ = M.split_scope(alias[wpn])
        b = b if b in st_own else alias[wpn]
    else:
        b = M.base_target(M.split_scope(wpn)[0]) or wpn
    for p in parts[1:]:
        sc = p if p in M.SCOPES else None
        if not sc and p in EXTRA_SCOPES:
            sc = EXTRA_SCOPES[p]
        if sc:
            v = M.scoped(b, sc, st_own) if sc in M.SCOPES else (b + '_' + sc if b + '_' + sc in st_own else b)
            if v != b:
                return v
    return base_stcop if len(parts) == 1 else (alias.get(wpn) or b)


def rewrite_armament(alias, st_own, gw):
    src = os.path.join(GW_CFG, r'misc\armament')
    n_files = n_combo = 0
    for fn in sorted(os.listdir(src)):
        if not fn.endswith('.ltx'):
            continue
        text = open(os.path.join(src, fn), 'rb').read().decode('cp1251', 'replace')
        out = []
        for line in text.splitlines():
            m = re.match(r'^(\s*random_\d+\s*=\s*)(.*)$', line)
            if m and '|' in m.group(2):
                vals = [v.strip() for v in m.group(2).split(',')]
                for i in range(0, len(vals), 2):
                    if '|' in vals[i]:
                        vals[i] = map_combo(vals[i], alias, st_own, gw)
                        n_combo += 1
                line = m.group(1) + ', '.join(vals)
            out.append(line)
        write(os.path.join(r'misc\armament', fn), '\n'.join(out) + '\n')
        n_files += 1
    log('armament: %d files, %d weapon+addon combos turned into STCoP variants' % (n_files, n_combo))


def copy_texts():
    for lang in ('rus', 'eng'):
        d = os.path.join(ST_COP, 'text', lang)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if 'dialogs' in fn or 'outfit' in fn:  # outfits stay GW's
                continue
            if fn.startswith('mod_'):
                continue  # mod_<file>_*.xml are XML patches of <file>.xml (CoP dialogs), not string tables
            # the engine loads text\<lang>\*.xml (except mod_*) in name order, a later duplicate
            # id wins: "stcop_*" sorts after GW's "st_*", so STCoP names win
            dst = 'stcop_' + fn
            p = os.path.join(CFG_OUT, 'text', lang, dst)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            shutil.copyfile(os.path.join(d, fn), p)
    log('texts copied')


def scopes_xml(rel):
    """Scope reticles laid out the IX/STCoP way: STCoP's own nodes as they are, GW-only reticles rebuilt
    on STCoP's layout (GW's layout assumed its engine's scaling and came out stretched in IX-Ray)."""
    st_p = next((os.path.join(r, rel) for r in (ST_COP, ST_BASED) if os.path.isfile(os.path.join(r, rel))), None)
    gw_p = os.path.join(GW_CFG, rel)
    if not st_p:
        return
    def nodes(p):
        t = open(p, 'rb').read().decode('cp1251', 'replace')
        t = re.sub(r'<\?xml[^>]*\?>', '', t)
        t = re.sub(r'<!--.*?-->', '', t, flags=re.S)
        return ET.fromstring('<root>' + t + '</root>')[0]
    st = nodes(st_p)
    have = {n.tag for n in st}
    tmpl = st.find('wpn_crosshair_aug')
    out = [ET.tostring(n, encoding='unicode') for n in st]
    added = 0
    if os.path.isfile(gw_p) and tmpl is not None:
        for n in nodes(gw_p):
            if n.tag in have:
                continue
            tex = n.find('auto_static/texture')
            if tex is None or not (tex.text or '').strip():
                continue
            x = ET.fromstring(ET.tostring(tmpl, encoding='unicode'))
            x.tag = n.tag
            x.find('auto_static/texture').text = tex.text.strip()
            out.append(ET.tostring(x, encoding='unicode'))
            have.add(n.tag)
            added += 1
    write(rel, '<w>\n' + '\n'.join(out) + '\n</w>\n')
    log('%s: STCoP layout, %d GW reticles rebuilt on it' % (rel, added))


def merge_xml(rel, st_root=None):
    """GW's xml with the STCoP top-level nodes it lacks appended."""
    gw_p = os.path.join(GW_CFG, rel)
    st_p = None
    for r in ([st_root] if st_root else [ST_COP, ST_BASED]):
        if os.path.isfile(os.path.join(r, rel)):
            st_p = os.path.join(r, rel)
            break
    if not st_p:
        return
    gw_t = open(gw_p, 'rb').read().decode('cp1251', 'replace') if os.path.isfile(gw_p) else '<w>\n</w>'
    st_t = open(st_p, 'rb').read().decode('cp1251', 'replace')

    def nodes(t):
        body = re.sub(r'<\?xml[^>]*\?>', '', t)
        body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
        root = ET.fromstring('<root>' + body + '</root>')[0]
        return root

    gw_root, st_root_node = nodes(gw_t), nodes(st_t)
    key = (lambda n: (n.tag, n.get('id'))) if gw_root.find('file') is not None or gw_root.tag == 'w' and gw_root.find('texture') is not None else (lambda n: (n.tag, n.get('id')))
    have = {key(n) for n in gw_root}
    if gw_root.find('file') is not None:
        # texture descriptions: add the STCoP texture ids GW lacks, file by file
        gw_ids = {t.get('id') for t in gw_root.iter('texture')}
        add = []
        for n in st_root_node:
            if n.tag != 'file':
                continue
            for t in [t for t in n if t.tag == 'texture' and t.get('id') in gw_ids]:
                n.remove(t)
            if len(n):
                add.append(n)
    else:
        add = [n for n in st_root_node if key(n) not in have]
    if not add:
        return
    extra = '\n'.join(ET.tostring(n, encoding='unicode') for n in add)
    close = gw_t.rfind('</')
    merged = gw_t[:close] + '\n<!-- STCoP Weapon Pack -->\n' + extra + '\n' + gw_t[close:]
    write(rel, merged)
    log('%s: %d STCoP nodes added' % (rel, len(add)))


if __name__ == '__main__':
    main()
