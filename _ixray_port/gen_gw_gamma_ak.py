#!/usr/bin/env python3
"""Layer 68_gw_ak_look: the AK-74 and the AKM of GAMMA ("AK Reanimation") in the place of ours.

    gen_gw_gamma_ak.py <our .../meshes/dynamics/weapons>[+<the same of a higher layer>...] <AK Reanimation/gamedata> <out folder of the layer>

The maps of the two models differ, so a picture alone cannot be swapped: the rifle itself goes over, fitted to ours by the
muzzle, the front sight and the magazine. Skeleton, scopes, silencer, launcher, cartridges and the places of the modules
stay ours, so motions and aiming are the same. The textures get names of their own (wpn\\gw_ak_...): no file of another
layer is covered. The meshes and pictures are other people's work: not for the repo."""
import glob
import os
import shutil
import struct
import sys

import numpy as np

from xr_motions import chunks, ogf, z

SCALE = 1.062       # our hud rifle against GAMMA's: whole length and the way from the trigger to the muzzle
PARTS = {'zatvor': 'bolt', 'lock': 'fics', 'trigger': 'spusk', 'muzzle': 'spusk', 'wpn_body': 'wpn_body'}
# our folder: mesh of GAMMA, its bone with the magazine, our textures that go away, rise per metre from the front sight
# backwards (GAMMA's rear sight is lower, and our aim looks through ours)
GUNS = {'wpn_ak74': ('wpn_ak74', 'magazin', ('wpn_ak74_', 'wpn_ak74m_'), .0078), 'wpn_akm': ('wpn_akm', 'magazin_empty', ('wpn_akm_',), .003)}
KEEP = 'scope', 'sil', 'crosshair'
V1 = np.dtype([('P', '<f4', 3), ('N', '<f4', 3), ('TB', '<f4', 6), ('uv', '<f4', 2), ('m', '<u4')])
V2 = np.dtype([('m', '<u2', 2), ('P', '<f4', 3), ('N', '<f4', 3), ('TB', '<f4', 6), ('w', '<f4'), ('uv', '<f4', 2)])


def children(d):
    """[(texture, shader, chunks)] of a mesh"""
    o, s = next((o, s) for t, o, s in chunks(d) if t == 9)
    r = []
    for _, a, n in chunks(d, o, o + s):
        c = {t: d[b:b + k] for t, b, k in chunks(d, a, a + n)}
        tex, q = z(c[2], 0)
        r.append((tex, z(c[2], q)[0], c))
    return r


def vertices(c):
    fmt, n = struct.unpack_from('<2I', c[3])
    if fmt in (1, 0x12071980):
        return np.frombuffer(c[3], V1, n, 8).copy()
    v, r = np.frombuffer(c[3], V2, n, 8), np.zeros(n, V1)
    for k in ('P', 'N', 'TB', 'uv'):
        r[k] = v[k]
    r['m'] = np.where(v['w'] > .5, v['m'][:, 1], v['m'][:, 0])
    return r


def child(tex, shader, fmt, v, f):
    """a mesh of a model, without levels of detail"""
    used = np.unique(f)
    new = np.zeros(len(v), int)
    new[used] = np.arange(len(used))
    v, f = v[used], new[f]
    lo, hi = v['P'].min(0), v['P'].max(0)
    mid = (lo + hi) / 2
    head = struct.pack('<2BH10f', 4, 5, 0, *lo, *hi, *mid, float(np.linalg.norm(v['P'] - mid, axis=1).max()))
    r = b''
    for t, b in ((1, head), (2, tex.encode() + b'\0' + shader.encode() + b'\0'), (3, struct.pack('<2I', fmt, len(v)) + v.tobytes()),
                 (4, struct.pack('<I', f.size) + f.astype('<u2').tobytes())):
        r += struct.pack('<2I', t, len(b)) + b
    return r


def texture_name(tex):
    return 'wpn\\gw_ak_' + tex.lower().split('\\')[-1]


def theirs(path, mag):
    """the parts of the rifle: [(texture, shader, vertices, triangles, our bone)], all in one space"""
    g, r = ogf(path), []
    for (tex, shader, c), m in zip(children(g.d), g.m):
        if 'kali_ak' not in tex.lower() or 'ammunition' in tex.lower():
            continue
        v = vertices(c)
        for i in np.unique(v['m']):
            to = 'mag30' if g.bones[i] == mag else PARTS.get(g.bones[i])
            f = m['f'][(v['m'][m['f'][:, 0]] == i)]
            if to and len(f):
                assert (v['m'][f] == i).all()
                r.append((tex, shader, v, f, to))
    return r


def bounds(parts):
    p = np.concatenate([v['P'][np.unique(f)] for v, f in parts])
    return p.min(0), p.max(0)


