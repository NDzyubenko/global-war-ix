"""Layer 65_gw_guns: first person animations of "AK Reanimation" (the ones GAMMA uses) on OUR rifles.

usage: python gen_gw_gamma_guns.py <weapons.ltx> <stcop meshes dir> <hands ogf> <AK Reanimation\\gamedata> <out layer dir>

The hands have the same 42 bones in both games, so their motions are taken as they are (renamed gm_*). The guns are different
meshes: SHIFT is where a point of GAMMA's rifle is on ours (from the charging handle, the trigger and the magazine well), the
movements of the magazine, bolt, trigger and magazine catch are carried over about the same places of the gun, and the gun
is put into the new hands with item_position. The aiming numbers of every sight are computed so that in aim the gun
stands exactly where it stood with the old hands. The result holds other people's work: for the user's game, not for the repo.
"""
import os, re, shutil, struct, sys
import numpy as np
from xr_motions import T, get_hpb, hpb, motion, ogf, omf, pose, enc, write

SHIFT = np.array([0, -.0325, -.2355])
SHIFT_GL = np.array([0, -.035, -.22])
HANDS_POS, HANDS_ROT = (-0.000318, 0.000213, 0.040481), (0.002562, 0.001138, 0)     # hands_position of GAMMA's AKs
BONES = {'bolt': 'zatvor', 'mag30': 'magazin', 'bullet': 'bullets', 'fics': 'lock', 'spusk': 'trigger'}
# gun: (hands variant, magazine, sound)
GUNS = {'wpn_ak74': ('ak', '', 'plastic'), 'wpn_akm': ('ak', '_762', 'metal'), 'wpn_ak103': ('ak', '_762', 'plastic'),
        'wpn_rpk': ('rpk', '_762', 'metal'), 'wpn_rpk74': ('rpk', '', 'plastic')}
# hud line: (hands, gun, speed); %(k)s kind of the rifle, %(m)s magazine
LINES = {
    'show': ('ak_hand_draw', 'idle', 1), 'hide': ('ak_hand_holster', 'idle', 1), 'idle': ('ak_hand_idle', 'idle', 1),
    'bore': ('ak_hand_bored', 'idle', 1), 'idle_aim': ('ak_hand_idle_aim', 'idle', 1),
    'idle_moving': ('ak_hand_moving', 'idle', .9), 'idle_moving_slow': ('ak_hand_moving', 'idle', .75),
    'idle_moving_crouch': ('ak_hand_moving', 'idle', .7), 'idle_moving_slow_crouch': ('ak_hand_moving', 'idle', .6),
    'idle_sprint': ('ak_hand_sprint', 'idle', 1.1), 'firemode': ('ak_hand_firemode', 'idle', 1),
    'shoot': ('ak_hand_shoot', 'shoot', 1), 'shoot_aim': ('ak_hand_shoot_aim', 'shoot', 1),
    'shoot_aim_scope': ('ak_hand_shoot_aim', 'shoot', 1),
    'reload': ('%(k)s_hand_reload%(m)s', 'gm_%(k)s_reload', 1), 'reload_empty': ('%(k)s_hand_reload_empty%(m)s', 'gm_%(k)s_reload_empty', 1),
    'reload_jammed': ('ak_hand_unjam', 'gm_ak_unjam', 1)}
LINES_G = {
    'bore': ('gl_ak_hand_idle', 'idle_gl', 1),
    'show': ('gl_ak_hand_draw', 'idle_gl', 1), 'hide': ('gl_ak_hand_holster', 'idle_gl', 1), 'idle': ('gl_ak_hand_idle', 'idle_gl', 1),
    'idle_aim': ('gl_ak_hand_idle_aim', 'idle_gl', 1), 'reload': ('gl_ak_hand_reload', 'gm_gl_reload', 1),
    'shoot': ('gl_ak_hand_shoot', 'shoot_gl', 1), 'shoot_aim': ('gl_ak_hand_shoot', 'shoot_gl', 1),
    'idle_sprint': ('gl_ak_hand_sprint', 'idle_gl', 1.1), 'idle_moving': ('gl_ak_hand_moving', 'idle_gl', .9),
    'idle_moving_slow': ('gl_ak_hand_moving', 'idle_gl', .75), 'idle_moving_crouch': ('gl_ak_hand_moving', 'idle_gl', .7),
    'idle_moving_slow_crouch': ('gl_ak_hand_moving', 'idle_gl', .6), 'switch': ('ak_to_gl', 'on_g', 1)}


