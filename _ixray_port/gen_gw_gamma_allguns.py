#!/usr/bin/env python3
"""Layer 72_gw_gamma_guns: GAMMA's guns whole (mesh, pictures, motions of hands and gun, sounds) in the place of the guns we have.

First person: GAMMA's model with its own skeleton and motions goes over as it is, under the file name of ours. Our scopes
(each kind of scope is a model of its own here) are moved over to the new rail, and the aiming numbers of every scope are
computed so that it stands in front of the eye exactly where it stood; without a scope GAMMA's own numbers are used.
World models keep our skeleton, scopes and silencers and get GAMMA's gun, fitted to ours, with fewer triangles.
Nothing of GAMMA's is taken under its own name: pictures are wpn\\gwg\\*, motions gwg_*, sounds weapons\\gw_gamma\\*.
The result holds other people's work: for the user's game, not for the repo.
"""
import glob
import os
import re
import shutil
import struct
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from gen_gw_gamma_ak import V1, V2, child, children, vertices
from gen_gw_gamma_guns import aim, aim_numbers, attach, txt, vec
from xr_motions import T, chunks, enc, hpb, motion, ogf, omf, pose, skin, write, z

SHOTS = re.compile(r'shoot|shot|silnc|silen')
WORLD_TRIANGLES = 14000
ADDON = {'wpn_scope', 'wpn_silencer', 'wpn_launcher', 'grenade', 'grenade1', 'grenade2'}
JUNK = re.compile(r'ammo|bullet|patron|shell|gilza')
BEAM = re.compile(r'laser_beam|pfx_laser|laser_dot|dot_green|dot_red\b|red_dot_reticle')
# what a scope is made of in our models; everything else in a variant is just another paint of the gun
SCOPE = re.compile(r'wpn_addon_scope|crosshair|wpn_mount_|wpn_addon_mount|ots14_scope|p90_scope')
# pictures nobody has under GAMMA's name, but the game or GAMMA has under another
SAME = {'wpn\\wpn_addons\\wpn_addon_silencer\\wpn_addon_sil_pbs1': 'wpn\\wpn_addon_sil_pbs1', 'wpn\\wpn_vihr\\wpn_vihr': 'wpn\\wpn_vihr',
        'wpn\\wpn_ak101\\wpn_ak105_mag': 'wpn\\wpn_ak105_mag', 'wpn\\wpn_addons\\wpn_addon_lfo_lens': 'wpn\\wpn_addons\\wpn_addon_scope_lenses',
        'wpn\\pistols\\wpn_sigp220\\wpn_sig-p220_sk4': 'wpn\\pistols\\wpn_sigp220\\wpn_sig-p229'}
GRENADE = {'grenade', 'grenade1', 'grenade2'}


def pack(cs):
    return b''.join(struct.pack('<2I', t, len(b)) + b for t, b in cs)


# ---------- meshes ----------
class Model:
    """a gun with all its parts in 'root space': the engine puts identity on the root bone of a gun in the hands"""

    def __init__(self, path, idle=None, hud=True):
        self.path, self.g = path, ogf(path)
        self.kids = children(self.g.d)
        g = self.g
        L = g.local.copy()
        if idle is not None:
            f, i = idle
            M = motion(f, i)[0]
            for j, b in f.order.items():
                if b in g.bones:
                    L[g.bones.index(b)] = M[j]
        if hud:
            L[0] = np.eye(4)
        self.G = pose(g, L)
        self.root = g.glob[0] if hud else np.eye(4)
        # some guns have a turned root: the points are kept the way the mesh itself lies, muzzle forward
        self.Q = np.eye(4)
        if hud:
            self.Q[:3, :3] = g.glob[0][:3, :3]
        self.pts = [(P @ self.Q[:3, :3], N @ self.Q[:3, :3]) for P, N in (skin(g, m, self.G) for m in g.m)]

    def bone(self, i):
        m = self.g.m[i]
        return m['bi'][np.arange(len(m['bi'])), m['w'].argmax(1)]

    def name(self, i):
        """the bone of most of a mesh"""
        return self.g.bones[np.bincount(self.bone(i)).argmax()]

    def key(self, i):
        t, s, c = self.kids[i]
        return t.lower(), len(self.g.m[i]['P']), len(self.g.m[i]['f']), tuple(np.round(self.pts[i][0].mean(0), 3))


def cloud(m, only=None, step=.004):
    """points on the gun itself, without addons, cartridges and things parked away from it"""
    g, body, rest = m.g, [], []
    count = np.bincount(np.concatenate([m.bone(i)[me['f'][:, 0]] for i, me in enumerate(g.m)]), minlength=len(g.bones))
    main = (count * [not re.search('mag|klip', n) for n in g.bones]).argmax()
    for i, me in enumerate(g.m):
        if only is not None and i not in only or JUNK.search(me['tex'].lower()) or 'lens' in me['tex'].lower():
            continue
        P, b = m.pts[i][0], m.bone(i)[me['f'][:, 0]]
        for k in np.unique(b):
            n = g.bones[k]
            if n in ADDON or JUNK.search(n):
                continue
            t = P[me['f'][b == k]]
            c = np.concatenate([t.mean(1), t[:, 0], (t[:, 0] + t[:, 1]) / 2, (t[:, 1] + t[:, 2]) / 2])
            (body if k == main else rest).append(c)
    if not body:
        body, rest = rest, []
    tree = cKDTree(np.concatenate(body))
    body += [c for c in rest if np.percentile(tree.query(c)[0], 20) < .012]
    c = np.concatenate(body)
    return c[np.unique(np.floor(c / step).astype(int), axis=0, return_index=True)[1]]