def fit(path, parts, away, rise, hud_reach):
    d = open(path, 'rb').read()
    g, ours, stay = ogf(path), children(d), []
    body, mag = [], []
    for (tex, shader, c), m in zip(ours, g.m):
        name = tex.split('\\')[-1]
        if name.startswith(away) and not any(k in name for k in KEEP):
            (mag if name.endswith('_mag') else body).append((vertices(c), m['f']))
        else:
            stay.append(c)
    blo, bhi = bounds(body)
    mlo, mhi = bounds(mag)
    glo, ghi = bounds([p[2:4] for p in parts if p[4] != 'mag30'])
    nlo, nhi = bounds([p[2:4] for p in parts if p[4] == 'mag30'])
    # world models are bigger than hud ones: the way from the magazine to the muzzle tells how much
    reach = bhi[2] - mlo[2]
    k = SCALE * reach / (hud_reach or reach)
    move = np.array([(mlo[0] + mhi[0] - k * (nlo[0] + nhi[0])) / 2, bhi[1] - k * ghi[1], bhi[2] - k * ghi[2]])
    fmt = struct.unpack_from('<I', ours[0][2][3])[0]
    out, groups = [], {}
    for tex, shader, v, f, to in parts:
        v = v.copy()
        v['P'] = v['P'] * k + move
        v['P'][:, 1] += (bhi[2] - .06 * k - v['P'][:, 2]) * rise
        v['m'] = g.bones.index(to) if to in g.bones else 0
        groups.setdefault((tex, to if to in g.bones else 'wpn_body'), []).append((shader, v, f))
    for (tex, to), l in groups.items():
        n, vs, fs = 0, [], []
        for shader, v, f in l:
            vs.append(v), fs.append(f + n)
            n += len(v)
        out.append(child(texture_name(tex), 'models\\model', fmt, np.concatenate(vs), np.concatenate(fs)))
    out += [b''.join(struct.pack('<2I', t, len(b)) + b for t, b in c.items()) for c in stay]
    body9 = b''.join(struct.pack('<2I', i, len(b)) + b for i, b in enumerate(out))
    new = b''.join(struct.pack('<2I', t, len(b)) + b for t, b in ((t, body9 if t == 9 else d[o:o + s]) for t, o, s in chunks(d)))
    print('%-28s scale %.3f  stock %+.3f  magazine %+.3f %+.3f  %d -> %d bytes' % (
        os.path.basename(path), k, k * glo[2] + move[2] - blo[2], k * nlo[2] + move[2] - mlo[2], k * nlo[1] + move[1] - mlo[1], len(d), len(new)))
    return new, reach


def textures(names, gamma, out):
    """copies under our names, with the bumps the descriptions speak of"""
    root = os.path.join(gamma, 'textures')
    files = {os.path.relpath(p, root).replace('/', '\\').lower(): p for p in glob.glob(os.path.join(root, 'wpn', '**', '*.*'), recursive=True)}
    dst = os.path.join(out, 'textures', 'wpn')
    os.makedirs(dst, exist_ok=True)
    for tex in sorted({n.lower() for n in names}):
        thm, new = open(files[tex + '.thm'], 'rb').read(), b''
        for t, o, s in chunks(thm):
            c = thm[o:o + s]
            if t == 0x0817:
                bump = z(c, 8)[0].lower()
                own = texture_name(bump)
                c = c[:8] + own.encode() + b'\0' + c[8 + len(bump) + 1:]
                for x in ('', '#'):
                    shutil.copyfile(files[bump + x + '.dds'], os.path.join(dst, own[4:] + x + '.dds'))
            new += struct.pack('<2I', t, len(c)) + c
        own = texture_name(tex)[4:]
        open(os.path.join(dst, own + '.thm'), 'wb').write(new)
        shutil.copyfile(files[tex + '.dds'], os.path.join(dst, own + '.dds'))


def main(weapons, gamma, out):
    names = set()
    for gun, (mesh, mag, away, rise) in GUNS.items():
        parts = theirs(os.path.join(gamma, 'meshes', 'anomaly_weapons', mesh, mesh + '_hud.ogf'), mag)
        names |= {p[0] for p in parts}
        d = os.path.join(out, 'meshes', 'dynamics', 'weapons', gun)
        os.makedirs(d, exist_ok=True)
        reach = None
        # the higher layer wins: 25_gw_sights has the same guns with its own reticles
        ours = {os.path.basename(p): p for w in weapons.split('+') for p in glob.glob(os.path.join(w, gun, '*.ogf'))}
        for path in sorted(ours.values(), key=lambda p: '_hud' not in p):
            new, r = fit(path, parts, away, rise, reach)
            reach = reach or r
            open(os.path.join(d, os.path.basename(path)), 'wb').write(new)
    textures(names, gamma, out)
    with open(os.path.join(out, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: %s\ndepends:\n  - ixray_core\n' % os.path.basename(out.rstrip('/\\'))[3:])


if __name__ == '__main__':
    main(*sys.argv[1:4])