def sections(path):
    own, up, cur = {}, {}, None
    for line in open(path, encoding='cp1251', errors='replace'):
        line = line.split(';')[0].strip()
        m = re.match(r'\[(.+?)\]\s*(?::(.*))?$', line)
        if m:
            cur = m[1].strip(); own[cur] = {}; up[cur] = [x.strip() for x in (m[2] or '').split(',') if x.strip()]
        elif '=' in line and cur:
            k, v = line.split('=', 1); own[cur][k.strip()] = v.strip()
    def full(s):
        d = {}
        for p in up.get(s, []): d.update(full(p))
        d.update(own.get(s, {})); return d
    return own, up, full


def tracks(f, name, sk, root=False):
    """frames x bones of the skeleton, local; the engine overwrites the root of a gun with identity"""
    i = [d['mot'] for d in f.defs if d['name'].lower() == name][0]
    M = motion(f, i); L = np.repeat(sk.local[None], len(M), 0)
    for j in range(M.shape[1]):
        if f.order[j] in sk.bones: L[:, sk.bones.index(f.order[j])] = M[:, j]
    if root: L[:, 0] = np.eye(4)
    return L


def carry(src, sf, name, dst, base, bones, shift, extra=None):
    """motion `name` of the gun src for the gun dst; base = the pose of dst at rest"""
    S = pose(src, tracks(sf, name, src, True)); b = src.local.copy(); b[0] = np.eye(4); B = pose(src, b)
    D = pose(dst, base); n = len(S); W = np.repeat(D[None], n, 0); L = np.repeat(base[None], n, 0); A = T(shift)
    for i, bone in enumerate(dst.bones):
        if not dst.parent[i]: continue
        q = dst.bones.index(dst.parent[i])
        if bone in bones:
            j = src.bones.index(bones[bone])
            W[:, i] = D[i] @ np.linalg.inv(A) @ np.linalg.inv(B[j]) @ S[:, j] @ A
            L[:, i] = W[:, i] @ np.linalg.inv(W[:, q])
        else:
            if extra and bone in extra: L[:, i] = extra[bone][:n]
            W[:, i] = L[:, i] @ W[:, q]
    return L


def rot(ax, a):
    c, s = np.cos(a), np.sin(a); M = np.eye(4)
    if ax == 0: M[1, 1:3] = c, s; M[2, 1:3] = -s, c
    elif ax == 1: M[0, 0] = c; M[0, 2] = -s; M[2, 0] = s; M[2, 2] = c
    else: M[0, :2] = c, s; M[1, :2] = -s, c
    return M


def aim(p, r):
    M = rot(0, r[0]) @ rot(1, r[1]) @ rot(2, r[2]); M[3, :3] = p; return M          # CWeapon::UpdateHudAdditonal


def aim_numbers(M):
    """the inverse of aim(): M = X(a) Y(b) Z(c)"""
    b = np.arcsin(np.clip(-M[0, 2], -1, 1)); c = np.arctan2(M[0, 1], M[0, 0]); a = np.arctan2(M[1, 2], M[2, 2])
    return M[3, :3], (a, b, c)


def attach(p, r):
    M = hpb(*np.radians(r)); M[3, :3] = p; return M


vec = lambda s: np.array([float(x) for x in s.split(',')[:3]])
txt = lambda v: ', '.join('%.6f' % (x + 0.) for x in v)