def fit(src, dst, scale=None):
    """k, t: a point p of src is at p * k + t on dst; trimmed closest points from several starts"""
    best, td = None, cKDTree(dst)
    rng = np.random.default_rng(1)
    s = src[rng.permutation(len(src))[:4000]]
    d = dst[rng.permutation(len(dst))[:4000]]
    lo, hi, dlo, dhi = *np.percentile(src, [1, 99], 0), *np.percentile(dst, [1, 99], 0)
    k0 = scale or 1.
    starts = [(k0, dhi - hi * k0), (k0, (dlo + dhi) / 2 - (lo + hi) / 2 * k0), (k0, dlo - lo * k0)]
    if not scale:
        r = (dhi[2] - dlo[2]) / (hi[2] - lo[2])
        starts.append((r, dhi - hi * r))
    for k, t in starts:
        for it in range(60):
            q = s * k + t
            e, i = td.query(q)
            ts = cKDTree(q)
            e2, i2 = ts.query(d)
            a, b = e < np.percentile(e, 70), e2 < np.percentile(e2, 70)
            A, B = np.concatenate([s[a], s[i2[b]]]), np.concatenate([dst[i[a]], d[b]])
            ca, cb = A.mean(0), B.mean(0)
            k = scale or float(np.clip(((A - ca) * (B - cb)).sum() / ((A - ca) ** 2).sum(), .5, 1.75))
            t = cb - ca * k
            t[0] = np.median(B[:, 0] - A[:, 0] * k)
        err = float((e[a].mean() + e2[b].mean()) / 2) + max(0, abs(np.log(k)) - .45)
        if best is None or err < best[2]:
            best = k, t, err
    return best


def top(c, z0, z1, x=.0):
    """height of the upper surface of a gun over a stretch of its length"""
    r = c[(np.abs(c[:, 0] - x) < .012) & (c[:, 2] > z0) & (c[:, 2] < z1)]
    if len(r) < 5:
        return None
    h = [r[(r[:, 2] >= a) & (r[:, 2] < a + .008)][:, 1].max(initial=-9) for a in np.arange(z0, z1, .008)]
    h = [v for v in h if v > -9]
    return float(np.median(h)) if h else None


def in_the_way(m, f, i, axis, r, front):
    """triangles of the gun between the eye and the front of a scope: its iron sights stand right in the sight line"""
    P, b = m.pts[i][0], m.bone(i)[f[:, 0]]
    c = P[f].mean(1)
    near = (np.abs(c[:, 0] - axis[0]) < r) & (np.abs(c[:, 1] - axis[1]) < r) & (c[:, 2] < front)
    if not near.any():
        return near
    # whole parts of a mesh go when they are small, else only what is above the lower edge
    _, w = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    e = w.ravel()[f]
    n = e.max() + 1
    g = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), (n, n))
    lab = connected_components(g, directed=False)[1][e[:, 0]]
    out = near.copy()
    for k in np.unique(lab[near]):
        t = lab == k
        q = P[f[t]].reshape(-1, 3)
        if (np.ptp(q, 0) < (.07, .07, .09)).all():
            out |= t
        else:
            out |= t & (c[:, 1] > axis[1] - 1.6 * r) & (np.abs(c[:, 0] - axis[0]) < 2.2 * r) & (c[:, 2] < front)
    return out


def rigid(me, P, N, bone, fmt, f=None):
    """vertices of a mesh as bound to one bone"""
    tex, shader, c = me
    v = vertices(c)
    v['P'], v['N'], v['m'] = P, N, bone
    return v


def fewer(v, f, target):
    import meshoptimizer as mo
    if len(f) <= target:
        return f
    idx = f.astype(np.uint32).ravel().copy()
    out = np.zeros_like(idx)
    n = mo.simplify(out, idx, v['P'].astype(np.float32).copy(), target_index_count=int(target) * 3, target_error=.02)
    if n > target * 3 * 1.5:                 # seams everywhere: look at the places of the points only
        # (python binding has no lock for them, so points of one place are joined first)
        _, first, w = np.unique(np.round(np.c_[v['P'], v['uv']] if 'uv' in v.dtype.names else v['P'], 4), axis=0, return_index=True, return_inverse=True)
        idx = first[w.ravel()][idx].astype(np.uint32)
        n = mo.simplify(out, idx.copy(), v['P'].astype(np.float32).copy(), target_index_count=int(target) * 3, target_error=.05)
        if n > target * 3 * 1.5:
            n = mo.simplify_sloppy(out, idx.copy(), v['P'].astype(np.float32).copy(), target_index_count=int(target) * 3, target_error=.05)
    return out[:n].reshape(-1, 3).astype(np.int32)


