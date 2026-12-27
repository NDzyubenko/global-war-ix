# Layer 25_gw_sights: clean glass of non-magnified sights and a thinner EOTech frame, made from STCoP's files (read only)
# usage: python gen_gw_sights_assets.py <15_stcop_assets dir> <out layer dir>
import glob, io, os, struct, sys
from PIL import Image, ImageDraw, ImageFilter

SRC, OUT = sys.argv[1:3]
TEX = os.path.join('textures', 'wpn')
GUNS = os.path.join('meshes', 'dynamics', 'weapons')


def save_dds(im, path):
    """DXT5 with a full mip chain"""
    out, level, w = b'', im, im.size[0]
    n = 0
    while True:
        f = io.BytesIO()
        side = max(level.size[0], 4)
        (level if level.size[0] >= 4 else level.resize((4, 4))).save(f, 'DDS', pixel_format='DXT5')
        out += f.getvalue()[128:128 + max(1, side // 4) ** 2 * 16]
        n += 1
        if level.size[0] == 1:
            break
        level = im.resize((level.size[0] // 2,) * 2, Image.BOX)
    head = struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, im.size[1], w, max(1, w // 4) ** 2 * 16, 0, n)
    head += struct.pack('<2I4s5I', 32, 4, b'DXT5', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0)
    assert len(head) == 128
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(head + out)


def glass():
    # colour, opacity: a faint coating instead of dirt and thick tint
    for name, rgba in (('cyan', (62, 84, 88, 14)), ('blue', (62, 80, 92, 10)), ('green', (62, 92, 78, 16))):
        save_dds(Image.new('RGBA', (256, 256), rgba), os.path.join(OUT, TEX, 'wpn_addon_scope_lens_%s.dds' % name))
    # the shared atlas: only the purple lens of red dots (lower left), magnified scopes use the rest
    im = Image.open(os.path.join(SRC, TEX, 'wpn_addon_scope_lenses.dds')).convert('RGBA')
    w = im.size[0]
    box = (0, int(w * .795), int(w * .2), w)
    im.paste((66, 74, 98, 16), box)
    save_dds(im, os.path.join(OUT, TEX, 'wpn_addon_scope_lenses.dds'))


def chunks(b, o, e):
    while o + 8 <= e:
        i, s = struct.unpack_from('<II', b, o)
        yield i & 0x7fffffff, o + 8, s
        o += 8 + s


def curve(points):
    def f(x):
        if x <= points[0][0]:
            return x + points[0][1] - points[0][0]
        for (a, fa), (c, fc) in zip(points, points[1:]):
            if x <= c:
                return fa + (x - a) * (fc - fa) / (c - a)
        return x + points[-1][1] - points[-1][0]
    return f


# in parts of the sight's own box: distance from the middle of the window / height. Edges of the glass go out,
# the outer side of the frame and of the hood come in
MID = 0.541
UV = 1.67         # size of the sight in uv units of the mark, as in the good models
FX = curve([(0, 0), (.302, .338), (.354, .371), (.408, .412), (.457, .442)])
FY = curve([(.45, .45), (.50, .485), (.885, .912), (.93, .943), (.963, .967), (1, .988)])
warp_x = lambda x: MID + (FX(x - MID) if x >= MID else -FX(MID - x))


def frame():
    n = 0
    for f in glob.glob(os.path.join(SRC, GUNS, '**', '*_hud.ogf'), recursive=True):
        b = bytearray(open(f, 'rb').read())
        parts = []
        for i, p, s in chunks(b, 0, len(b)):
            if i != 9:
                continue
            for _, q, t in chunks(b, p, p + s):
                d = {k: (o, z) for k, o, z in chunks(b, q, q + t)}
                if 2 in d and 3 in d:
                    tex = bytes(b[d[2][0]:d[2][0] + d[2][1]]).split(b'\0')[0].decode('cp1251').lower()
                    cnt = struct.unpack_from('<I', b, d[3][0] + 4)[0]
                    parts.append((tex, d[3][0] + 8, cnt, (d[3][1] - 8) // max(cnt, 1)))
        body = [x for x in parts if x[0].endswith('scope_eotech_553')]
        if len(body) != 1 or not any('crosshair_eotech' in x[0] for x in parts):
            continue
        assert body[0][3] == 60, f
        pos = lambda x: [struct.unpack_from('<3f', b, x[1] + i * 60) for i in range(x[2])]
        V = pos(body[0])
        lo = [min(v[k] for v in V) for k in (0, 1)]
        size = [max(v[k] for v in V) - lo[k] for k in (0, 1)]
        for x in parts:
            if not (x is body[0] or 'crosshair_eotech' in x[0] or 'lens_blue' in x[0]):
                continue
            old = pos(x)
            new = [(lo[0] + size[0] * warp_x((v[0] - lo[0]) / size[0]), lo[1] + size[1] * FY((v[1] - lo[1]) / size[1])) for v in old]
            if 'crosshair' in x[0]:     # same scale of the mark on a larger plane: extend its uv
                uv = [struct.unpack_from('<2f', b, x[1] + i * 60 + 48) for i in range(x[2])]
                far = lambda a: max(range(x[2]), key=lambda i: sum((old[i][k] - old[a][k]) ** 2 for k in (0, 1)))
                a = 0
                c = far(a)
                area = lambda i: (old[c][0] - old[a][0]) * (old[i][1] - old[a][1]) - (old[c][1] - old[a][1]) * (old[i][0] - old[a][0])
                e = max(range(x[2]), key=lambda i: abs(area(i)))
                for i in range(x[2]):
                    dx, dy = new[i][0] - old[i][0], new[i][1] - old[i][1]
                    p1 = [old[c][k] - old[a][k] for k in (0, 1)]
                    p2 = [old[e][k] - old[a][k] for k in (0, 1)]
                    det = p1[0] * p2[1] - p1[1] * p2[0]
                    s1, s2 = (dx * p2[1] - dy * p2[0]) / det, (dy * p1[0] - dx * p1[1]) / det
                    struct.pack_into('<2f', b, x[1] + i * 60 + 48, *(uv[i][k] + s1 * (uv[c][k] - uv[a][k]) + s2 * (uv[e][k] - uv[a][k]) for k in (0, 1)))
                # broken mapping (LR300, Saiga): the mark was turned and aside of the point of aim
                turned = abs(uv[c][0] - uv[a][0]) < .3
                if turned:
                    mid = [(min(v[k] for v in new) + max(v[k] for v in new)) / 2 for k in (0, 1)]
                    for i in range(x[2]):
                        struct.pack_into('<2f', b, x[1] + i * 60 + 48, *(.5 + UV * z * (new[i][k] - mid[k]) / size[0] for k, z in ((0, 1), (1, -1))))
            for i, v in enumerate(new):
                struct.pack_into('<2f', b, x[1] + i * 60, *v)
        out = os.path.join(OUT, os.path.relpath(f, SRC))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'wb').write(b)
        n += 1
    return n


def hull(P):
    P = sorted(set(P))
    def half(P):
        h = []
        for p in P:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(P) + half(P[::-1])


def rim(H, x, y):
    """nearest point of the window's edge and the distance to it, negative inside"""
    best, inside = None, True
    for (ax, ay), (bx, by) in zip(H, H[1:] + H[:1]):
        dx, dy = bx - ax, by - ay
        inside &= dx * (y - ay) - dy * (x - ax) >= 0
        t = min(max(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0), 1)
        q = (ax + t * dx, ay + t * dy)
        d = ((x - q[0]) ** 2 + (y - q[1]) ** 2) ** .5
        if best is None or d < best[2]:
            best = (*q, d)
    return best[0], best[1], -best[2] if inside else best[2]


THIN = 0.5            # of the thickness is left
FRAMES = ('scope_kobra_ekp-8-02', 'scope_kobra_ekp-1s-03', 'scope_barska', 'scope_docter_sight')
TUBE = curve([(.0126, .0150), (.0205, .0186), (.028, .028)])       # aimpoint: inner and outer radius, metres


def thin():
    """open sights and tubes: a thinner frame around the same window"""
    n = 0
    for f in glob.glob(os.path.join(SRC, GUNS, '**', '*_hud.ogf'), recursive=True):
        b = bytearray(open(f, 'rb').read())
        parts = []
        for i, p, s in chunks(b, 0, len(b)):
            if i != 9:
                continue
            for _, q, t in chunks(b, p, p + s):
                d = {k: (o, z) for k, o, z in chunks(b, q, q + t)}
                if 2 in d and 3 in d:
                    tex = bytes(b[d[2][0]:d[2][0] + d[2][1]]).split(b'\0')[0].decode('cp1251').lower()
                    cnt = struct.unpack_from('<I', b, d[3][0] + 4)[0]
                    parts.append((tex, d[3][0] + 8, cnt, (d[3][1] - 8) // max(cnt, 1)))
        body = [x for x in parts if x[0].endswith(FRAMES + ('scope_aimpoint',)) and x[3] == 60]
        glasses = [x for x in parts if 'scope_lens' in x[0] and x[3] == 60]
        if not body or not glasses:
            continue
        pos = lambda x: [struct.unpack_from('<3f', b, x[1] + i * 60) for i in range(x[2])]
        tube = body[0][0].endswith('aimpoint')
        if not tube:                                    # the glass of this very sight: inside the box of its body
            V = [v for x in body for v in pos(x)]
            box = [(min(v[k] for v in V) - .001, max(v[k] for v in V) + .001) for k in (0, 1, 2)]
            glasses = [x for x in glasses if all(box[k][0] <= v[k] <= box[k][1] for v in pos(x) for k in (0, 1, 2))]
            if not glasses:
                continue
        G = [v for x in glasses for v in pos(x)]
        H = hull([(v[0], v[1]) for v in G])
        lo, hi = [min(v[k] for v in H) for k in (0, 1)], [max(v[k] for v in H) for k in (0, 1)]
        cx, cy, h = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (hi[1] - lo[1]) / 2
        T = 0.0045
        for x in body:
            for i, v in enumerate(pos(x)):
                if tube:
                    dx, dy = v[0] - cx, v[1] - cy
                    r = (dx * dx + dy * dy) ** .5
                    if not .0110 < r < .028:
                        continue
                    k = TUBE(r) / r
                    new = cx + dx * k, cy + dy * k
                else:
                    qx, qy, d = rim(H, v[0], v[1])
                    if d <= 0 or d >= 2 * T:
                        continue
                    k = d * THIN if d < T else T * THIN + (d - T) * (2 - THIN)
                    w = min(max((v[1] - (cy - .9 * h)) / (.4 * h), 0), 1)      # not the housing below the window
                    k = 1 + (k / d - 1) * w
                    new = qx + (v[0] - qx) * k, qy + (v[1] - qy) * k
                struct.pack_into('<2f', b, x[1] + i * 60, *new)
        out = os.path.join(OUT, os.path.relpath(f, SRC))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'wb').write(b)
        n += 1
    return n


def see_through():
    """optics: an opaque dummy lens stands before the working one in some models, the picture over the screen used to hide it"""
    n = 0
    for f in glob.glob(os.path.join(SRC, GUNS, '**', '*_hud.ogf'), recursive=True):
        out = os.path.join(OUT, os.path.relpath(f, SRC))
        b = bytearray(open(out if os.path.isfile(out) else f, 'rb').read())
        zoom, dummy, names, tiny = False, [], [], None
        for i, p, s in chunks(b, 0, len(b)):
            if i != 9:
                continue
            for _, q, t in chunks(b, p, p + s):
                d = {k: (o, z) for k, o, z in chunks(b, q, q + t)}
                if 2 in d and 3 in d:
                    tex, shader = bytes(b[d[2][0]:d[2][0] + d[2][1]]).decode('cp1251').lower().split('\0')[:2]
                    zoom |= shader.startswith('models\\zoom')
                    if shader == 'models\\model' and tex.endswith(('scope_lens', 'scope_lenses')):
                        dummy.append(d[3])
                        names.append((d[2], q, p))
                    if shader.startswith('models\\zoom') and struct.unpack_from('<I', b, d[3][0] + 4)[0] < 8:
                        tiny = bytes(b[d[2][0]:d[2][0] + d[2][1]])      # Bizon: a splinter is left of the working lens
        done = False
        for o, z in dummy if zoom else ():
            cnt = struct.unpack_from('<I', b, o + 4)[0]
            size = (z - 8) // cnt
            if size != 60:
                continue
            if tiny:                         # the dummy becomes the lens: its half at the eye, mapped as a disc
                V = [struct.unpack_from('<3f', b, o + 8 + i * size) for i in range(cnt)]
                near = min(v[2] for v in V) + .02
                eye = [v for v in V if v[2] < near]
                mid = [(min(v[k] for v in eye) + max(v[k] for v in eye)) / 2 for k in (0, 1)]
                R = max(((v[0] - mid[0]) ** 2 + (v[1] - mid[1]) ** 2) ** .5 for v in eye)
                for i, v in enumerate(V):
                    if v[2] >= near:
                        struct.pack_into('<3f', b, o + 8 + i * size, *V[V.index(max(V, key=lambda v: v[2]))])
                    else:
                        struct.pack_into('<2f', b, o + 56 + i * size, *(.5 + (v[k] - mid[k]) / R / 2 * s for k, s in ((0, 1), (1, -1))))
                done = True
                continue
            for i in range(1, cnt):          # all points in one: nothing to draw
                b[o + 8 + i * size:o + 20 + i * size] = b[o + 8:o + 20]
            done = True
        if done and tiny:
            (o, z), sub, all_ = names[0]
            b[o:o + z] = tiny
            for start in (o, sub, all_):     # sizes of the chunks around the new names
                size = struct.unpack_from('<I', b, start - 4)[0]
                struct.pack_into('<I', b, start - 4, size + len(tiny) - z)
        if done:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(b)
            n += 1
    return n


TILT = 0.12           # about 7 degrees
EDGE = 0.43           # uv radius of the glass: a dark rim as thin as in other sights, the eye is close to this one


def upright():
    """optics: the shader takes a tilted lens for one looked at from aside and hides most of the picture (FN2000, 21 degrees)"""
    n = 0
    for f in glob.glob(os.path.join(SRC, GUNS, '**', '*_hud.ogf'), recursive=True):
        out = os.path.join(OUT, os.path.relpath(f, SRC))
        b = bytearray(open(out if os.path.isfile(out) else f, 'rb').read())
        done = False
        for i, p, s in chunks(b, 0, len(b)):
            if i != 9:
                continue
            for _, q, t in chunks(b, p, p + s):
                d = {k: (o, z) for k, o, z in chunks(b, q, q + t)}
                if not (2 in d and 3 in d) or not bytes(b[d[2][0]:d[2][0] + d[2][1]]).lower().split(b'\0')[1].startswith(b'models\\zoom'):
                    continue
                o = d[3][0] + 8
                cnt = struct.unpack_from('<I', b, o - 4)[0]
                if cnt < 8 or (d[3][1] - 8) // cnt != 60:
                    continue
                V = [struct.unpack_from('<3f', b, o + k * 60) for k in range(cnt)]
                lo, hi = [min(v[k] for v in V) for k in (0, 1, 2)], [max(v[k] for v in V) for k in (0, 1, 2)]
                low, top = min(V, key=lambda v: v[1]), max(V, key=lambda v: v[1])
                if abs(top[2] - low[2]) < TILT * (top[1] - low[1]):
                    continue
                mid = [(lo[k] + hi[k]) / 2 for k in (0, 1)]
                R = max(hi[k] - lo[k] for k in (0, 1)) / 2
                for k, v in enumerate(V):       # a flat disc across the barrel, inside the rim, before the details of the tube
                    struct.pack_into('<6f', b, o + k * 60, v[0], v[1], hi[2] - .2 * (hi[2] - lo[2]), 0, 0, -1)
                    struct.pack_into('<2f', b, o + k * 60 + 48, .5 + (v[0] - mid[0]) * EDGE / R, .5 - (v[1] - mid[1]) * EDGE / R)
                done = True
        if done:
            os.makedirs(os.path.dirname(out), exist_ok=True)
            open(out, 'wb').write(b)
            n += 1
    return n


os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'addon.init'), 'w').write('name: gw_sights\n')
glass()
print('gw_sights: %d holographic sights' % frame())
print('gw_sights: %d sights with a thinner frame' % thin())
print('gw_sights: %d optical sights without a dummy lens' % see_through())
print('gw_sights: %d optical sights with an upright lens' % upright())