def main(ltx, meshes, hands, gamma, out):
    own, up, full = sections(ltx); hs = ogf(hands); lead = hs.bones.index('lead_gun')
    A = os.path.join(gamma, 'meshes', 'anomaly_weapons'); W = os.path.join(meshes, 'dynamics', 'weapons')
    src = ogf(os.path.join(A, 'wpn_ak74', 'wpn_ak74_hud.ogf')); sf = omf(os.path.join(A, 'hud_animation', 'wpn_ak_sedulur_hud_animation.omf'))
    H = [omf(os.path.join(A, 'hud_hands_animation', n + '.omf')) for n in ('wpn_ak_hud_hands_animation', 'wpn_akGL_hud_hands_animation', 'wpn_ak_to_gl_transition_animation')]
    old = {}
    for d in ('wpn_ak74/wpn_hand_ak74_hud_animation',):
        f = omf(os.path.join(W, d + '.omf')); old.update({x['name']: f for x in f.defs})
    need, text = set(), ['; Generated by _ixray_port\\gen_gw_gamma_guns.py']

    # the guns: our motion files with GAMMA's motions added
    for file, mesh in (('wpn_ak74/wpn_ak74_hud_animation', 'wpn_ak74/wpn_ak74_hud'), ('wpn_rpk74/wpn_rpk74_hud_animation', 'wpn_rpk74/wpn_rpk74_hud')):
        dst = ogf(os.path.join(W, mesh + '.ogf')); f = omf(os.path.join(W, file + '.omf'))
        order = [f.order[i] for i in range(len(f.order))]; pick = [dst.bones.index(b) for b in order]
        items = [(d, f.d[f.raw[d['mot']][0]:sum(f.raw[d['mot']])]) for d in f.defs]
        names = {d['name'] for d in f.defs}; idle = tracks(f, 'idle', dst, True)[0]
        for name in ('ak_reload', 'ak_reload_empty', 'rpk_reload', 'rpk_reload_empty', 'ak_unjam', 'gl_reload'):
            bones, shift, base, extra = BONES, SHIFT, idle, None
            if name == 'gl_reload':
                if 'idle_gl' not in names: continue
                bones, shift, base = {'grenade': 'grenade'}, SHIFT_GL, tracks(f, 'idle_gl', dst, True)[0]
            if name == 'ak_unjam':
                s = tracks(f, 'revival', dst, True)[:, dst.bones.index('shell')]
                extra = {'shell': s[np.clip(np.arange(200) - 10, 0, len(s) - 1)]}
            L = carry(src, sf, name, dst, base, bones, shift, extra)
            df = dict([d for d in sf.defs if d['name'] == name][0]); df['name'] = 'gm_' + name
            like = [d for d in f.defs if d['name'] == ('reload' if 'reload' in name else 'revival')] or f.defs[:1]
            df['head'] = like[0]['head'][:8] + df['head'][8:12] + like[0]['head'][12:]; df['marks'] = b'\0\0\0\0'
            M = L[:, pick]; M[:, order.index('wpn_body')] = dst.local[0]
            items.append((df, enc(df['name'], M)))
        p = os.path.join(out, 'meshes', 'dynamics', 'weapons', file + '.omf'); os.makedirs(os.path.dirname(p), exist_ok=True)
        write(p, f.ver, f.parts, items)

    # the hud sections
    def hand(n):
        need.add(n); return 'gm_' + n
    for gun, (kind, mag, metal) in GUNS.items():
        base = gun + '_hud'; keys = full(base); v = {'k': kind, 'm': mag}
        olda = keys['anm_idle_aim'].split(',')[0].strip(); oldi = attach(vec(keys['item_position']), vec(keys['item_orientation']))
        oldh = attach(vec(keys['hands_position_16x9']), vec(keys['hands_orientation_16x9']))
        lg = lambda f, n: pose(hs, tracks(f, n, hs))[0, lead]
        new = np.linalg.inv(T(-SHIFT) @ lg(H[0], 'ak_hand_idle_aim') @ attach(HANDS_POS, HANDS_ROT))
        newg = np.linalg.inv(T(-SHIFT) @ lg(H[1], 'gl_ak_hand_idle_aim') @ attach(HANDS_POS, HANDS_ROT))
        text += ['', '![%s]' % base, 'item_position = ' + txt(-SHIFT), 'item_orientation = 0, 0, 0', 'disable_bore = false']
        for x in ('', '_16x9'): text += ['hands_position%s = %s' % (x, txt(HANDS_POS)), 'hands_orientation%s = %s' % (x, txt(HANDS_ROT))]
        wgl = 'anm_idle_w_gl' in keys
        lines = {}
        for k, (h, g, s) in LINES.items():
            for suf, hs_ in (('', ''),) + ((('_w_gl', '_w_gl'),) if wgl else ()):
                h2 = h % v
                h2 = h2 + hs_ if h2 + hs_ in {d['name'] for d in H[0].defs} else h2
                lines['anm_%s%s' % (k, suf)] = (h2, g % v, s)
                if k.startswith('shoot'): lines['anm_%s_last%s' % (k, suf)] = (h2, g % v, s)
        if wgl:
            for k, (h, g, s) in LINES_G.items(): lines['anm_%s_g' % k] = (h, g, s)
            lines['anm_switch'] = ('gl_to_ak', 'off_g', 1)
            for k in ('anm_shoot_aim_scope_sil_w_gl', 'anm_shoot_aim_scope_sil_last_w_gl'):
                if k in keys: lines[k] = lines['anm_shoot_aim_scope_w_gl']
        for k in sorted(lines):
            h, g, s = lines[k]; text.append('%s = %s, %s%s' % (k, hand(h), g, '' if s == 1 else ', %g' % s))
        drop = [k for k in keys if k.startswith('anm_') and k not in lines]
        assert all('sprint_start' in k or 'sprint_end' in k or 'idle_aim_moving' in k for k in drop), drop
        text += ['!' + k for k in sorted(drop)]
        for sec in [base] + [s for s in own if base in up[s]]:
            f = full(sec); n = [] if sec == base else ['', '![%s]' % sec]
            for x in ('', '_16x9'):
                for kind_, inv, on in (('aim', new, olda), ('gl', newg, keys.get('anm_idle_aim_g', '').split(',')[0].strip())):
                    a, b = '%s_hud_offset_pos%s' % (kind_, x), '%s_hud_offset_rot%s' % (kind_, x)
                    if a not in f or not on or (sec != base and a not in own[sec]): continue
                    assert b in f
                    # the gun in aim as it was; what the new hands need for the same place
                    was = oldi @ lg(old[on], on) @ oldh @ aim(vec(f[a]), vec(f[b])); p, r = aim_numbers(inv @ was)
                    assert np.abs(aim(p, r) - inv @ was).max() < 1e-6
                    n += ['%s = %s' % (a, txt(p)), '%s = %s' % (b, txt(r))]
            text += n
        S = r'weapons\gw_ak' + '\\'
        text += ['', '![%s]' % gun, 'snd_reload = %sreload_%s' % (S, metal), 'snd_reload_empty = %sreload_empty_%s' % (S, metal),
                 'snd_reload_misfire = %sunjam' % S, 'snd_changefiremode = %sfiremode' % S, 'snd_bore = %sbored' % S]
        if wgl: text += ['snd_reload_grenade = %sgl_reload' % S]

    # the hands
    items = []; shot = [d['head'][16:] for d in old['ak74_iwp_shoot'].defs if d['name'] == 'ak74_iwp_shoot'][0]
    for f in H:
        for d in f.defs:
            n = d['name']
            base = n[:-1] if n[-1] == '1' else n
            if base in need:
                o, s = f.raw[d['mot']]; body = f.d[o:o + s]; body = b'gm_' + body
                h = d['head'][:12] + struct.pack('<f', 1) + d['head'][16:]
                if 'shoot' in n and not n.startswith('gl_'): h = h[:16] + shot          # blend of a shot as our guns have it
                items.append((dict(d, name='gm_' + n, head=h), body))
    names = {d['name'] for d, _ in items}
    assert {'gm_' + n for n in need} <= names, {'gm_' + n for n in need} - names
    p = os.path.join(out, 'meshes', 'dynamics', 'weapons', 'hud_hands_animation'); os.makedirs(p, exist_ok=True)
    write(os.path.join(p, 'gw_gamma_ak_hand_anims.omf'), H[0].ver, H[0].parts, items)

    # camera movement (not for shots: the recoil is ours), sounds, config
    a = os.path.join(out, 'anims', 'camera_effects', 'weapon'); os.makedirs(a, exist_ok=True); cams = 0
    for n in need:
        c = os.path.join(gamma, 'anims', 'camera_effects', 'weapon', n + '.anm')
        if os.path.isfile(c) and 'shoot' not in n: shutil.copyfile(c, os.path.join(a, 'gm_%s.anm' % n)); cams += 1
    a = os.path.join(out, 'sounds', 'weapons', 'gw_ak'); os.makedirs(a, exist_ok=True)
    for n in ('reload_plastic', 'reload_metal', 'reload_empty_plastic', 'reload_empty_metal', 'unjam', 'firemode', 'bored', 'gl_reload'):
        shutil.copyfile(os.path.join(gamma, 'sounds', 'weapons', 'librarian_ak74', n + '.ogg'), os.path.join(a, n + '.ogg'))
    os.makedirs(os.path.join(out, 'configs'), exist_ok=True)
    open(os.path.join(out, 'configs', 'mod_system_gw_guns.ltx'), 'w', encoding='cp1251', newline='').write('\r\n'.join(text) + '\r\n')
    open(os.path.join(out, 'addon.init'), 'w', newline='').write('name: gw_guns\ndepends:\n  - ixray_core\n')
    print('gen_gw_gamma_guns: %d hand motions, %d camera paths, %d config lines' % (len(items), cams, len(text)))


if __name__ == '__main__':
    main(*sys.argv[1:6])