# ---------- textures ----------
class Pictures:
    def __init__(self, tree, out):
        self.tree, self.out, self.done, self.lost = tree, os.path.join(out, 'textures', 'wpn', 'gwg'), {}, set()
        os.makedirs(self.out, exist_ok=True)

    def own(self, tex):
        return 'gwg_' + re.sub(r'^wpn\\', '', tex.lower()).replace('\\', '_').replace(' ', '_')

    def dds(self, src, dst):
        """a copy, not bigger than 2048"""
        d = open(src, 'rb').read()
        h, w, mips = struct.unpack_from('<I', d, 12)[0], struct.unpack_from('<I', d, 16)[0], struct.unpack_from('<I', d, 28)[0]
        cc = d[84:88]
        o = 148 if cc == b'DX10' else 128
        bs = 8 if cc == b'DXT1' or cc == b'DX10' and struct.unpack_from('<I', d, 128)[0] in (70, 71, 72, 79, 80, 81) else 16
        drop = 0
        if cc in (b'DXT1', b'DXT3', b'DXT5', b'DX10', b'ATI2'):
            while max(w, h) > 2048 and mips > 1:
                o2 = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bs
                o, w, h, mips, drop = o + o2, max(1, w // 2), max(1, h // 2), mips - 1, drop + 1
        if drop:
            head = bytearray(d[:148 if cc == b'DX10' else 128])
            struct.pack_into('<I', head, 12, h), struct.pack_into('<I', head, 16, w), struct.pack_into('<I', head, 28, mips)
            struct.pack_into('<I', head, 20, max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bs)
            d = bytes(head) + d[o:]
        open(dst, 'wb').write(d)

    def take(self, tex):
        tex = tex.lower()
        if tex in self.done:
            return self.done[tex]
        p = self.tree.find('textures\\' + tex + '.dds')
        if not p and tex in SAME:
            q = SAME[tex]
            self.done[tex] = self.take(q) if self.tree.find('textures\\' + q + '.dds') else q
            return self.done[tex]
        if not p:
            self.lost.add(tex)
            self.done[tex] = tex            # perhaps the game has it
            return tex
        own = self.own(tex)
        self.done[tex] = 'wpn\\gwg\\' + own
        self.dds(p, os.path.join(self.out, own + '.dds'))
        thm = self.tree.find('textures\\' + tex + '.thm')
        if thm:
            d, new = open(thm, 'rb').read(), b''
            for t, o, s in chunks(d):
                c = d[o:o + s]
                if t == 0x0817 and s > 8:
                    if b'\0' not in c[8:]:      # one file has its length written wrong, and the name is cut
                        c = c[:8] + (tex + '_bump').encode() + b'\0'
                    b = z(c, 8)[0].lower()
                    if b:
                        q = self.tree.find('textures\\' + b + '.dds')
                        if q:
                            bo = self.own(b)
                            self.dds(q, os.path.join(self.out, bo + '.dds'))
                            q2 = self.tree.find('textures\\' + b + '#.dds')
                            if q2:
                                self.dds(q2, os.path.join(self.out, bo + '#.dds'))
                            else:           # the correction of a relief: without it the relief is only less exact
                                self.lost.add(b + '#')
                                self.dds(self.tree.find('textures\\wpn\\wpn_val_bump#.dds'), os.path.join(self.out, bo + '#.dds'))
                            c = c[:8] + ('wpn\\gwg\\' + bo).encode() + b'\0' + c[8 + len(b) + 1:]
                        else:
                            self.lost.add(b)
                new += struct.pack('<2I', t, len(c)) + c
            open(os.path.join(self.out, own + '.thm'), 'wb').write(new)
        else:
            self.lost.add(tex + '.thm')
        return self.done[tex]


# ---------- lines of the settings ----------
WORDS = {'shoot': 'shots', 'shot': 'shots', 'shoots': 'shots', 'shots': 'shots', 'l': 'last', 'last': 'last', 'misfire': 'jammed', 'jammed': 'jammed',
         'jam': 'jammed', 'when': '', 'firemode': 'mode', 'variant1': '?', 'variant2': '?', 'scope': 'scope'}


def words(key):
    """anm_idle_moving_crouch_w_gl_aim -> (idle, {moving, crouch, wgl, aim})"""
    k = key[4:].replace('w_gl', 'wgl').replace('switch_mode', 'mode').replace('walk2sprint', 'idle_sprint_start').replace('sprint2walk', 'idle_sprint_end')
    k = k.replace('idle2aim', 'idle_aim_start').replace('aim2idle', 'idle_aim_end').replace('tosprint', 'idle_sprint_start').replace('fromsprint', 'idle_sprint_end')
    k = re.sub(r'^sprint_', 'idle_sprint_', k).replace('add_cartridge', 'addcartridge').replace('ammo_check', 'ammocheck')
    w = [WORDS.get(x, x) for x in re.sub(r'\d$', '', k).split('_')] if not re.search(r'_\d(_|$)', k) else [WORDS.get(x, x) for x in k.split('_')]
    return w[0], frozenset(x for x in w[1:] if x)


MUST = {'g', 'wgl', 'start', 'end', 'sprint', 'reload'}
WEIGHT = {'aim': 8, 'empty': 4, 'jammed': 3, 'moving': 6, 'crouch': 2, 'slow': 1, 'last': 1, 'scope': 0, 'sprint': 20}


def once(key):
    """played once and waited for: the engine must see its end (esmStopAtEnd)"""
    a, w = words(key)
    return a != 'idle' or bool({'start', 'end'} & w)


def stop(d):
    h = d['head']
    return dict(d, head=struct.pack('<I', struct.unpack_from('<I', h)[0] | 2) + h[4:])


def stops(d):
    return bool(struct.unpack_from('<I', d['head'])[0] & 2)


def pick(key, theirs):
    """GAMMA's line that says the same, or the nearest one that says less"""
    a, w = words(key)
    best = None
    for (b, v), line in theirs.items():
        if a != b or '?' in v or not v <= w or (w - v) & MUST:
            continue
        if any(x.isdigit() for x in v - w) or a == 'reload' and any(x.isdigit() for x in w - v):
            continue                     # reload_1 is another reload; idle_aim_0 may be just idle_aim
        if a == 'reload' and 'jammed' in w and 'jammed' not in v:
            s = -5
        else:
            s = sum(WEIGHT.get(x, 1) for x in v)
        if best is None or s > best[0]:
            best = s, line
    return best and best[1]


# ---------- adding a bone, motions ----------
def add_bone(d, name):
    """one more bone on the root, lying at the root"""
    out = []
    for t, o, s in chunks(d):
        c = d[o:o + s]
        if t == 13:
            n, = struct.unpack_from('<I', c)
            root, p = z(c, 4)
            c = struct.pack('<I', n + 1) + c[4:] + name.encode() + b'\0' + root.encode() + b'\0' + c[p + 1:p + 61]
        elif t == 16:
            _, p = z(c, 4)
            e = p + 112 + 4 + 48 + 8 + 4 + 8 + (4 if struct.unpack_from('<I', c)[0] > 0 else 0)
            one = c[:e] + bytes(24) + c[e + 24:e + 40]
            c = c + one
        out.append((t, c))
    return pack(out)


def raw(f, d):
    o, s = f.raw[d['mot']]
    return f.d[o:o + s]


def load_omf(path):
    """some files count their motions wrongly: the names then tell which is which"""
    f = omf(path)
    if any(d['mot'] not in f.raw for d in f.defs):
        at = {z(f.d, o)[0].lower(): i for i, (o, s) in f.raw.items()}
        f.defs = [dict(d, mot=at[d['name'].lower()]) for d in f.defs if d['name'].lower() in at]
        f.fixed = True
    return f


def frozen(f, d):
    """a motion that keeps its first pose"""
    M = motion(f, d['mot'])
    return enc(d['name'], np.repeat(M[:1], len(M), 0))


def copy_omf(f, path, extra, fix=(), hold=()):
    """a motion file as it is, with still tracks for added bones"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not extra and not fix and not hold and not hasattr(f, 'fixed'):
        open(path, 'wb').write(f.d)
        return
    parts, n = [(a, list(l)) for a, l in f.parts], len(f.order)
    still = b''
    for i, b in enumerate(extra):
        parts[0][1].append((b, n + i))
        still += bytes([2]) + struct.pack('<4h3f', 0, 0, 0, 32767, 0, 0, 0)
    write(path, f.ver, parts, [(stop(d) if d['name'].lower() in fix else d, (frozen(f, d) if d['name'].lower() in hold else raw(f, d)) + still) for d in f.defs])


def seconds(f, d):
    b = raw(f, d)
    return struct.unpack_from('<I', b, b.index(0) + 1)[0] / 30 / max(.01, d['speed'])


class Hands:
    """GAMMA's hand motions by name, the strongest file first"""

    def __init__(self, tree, prefer=()):
        self.at, self.used, self.files = {}, {}, {}
        for k, p in tree.files.items():
            if k.endswith('.omf') and ('hand' in k.rsplit('\\', 1)[1] or 'hud_hands_animation' in k):
                f = self.files[p] = omf(p)
                for d in f.defs:
                    self.at.setdefault(d['name'].lower(), (f, d))

    def group(self, name):
        """the engine plays a random one of name, name0..name7"""
        name = name.lower()
        return [n for n in [name] + [name + str(i) for i in range(8)] if n in self.at]

    def use(self, name, once=False):
        """gwo_ - the same motion that stops at its end, for the lines the engine waits for"""
        g = self.group(name)
        pre = 'gwo_' if once and not all(stops(self.at[n][1]) for n in g) else 'gwg_'
        for n in g:
            self.used[pre + n] = self.at[n]
        return pre + name.lower()

    def write(self, out):
        by = {}
        for n, (f, d) in sorted(self.used.items()):
            by.setdefault((f.ver, str(f.parts)), []).append((f, n, d))
        d0 = os.path.join(out, 'meshes', 'dynamics', 'weapons', 'hud_hands_animation')
        os.makedirs(d0, exist_ok=True)
        for i, l in enumerate(by.values()):
            write(os.path.join(d0, 'gw_gamma_guns_%d.omf' % i), l[0][0].ver, l[0][0].parts, [(dict(stop(d) if n[:4] == 'gwo_' else d, name=n), n[:4].encode() + raw(f, d)) for f, n, d in l])
        return len(self.used)


# ---------- a gun ----------
SOUNDS = {'snd_reload': ('snd_reload',), 'snd_reload_empty': ('snd_reload_empty', 'snd_reload'), 'snd_reload_misfire': ('snd_reload_misfire', 'snd_misfire_reload'),
          'snd_reload_jammed': ('snd_reload_misfire', 'snd_misfire_reload'), 'snd_changefiremode': ('snd_switch_mode',), 'snd_switch_mode': ('snd_switch_mode',),
          'snd_draw': ('snd_draw',), 'snd_draw_empty': ('snd_draw',), 'snd_holster': ('snd_holster',), 'snd_holster_empty': ('snd_holster',), 'snd_bore': ('snd_bore',),
          'snd_reload_grenade': ('snd_reload_grenade',), 'snd_switch': ('snd_switch',), 'snd_open': ('snd_open',), 'snd_add_cartridge': ('snd_add_cartridge',),
          'snd_close': ('snd_close_weapon', 'snd_close'), 'snd_reload_1': ('snd_reload_1',)}


class Gun:
    def __init__(self, env, name, their, **opt):
        self.e, self.n, self.t, self.opt, self.log = env, name, their, opt, []
        S = opt.get('cfg') or env.S
        self.H, self.W = S.full('wpn_%s_hud' % their), S.full('wpn_%s' % their)
        self.S = S
        v = opt.get('mesh') or self.H['item_visual'].lower()
        self.path = env.T.find('meshes\\' + v + ('' if v.endswith('.ogf') else '.ogf'))
        assert self.path, 'no mesh ' + v
        d = open(self.path, 'rb').read()
        C = {t: (o, s) for t, o, s in chunks(d)}
        refs = []
        if 24 in C:
            o = C[24][0]
            n, = struct.unpack_from('<I', d, o)
            o += 4
            for _ in range(n):
                x, o = z(d, o)
                refs.append(x)
        elif 19 in C:
            refs = z(d, C[19][0])[0].split(',')
        self.refs = [(r, load_omf(p)) for r in refs for p in [env.T.find('meshes\\' + r.strip() + ('' if r.lower().endswith('.omf') else '.omf'))] if p]
        self.motions = {}
        for r, f in self.refs:
            for x in f.defs:
                self.motions.setdefault(x['name'].lower(), (f, x))
        assert self.motions, 'no motions'
        self.idle = 'idle' if 'idle' in self.motions else None
        self.lines()
        f, x = self.motions[self.L['idle'][1]]
        self.m = Model(self.path, (f, x['mot']))
        self.c = cloud(self.m)

    def lines(self):
        """GAMMA's hud lines: words -> (hands, gun, speed)"""
        self.L, self.theirs = {}, {}
        for k, v in {**self.H, **self.opt.get('add', {})}.items():
            if not k.startswith('anm_'):
                continue
            p = [x.strip() for x in v.split(',')]
            h = p[0].lower()
            if not self.e.hands.group(h):
                self.log.append('no hand motion %s for %s' % (h, k))
                continue
            g = p[1].lower() if len(p) > 1 and p[1] else ''
            sp = p[2] if len(p) > 2 else ''
            if re.match(r'^[\d.]+$', g):
                g, sp = '', g
            if g not in self.motions:
                g = h if h in self.motions else self.idle or sorted(self.motions)[0]
            try:
                sp = float(sp or 1)
            except ValueError:
                sp = 1.
            self.theirs[words(k)] = h, g, sp
            self.L[k[4:]] = h, g, sp
        loop, one = {v[1] for k, v in self.L.items() if not once('anm_' + k)}, {v[1] for k, v in self.L.items() if once('anm_' + k)}
        self.fix = {n for n in one - loop if not stops(self.motions[n][1])}
        assert 'idle' in self.L and 'show' in self.L and 'hide' in self.L, sorted(self.L)

    def lead(self, line):
        f, d = self.e.hands.at[self.e.hands.group(line[0])[0]]
        return lead_gun(self.e.hs, f, d)

    def base(self, aimed):
        """camera matrix of the gun's root without the aiming numbers"""
        H = self.H
        g = lambda k: vec(H.get(k, '0,0,0'))
        hp = lambda k: vec(H.get(k + '_16x9', H.get(k, '0,0,0')))
        return attach(g('item_position'), g('item_orientation')) @ self.lead(aimed) @ attach(hp('hands_position'), hp('hands_orientation'))


def off(a, b):
    """how far two poses of the gun are, metres (a turn counts at 20 cm)"""
    turn = np.arccos(np.clip((np.trace(a[:3, :3].T @ b[:3, :3]) - 1) / 2, -1, 1))
    return np.linalg.norm(a[3, :3] - b[3, :3]) + turn * .2


def lead_gun(hs, f, d):
    M = motion(f, d['mot'])[0]
    L = hs.local.copy()
    for j, b in f.order.items():
        if b in hs.bones:
            L[hs.bones.index(b)] = M[j]
    return pose(hs, L)[hs.bones.index('lead_gun')]


class Env:
    def __init__(self, tree, settings, own, up, full, ours, hands_ogf, out):
        self.T, self.S, self.own, self.up, self.full, self.ours, self.out = tree, settings, own, up, full, ours, out
        self.hs, self.hands = ogf(hands_ogf), Hands(tree)
        self.pics, self.text, self.snd, self.omfs = Pictures(tree, out), [], {}, {}
        self.old = {}
        for p in glob.glob(os.path.join(ours, 'meshes', '**', '*.omf'), recursive=True):
            if 'hand' in os.path.basename(p):
                f = omf(p)
                for d in f.defs:
                    self.old.setdefault(d['name'].lower(), (f, d))
        self.by = {}                         # file of a model -> our hud sections with it
        for s in own:
            if s.endswith('_hud') or 'item_visual' in own[s]:
                v = full(s).get('item_visual', '').lower()
                if v:
                    self.by.setdefault(v[:-4] if v.endswith('.ogf') else v, []).append(s)
        self.users = {}
        for s in own:
            h = full(s).get('hud')
            if h:
                self.users.setdefault(h, []).append(s)

    def where(self, vis):
        return os.path.join(self.ours, 'meshes', vis.replace('\\', '/') + '.ogf')

    # -------- first person
    def hud(self, gun, base_vis, variants):
        m, g = gun.m, gun.m.g
        ours = Model(self.where(base_vis), self.rest(base_vis))
        oc = cloud(ours)
        k, t, err = fit(oc, gun.c)
        gun.fit = k, t, err
        ks = 1. if abs(k - 1) < .1 else k          # GAMMA made some guns much bigger: then the scope grows too, and the eye steps back
        gl = any(k_.endswith('_g') for s in self.by[base_vis] for k_ in self.full(s))
        drop = {'wpn_scope'} | (set() if gl or gun.opt.get('rocket') else {'wpn_launcher', 'grenade', 'grenade1', 'grenade2'}) | set(gun.opt.get('hide', ()))
        sil = ('wpn_silencer' in g.bones and any((m.bone(i) == g.bones.index('wpn_silencer')).any() for i in range(len(g.m)))) or gun.opt.get('nosil')
        kept = []
        skip = re.compile(gun.opt.get('skip', '$^'))
        for i, (tex, shader, c) in enumerate(m.kids):
            if BEAM.search(tex.lower()) or skip.search(tex.lower()):
                continue
            f, b = g.m[i]['f'], m.bone(i)
            mask = np.array([n not in drop for n in g.bones])[b[g.m[i]['f'][:, 0]]]
            if not mask.any():
                continue
            own = self.pics.take(tex)
            c = dict(c)
            sh = shader if 'laser' not in shader else 'models\\model'
            c[2] = own.encode() + b'\0' + sh.encode() + b'\0'
            if not mask.all():
                c[4] = struct.pack('<I', int(mask.sum()) * 3) + f[mask].astype('<u2').tobytes()
                c.pop(6, None)
            kept.append((i, c, f[mask]))
        base_keys = {ours.key(i) for i in range(len(ours.kids))}
        need, moved = set(), {}
        sight = {ours.key(i) for i in range(len(ours.kids)) if SCOPE.search(ours.kids[i][0].lower()) or ours.name(i) == 'wpn_scope'}
        builtin = gun.opt.get('builtin', False)
        tube = gl and not any((m.bone(i) == g.bones.index('wpn_launcher')).any() for i in range(len(g.m)) if 'wpn_launcher' in g.bones)
        for vis in [base_vis] + variants:
            v = ours if vis == base_vis else Model(self.where(vis), self.rest(vis))
            extra = []
            for i in range(len(v.kids)):
                n = v.name(i)
                if n == 'wpn_scope':
                    extra.append((i, 'wpn_scope'))
                elif n == 'wpn_silencer':
                    if not sil:
                        extra.append((i, 'wpn_silencer'))
                elif n == 'wpn_launcher' or n in GRENADE:
                    if tube:
                        extra.append((i, n))
                elif (vis != base_vis and v.key(i) not in base_keys or builtin) and SCOPE.search(v.kids[i][0].lower()) and not JUNK.search(n):
                    extra.append((i, None))
            sc = [i for i, n in extra if n in (None, 'wpn_scope')]
            if builtin == 'lens':
                extra = [(i, n) for i, n in extra if re.search('lens|crosshair', v.kids[i][0].lower())]
            d = np.zeros(3)
            if sc:
                P = np.concatenate([v.pts[i][0] for i in sc])
                lo, hi = P.min(0), P.max(0)
                a = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
                a[0] = 0
                d = a * k + t - a
                za, zb = lo[2] + .01, max(lo[2] + .03, hi[2] - .01)
                vc = oc if v is ours else cloud(v, {i for i in range(len(v.kids))} - {i for i, _ in extra})
                h1, h2 = top(vc, za, zb), top(gun.c, za + d[2], zb + d[2], t[0])
                if h1 is not None and h2 is not None and abs(h2 - (h1 * k + t[1])) < .05:
                    d[1] += h2 - (h1 * k + t[1])
                d = d + np.array(gun.opt.get('scope', (0, 0, 0)))
                d = (ks, d + a * (1 - ks))       # a scope point p goes to p * ks + d
            moved[vis] = d if sc else None
            need |= {n for _, n in extra if n and n not in g.bones}
            v.extra = extra
            self.rest_q = getattr(self, 'rest_q', {})
            self.rest_q[vis] = np.linalg.inv(v.Q)
            moved[vis, 'v'] = v
        if 'irons' in gun.opt:               # what our gun has and its variant with a scope has not
            a = Model(self.where(gun.opt['irons']), self.rest(gun.opt['irons']))
            tr = cKDTree(np.concatenate([p for p, _ in a.pts]))
            gun.irons = []
            for i in range(len(ours.kids)):
                f = ours.g.m[i]['f']
                far = (tr.query(ours.pts[i][0])[0] > .0005)[f].any(1)
                if far.any():
                    gun.irons.append((i, f[far]))
            P = np.concatenate([ours.pts[i][0][np.unique(f)] for i, f in gun.irons])
            h1, h2 = P[:, 1].min(), top(gun.c, *(P[:, 2].min() * k + t[2], P[:, 2].max() * k + t[2]), t[0])
            moved[base_vis] = k, t + np.array([0, h2 - (h1 * k + t[1]), 0])
            gun.log.append('irons %d, lifted %.3f' % (sum(len(f) for _, f in gun.irons), h2 - (h1 * k + t[1])))
        self.bones = sorted(need)
        src = g.d
        for n in self.bones:
            src = add_bone(src, n)
        names = g.bones + self.bones
        refs = b''
        for r, f in gun.refs:
            hold = set(gun.opt.get('hold', ())) & {x['name'].lower() for x in f.defs}
            fix = gun.fix & {x['name'].lower() for x in f.defs}
            key = r.lower() + '|' + ','.join(self.bones) + '|' + ','.join(sorted(fix | hold)) + ('hold' if hold else '')
            if key not in self.omfs:
                own = 'dynamics\\weapons\\gw_gamma\\' + re.sub(r'\W+', '_', r.lower().split('weapons\\')[-1]) + ('_' + gun.n if self.bones or fix or hold else '')
                copy_omf(f, os.path.join(self.out, 'meshes', own.replace('\\', '/') + '.omf'), self.bones, fix, hold)
                self.omfs[key] = own
            refs += self.omfs[key].encode() + b'\0'
        n = len(gun.refs)
        for vis in [base_vis] + variants:
            v, kids = moved[vis, 'v'], []
            d = moved[vis] if moved[vis] is not None else (1., np.zeros(3))
            line = None
            x = [i for i, n in v.extra if n != 'wpn_silencer' and 'crosshair' in v.kids[i][0].lower()]
            if moved[vis] is not None and x and (vis != base_vis or gun.opt.get('builtin') is True):   # an attachable scope may be off
                q = np.concatenate([v.pts[i][0] for i in x]) * d[0] + d[1]
                al = np.concatenate([v.pts[i][0] for i, n in v.extra if n in (None, 'wpn_scope')]) * d[0] + d[1]
                line = (q.min(0) + q.max(0)) / 2, gun.opt.get('tube', .011) * d[0], al[:, 2].max()
            cut = 0
            for i, c, f in kept:
                if line:
                    bad = in_the_way(m, f, i, *line)
                    if bad.any():
                        cut += int(bad.sum())
                        if bad.all():
                            continue
                        c = dict(c)
                        c[4] = struct.pack('<I', int((~bad).sum()) * 3) + f[~bad].astype('<u2').tobytes()
                        c.pop(6, None)
                kids.append(pack(c.items()))
            if cut:
                gun.cut = {**getattr(gun, 'cut', {}), vis.rsplit('\\', 1)[1].replace('_hud', '')[-14:]: cut}
            for i, bone, f in [(i, n, v.g.m[i]['f']) for i, n in v.extra] + ([(i, None, f) for i, f in gun.irons] if vis == base_vis and hasattr(gun, 'irons') else []):
                tex, shader, c = v.kids[i]
                P, N = v.pts[i]
                sh = P * k + t if bone not in (None, 'wpn_scope') else P * d[0] + d[1]
                R = np.linalg.inv(m.Q) @ m.root
                q = vertices(c)
                q['P'] = (np.c_[sh, np.ones(len(sh))] @ R)[:, :3]
                q['N'] = N @ R[:3, :3]
                q['m'] = names.index(bone) if bone else 0
                kids.append(child(tex, shader, 0x12071980, q, f))
            out = [(t_, b_) for t_, b_ in ((t_, src[o:o + s]) for t_, o, s in chunks(src)) if t_ not in (14, 15, 17, 19, 24)]
            out = [(9, pack(enumerate(kids))) if t_ == 9 else (t_, b_) for t_, b_ in out]
            out.append((24, struct.pack('<I', n) + refs))
            p = os.path.join(self.out, 'meshes', vis.replace('\\', '/') + '.ogf')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(pack(out))
            self.config(gun, vis, moved[vis], vis == base_vis)

    def rest(self, vis):
        """the pose of our gun in calm hands"""
        s = self.by[vis][0]
        d = open(self.where(vis), 'rb').read()
        C = {t: (o, s_) for t, o, s_ in chunks(d)}
        if 24 in C:
            o = C[24][0] + 4
            refs = []
            for _ in range(struct.unpack_from('<I', d, o - 4)[0]):
                x, o = z(d, o)
                refs.append(x)
        else:
            refs = z(d, C[19][0])[0].split(',') if 19 in C else []
        for r in refs:
            p = os.path.join(self.ours, 'meshes', r.strip().lower().replace('\\', '/') + '.omf')
            if os.path.isfile(p):
                f = omf(p)
                for x in f.defs:
                    if x['name'].lower() == 'idle':
                        return f, x['mot']
        return None

    # -------- settings
    def config(self, gun, vis, d, is_base):
        H, hands = gun.H, self.hands
        num = {}
        for x in ('', '_16x9'):
            for k in ('hands_position', 'hands_orientation'):
                num[k + x] = H.get(k + '_16x9', H.get(k, '0,0,0'))
        for k in ('item_position', 'item_orientation'):
            num[k] = H.get(k, '0,0,0')
        for k in ('fire_bone', 'fire_point', 'fire_bone2', 'fire_point2', 'shell_bone', 'shell_point', 'shell_dir'):
            if k in H:
                num[k] = H[k]
        num.setdefault('fire_bone2', num['fire_bone']), num.setdefault('fire_point2', num['fire_point'])
        num.setdefault('shell_dir', '0.0, 1.0, 0.0')
        for k in ('fire_bone', 'fire_bone2', 'shell_bone'):
            if num.get(k, '').lower() not in gun.m.g.bones:
                num[k] = gun.m.g.bones[0]
        root = self.by_root(vis, gun)
        for s in self.by[vis]:
            f, lines, gone = self.full(s), [], []
            for k in sorted(f):
                if not k.startswith('anm_'):
                    continue
                l = pick(k, gun.theirs) or self.nearly(k, gun)
                a, w = words(k)
                if l and a == 'idle' and {'aim', 'moving'} <= w and l[0] != gun.L['idle_aim'][0] and off(gun.lead(l), gun.lead(gun.L['idle_aim'])) > (.03 if any('aim' in v and x == l for (_, v), x in gun.theirs.items()) else .008):
                    l = gun.L['idle_aim_g' if 'g' in w and 'idle_aim_g' in gun.L else 'idle_aim']     # GAMMA has no steps with this gun at the eye
                if l:
                    lines.append('%s = %s, %s%s' % (k, hands.use(l[0], once(k)), l[1], '' if l[2] == 1 else ', %g' % l[2]))
                    if k in ('anm_reload', 'anm_reload_empty'):
                        gun.reload = getattr(gun, 'reload', {})
                        gun.reload[k[4:]] = l
                else:
                    lines.append('!' + k)
                    gone.append(k)
            assert not {'anm_shoot', 'anm_shots', 'anm_idle', 'anm_show', 'anm_hide', 'anm_idle_moving', 'anm_idle_sprint', 'anm_idle_aim'} & set(gone), (s, gone)
            gun.gone = getattr(gun, 'gone', set()) | set(gone)
            lines += ['%s = %s' % kv for kv in num.items()]
            lines.append('disable_bore = ' + ('false' if any('bore' in x and x[0] != '!' for x in lines) else 'true'))
            same = not gun.opt.get('builtin') and 'irons' not in gun.opt and all(f.get(k) == self.full(root).get(k) for k in ('aim_hud_offset_pos', 'aim_hud_offset_rot', 'aim_hud_offset_pos_16x9', 'aim_hud_offset_rot_16x9'))
            for kind, a in (('aim', 'idle_aim'), ('gl', 'idle_aim_g')):
                kp, kr = kind + '_hud_offset_pos', kind + '_hud_offset_rot'
                l = pick('anm_' + a, gun.theirs)
                if kp not in f and kp + '_16x9' not in f or not l:
                    continue
                if kind == 'aim' and d is not None and not same:
                    old = f['anm_idle_aim'].split(',')[0].strip().lower()
                    old = self.old.get(old) or self.old.get(old + '0') or self.old.get(old + '1')
                    if not old:
                        gun.log.append('no old aim motion of ' + s)
                        continue
                    hp = lambda k: vec(f.get(k + '_16x9', f.get(k, '0,0,0')))
                    was = attach(vec(f.get('item_position', '0,0,0')), vec(f.get('item_orientation', '0,0,0'))) @ lead_gun(self.hs, *old) @ attach(hp('hands_position'), hp('hands_orientation')) \
                        @ aim(vec(f.get(kp + '_16x9', f.get(kp))), vec(f.get(kr + '_16x9', f.get(kr))))
                    was = self.rest_q[vis] @ was                       # as the points of the model lie
                    was[3, :3] = was[3, :3] * d[0] - d[1] @ was[:3, :3]
                    p, r = aim_numbers(np.linalg.inv(gun.base(l)) @ gun.m.Q @ was)
                    p, r = txt(p), txt(r)
                else:
                    p, r = H.get(kp + '_16x9', H.get(kp)), H.get(kr + '_16x9', H.get(kr))
                    if p is None:
                        gun.log.append('no %s numbers' % kind)
                        continue
                for x in ('', '_16x9'):
                    lines += ['%s%s = %s' % (kp, x, p), '%s%s = %s' % (kr, x, r)]
            self.text += ['', '![%s]' % s] + lines
            for w in self.users.get(s, []):
                self.sounds(gun, w)

    @staticmethod
    def nearly(k, gun):
        """a gun without a launcher at GAMMA's: calm hands instead of the lines the engine cannot do without"""
        if not re.search(r'_g(_|$)|w_gl', k) and not k.startswith('anm_switch'):
            return None
        if k.startswith('anm_switch') and 'mode' not in k:
            return pick('anm_firemode', gun.theirs) or pick('anm_switch_mode', gun.theirs) or gun.L['idle']
        k = re.sub(r'_w_gl|_g(?=_|$)', '', k)
        return pick(k, gun.theirs) or (gun.L.get('shots') if 'sho' in k else None)

    def by_root(self, vis, gun):
        s = 'wpn_%s_hud' % gun.n
        return s if s in self.own else self.by[gun.base_vis][0]

    def sounds(self, gun, w):
        f, lines = self.full(w), []
        for k, alt in SOUNDS.items():
            if k not in f:
                continue
            for a in alt:
                v = gun.opt.get('snd', {}).get(a, gun.W.get(a, '')).split(',')[0].strip().lower()
                if v in gun.S.own:
                    x = gun.S.full(v)
                    v = x.get('snd_1_layer', x.get(a, '')).split(',')[0].strip().lower()
                p = v and self.T.find('sounds\\' + v + '.ogg')
                if p:
                    own = 'weapons\\gw_gamma\\' + v.replace('weapons\\', '')
                    self.snd[own] = p
                    lines.append('%s = %s' % (k, own))
                    gun.sounds = getattr(gun, 'sounds', {})
                    gun.sounds[k] = p
                    break
            else:
                gun.nosound = getattr(gun, 'nosound', set()) | {k}
        if lines:
            self.text += ['', '![%s]' % w] + lines

    # -------- world models
    def world(self, gun, base_vis, variants):
        p0 = self.where(base_vis)
        ours = Model(p0, hud=False)
        oc = cloud(ours)
        k, t, err = fit(gun.c, oc)
        gun.wfit = k, t, err
        g, m = gun.m.g, gun.m
        tree = cKDTree(gun.c)
        parts = {}
        total = sum(len(x['f']) for x in g.m)
        for i, (tex, shader, c) in enumerate(m.kids):
            if JUNK.search(tex.lower()) or 'laser' in tex or 'lens' in tex.lower():
                continue
            P, N = m.pts[i]
            f, b = g.m[i]['f'], m.bone(i)
            ok = np.array([n not in ADDON and not JUNK.search(n) for n in g.bones])[b[f[:, 0]]]
            if ok.any():
                ok &= tree.query(P[f].mean(1))[0] < .015
            if not ok.any():
                continue
            v = vertices(c)
            v['P'], v['N'], v['m'] = P * k + t, N, 0
            parts.setdefault(self.pics.take(tex), []).append((v, f[ok]))
        tri = sum(len(f) for l in parts.values() for _, f in l)
        kids, left = [], 0
        for tex, l in parts.items():
            for v, f in l:
                f = fewer(v, f, max(60, len(f) * min(1, WORLD_TRIANGLES / tri)))
                left += len(f)
                kids.append(child(tex, 'models\\model', 0x12071980, v, f))
        keys = {ours.key(i) for i in range(len(ours.kids))}
        for vis in [base_vis] + variants:
            v = ours if vis == base_vis else Model(self.where(vis), hud=False)
            stay = []
            for i in range(len(v.kids)):
                n = v.name(i)
                if n in ADDON or vis != base_vis and v.key(i) not in keys and SCOPE.search(v.kids[i][0].lower()) and not JUNK.search(n):
                    stay.append(pack(v.kids[i][2].items()))
            d = v.g.d
            out = pack((t_, pack(enumerate(kids + stay)) if t_ == 9 else d[o:o + s]) for t_, o, s in chunks(d))
            p = os.path.join(self.out, 'meshes', vis.replace('\\', '/') + '.ogf')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(out)
        gun.wtri = tri, left

    def do(self, name, their, **opt):
        gun = Gun(self, name, their, **opt)
        folder = opt.get('dir', 'wpn_' + name)
        d = os.path.join(self.ours, 'meshes', 'dynamics', 'weapons', folder)
        files = ['dynamics\\weapons\\%s\\%s' % (folder, os.path.basename(p)[:-4]) for p in sorted(glob.glob(os.path.join(d, '*.ogf')))]
        if 'only' in opt:
            files = [f for f in files if re.search(opt['only'], f.rsplit('\\', 1)[1])]
        hud = [f for f in files if f in self.by]
        stem = opt.get('stem', 'wpn_' + name)
        gun.base_vis = 'dynamics\\weapons\\%s\\%s_hud' % (folder, stem)
        assert gun.base_vis in hud, (gun.base_vis, hud[:5])
        self.hud(gun, gun.base_vis, [h for h in hud if h != gun.base_vis])
        w = [f for f in files if f not in self.by and f + '_hud' not in f]
        wb = 'dynamics\\weapons\\%s\\%s' % (folder, opt.get('world', stem))
        used = {(v[:-4] if v.endswith('.ogf') else v) for h in hud for s in self.by[h] for u in self.users.get(s, []) for v in [self.full(u).get('visual', '').lower()]}
        w = [x for x in w if x in used]
        if wb in w:
            self.world(gun, wb, [x for x in w if x != wb])
        else:
            gun.log.append('no world model %s in %s' % (wb, w[:4]))
        gun.count = len(hud), len(w)
        return gun

    def modules(self):
        """where our muzzles, foregrips and magazines sit on the new models: the same tool that did it for the old ones"""
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
        import gen_mod_places as mp
        mp.LAYERS = [self.out + '/']
        places, mags = {}, {}
        for p in sorted(glob.glob(os.path.join(self.out, 'meshes', 'dynamics', 'weapons', 'wpn_*', '*.ogf'))):
            vis = os.path.relpath(p, os.path.join(self.out, 'meshes')).replace('/', '\\')
            _, r, why = mp.place(vis)
            if not r:
                print('no places on', vis, why)
                continue
            own = any(re.search(r'foregrip|vfg|afg|perst|rk_?[012]|_tac_grip', t[0].lower().split('\\')[-1]) for t in children(open(p, 'rb').read()))
            g = 'none' if own or not r['g'] else ', '.join('%.4f' % x for x in r['g']) + (', ' + r['pump'] if r['pump'] else '')
            places[vis[:-4]] = '%s, %s, %s' % (r['bone'], ', '.join('%.4f' % x for x in r['m']), g)
            if r['mags']:
                mags[vis[:-4]] = ', '.join('%s, %s' % (m[0], ', '.join('%.4f' % x for x in m[1:])) for m in r['mags'])
        self.places = places, mags
        self.text += ['', '![gw_mod_places]'] + ['%s = %s' % x for x in places.items()]
        self.text += ['', '![gw_mod_mags]'] + [('%s = %s' % (k, mags[k])) if k in mags else '!' + k for k in places if k.endswith('_hud')]

    def finish(self):
        n = self.hands.write(self.out)
        cams = 0
        a = os.path.join(self.out, 'anims', 'camera_effects', 'weapon')
        os.makedirs(a, exist_ok=True)
        for x in self.hands.used:
            p = self.T.find('anims\\camera_effects\\weapon\\' + x[4:] + '.anm')
            if p and not SHOTS.search(x):
                shutil.copyfile(p, os.path.join(a, x + '.anm'))
                cams += 1
        for own, p in self.snd.items():
            q = os.path.join(self.out, 'sounds', own.replace('\\', '/') + '.ogg')
            os.makedirs(os.path.dirname(q), exist_ok=True)
            shutil.copyfile(p, q)
        os.makedirs(os.path.join(self.out, 'configs'), exist_ok=True)
        self.modules()
        with open(os.path.join(self.out, 'configs', 'mod_system_gw_zz_gamma_guns.ltx'), 'w', encoding='cp1251', newline='') as f:
            f.write('\r\n'.join(['; Generated by _ixray_port\\gen_gw_gamma_allguns.py'] + self.text) + '\r\n')
        with open(os.path.join(self.out, 'addon.init'), 'w', newline='\n') as f:
            f.write('name: gw_gamma_guns\ndepends:\n  - ixray_core\n')
        return n, cams, len(self.snd)
