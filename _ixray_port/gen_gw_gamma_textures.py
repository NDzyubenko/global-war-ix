# Layers 53-57: the big texture mods made for Anomaly/GAMMA, adapted to IX-Ray. The mods are other people's work and
# are NOT in the repository: this script takes what is needed from the unpacked mods.
# usage: python gen_gw_gamma_textures.py <dir with the unpacked mods> <game dir> [--out <ixr_addons dir>] [--max 2048]
#   53_gw_ixrtr     "IXRTR" by diolator (the Anomaly version): walls, metal, wood, props
#   54_gw_vehicles  "Vehicle Textures Redux"
#   55_gw_terrain   "Terrain Textures Redone": ground details with relief (parallax), autumn colours for all maps
#   56_gw_flora     "Grass and Trees" by PanceRide: bark, branches, reeds, ivy, grass (needs Pillow; the tufts
#                   are rebuilt too, their wind is layer 62 of gen_gw_gamma.py)
#   57_gw_skies     "Weather Expansion": sharper versions of the skies the game already has
#   61_gw_packs     "ATO 5", "Rotten Life 2.0", "Classic Textures" (only with --packs <dir with them>; needs Pillow):
#                   whose texture goes where is written in gw_gamma/texture_packs.txt
# --only 61 makes the last one alone.
# A mod that is not found is skipped. Only textures the game knows by name are taken: nothing else would be used.
# --max caps the texture size: the mods go up to 8192, which no video memory survives over a whole level.
import argparse, array, math, os, random, re, shutil, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
IX = os.path.dirname(HERE)
BLOCK = {b'DXT1': 8, b'DXT3': 16, b'DXT5': 16, b'ATI1': 8, b'BC4U': 8, b'ATI2': 16, b'BC5U': 16}
DXGI_BLOCK = {**{f: 8 for f in (70, 71, 72, 79, 80, 81)}, **{f: 16 for f in (*range(73, 79), *range(82, 85), *range(94, 100))}}
THM_MATERIAL, THM_BUMP, THM_DETAIL = 0x0816, 0x0817, 0x0815
PBR = 4


def die(text):
    sys.exit('gen_gw_gamma_textures: ' + text)


def index(root):
    """relative path in lower case with backslashes: real path"""
    r = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            r[os.path.relpath(p, root).replace('/', '\\').lower()] = p
    return r


def new_layer(name):
    out = os.path.join(OUT, name)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    with open(os.path.join(out, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: %s\ndepends:\n  - ixray_core\n' % name[3:])
    return out


def write(out, rel, data):
    dst = os.path.join(out, *rel.split('\\'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'wb') as f:
        f.write(data)


# ---------------------------------------------------------------------------------------------------------------- dds
class Dds:
    """a 2D texture or a cube map, as it lies in the file"""

    def __init__(self, path):
        with open(path, 'rb') as f:
            self.load(f.read())

    def load(self, b):
        if b[:4] != b'DDS ':
            raise ValueError('not a dds')
        self.h, self.w = struct.unpack_from('<2I', b, 12)
        self.mips = max(1, struct.unpack_from('<I', b, 28)[0])
        self.cc, self.block, start = b[84:88], None, 128
        flags, bits = struct.unpack_from('<I', b, 80)[0], struct.unpack_from('<I', b, 88)[0]
        if flags & 4:
            if self.cc == b'DX10':
                start, self.block = 148, DXGI_BLOCK.get(struct.unpack_from('<I', b, 128)[0])
            else:
                self.block = BLOCK.get(self.cc)
            if not self.block:
                raise ValueError('format %r' % self.cc)
        self.bits, self.head, self.body = bits, bytearray(b[:start]), bytearray(b[start:])

    def size(self, w, h):
        return (w + 3) // 4 * ((h + 3) // 4) * self.block if self.block else w * h * self.bits // 8

    def levels(self):
        """(offset, width, height) of each mip level"""
        o, w, h = 0, self.w, self.h
        for _ in range(self.mips):
            yield o, w, h
            o, w, h = o + self.size(w, h), max(1, w // 2), max(1, h // 2)

    def shrink(self, limit):
        """drops the biggest levels until the texture fits; the levels are the author's own, nothing is resampled"""
        for i, (o, w, h) in enumerate(self.levels()):
            if max(w, h) <= limit or i == self.mips - 1:
                break
        if i:
            self.body, self.w, self.h, self.mips = self.body[o:], w, h, self.mips - i
            struct.pack_into('<3I', self.head, 12, h, w, self.size(w, h))
            struct.pack_into('<I', self.head, 28, self.mips)
        return self

    def colours(self, count=4096):
        """(r, g, b, weight 0..1) of up to `count` blocks of a small level, for DXT1/3/5"""
        for o, w, h in self.levels():
            if w * h <= 512 * 512:
                break
        n, a = self.size(w, h) // self.block, self.block - 8
        for k in range(0, n, max(1, n // count)):
            p = o + k * self.block
            c0, c1, idx = struct.unpack_from('<HHI', self.body, p + a)
            c = [(x >> 11 << 3, (x >> 5 & 63) << 2, (x & 31) << 3) for x in (c0, c1)]
            hole = self.block == 8 and c0 <= c1
            c += [tuple((x + y) // 2 for x, y in zip(*c)), (0, 0, 0)] if hole else \
                 [tuple((2 * x + y) // 3 for x, y in zip(*c)), tuple((x + 2 * y) // 3 for x, y in zip(*c))]
            if self.cc == b'DXT5':
                a0, a1 = self.body[p], self.body[p + 1]
                bits = int.from_bytes(self.body[p + 2:p + 8], 'little')
                t = [a0, a1] + ([((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)] if a0 > a1 else
                                [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255])
                alpha = [t[bits >> 3 * i & 7] for i in range(16)]
            for i in range(0, 16, 3):
                s = idx >> 2 * i & 3
                solid = alpha[i] > 127 if self.cc == b'DXT5' else not (hole and s == 3)
                if solid:
                    yield c[s]

    def mean(self):
        s, n = [0, 0, 0], 0
        for c in self.colours():
            s, n = [x + y for x, y in zip(s, c)], n + 1
        return [x / n for x in s] if n else None

    def gain(self, k):
        """multiplies the colour by k = (r, g, b), without decoding: only the two base colours of each block change"""
        if self.cc not in (b'DXT1', b'DXT3', b'DXT5'):
            raise ValueError('gain on %r' % self.cc)
        r = [min(31, round(i * k[0])) << 11 for i in range(32)]
        g = [min(63, round(i * k[1])) << 5 for i in range(64)]
        b = [min(31, round(i * k[2])) for i in range(32)]
        lut = [r[c >> 11] | g[c >> 5 & 63] | b[c & 31] for c in range(65536)].__getitem__
        a = array.array('H', bytes(self.body[:len(self.body) // 2 * 2]))
        first, step = self.block // 2 - 4, self.block // 2
        old0, old1 = a[first::step], a[first + 1::step]
        new0, new1 = array.array('H', map(lut, old0)), array.array('H', map(lut, old1))
        if self.block == 8:
            # in DXT1 the order of the two colours says whether the block has holes: keep it
            for i, (p, q, x, y) in enumerate(zip(old0, old1, new0, new1)):
                if p > q and x <= y:
                    j = i * step + 2
                    if x == y:
                        a[j] = a[j + 1] = 0 if x else 0xAAAA    # one colour; for black any index but 3 will do
                    else:
                        a[j] ^= 0x5555
                        a[j + 1] ^= 0x5555
                        new0[i], new1[i] = y, x
                elif p <= q and x > y:
                    j = i * step + 2
                    for e in (j, j + 1):
                        a[e] ^= ~(a[e] >> 1) & 0x5555
                    new0[i], new1[i] = y, x
        a[first::step], a[first + 1::step] = new0, new1
        self.body[:len(a) * 2] = a.tobytes()
        return self

    def data(self):
        return bytes(self.head) + bytes(self.body)


def dds_header(w, h, mips, cc):
    size = (w + 3) // 4 * ((h + 3) // 4) * BLOCK[cc] if cc else w * 4
    fmt = struct.pack('<2I4s5I', 32, 4, cc, 0, 0, 0, 0, 0) if cc else \
        struct.pack('<8I', 32, 0x41, 0, 32, 0xff0000, 0xff00, 0xff, 0xff000000)
    return b'DDS ' + struct.pack('<7I44x', 124, 0x21007 | (0x80000 if cc else 8), h, w, size, 0, mips) + fmt + \
        struct.pack('<5I', 0x401008, 0, 0, 0, 0)


def flat_bump_x(alpha=128):
    """the second bump texture holds the packing error of the first one: grey = no error"""
    grey = 16 << 11 | 32 << 5 | 16
    return dds_header(4, 4, 1, b'DXT5') + struct.pack('<2B6x2HI', alpha, alpha, grey, grey, 0)


def bump_x_with_height(height):
    """grey colour, relief from the DXT1 `height` in alpha: that is where IX-Ray's parallax reads it"""
    if height.cc != b'DXT1':
        raise ValueError('height is %r' % height.cc)
    grey = struct.pack('<2HI', *[16 << 11 | 32 << 5 | 16] * 2, 0)

    def rows(m):
        return [m[v & 3] | m[v >> 2 & 3] << 3 | m[v >> 4 & 3] << 6 | m[v >> 6] << 9 for v in range(256)]
    # colour index of DXT1 -> alpha index of DXT5; the second table is for blocks where the ends had to be swapped
    straight, swapped = rows((0, 1, 3, 6)), rows((1, 0, 4, 4))
    body, src = bytearray(), height.body
    for p in range(0, len(src) - 7, 8):
        a0, a1 = [((src[q] | src[q + 1] << 8) >> 5 & 63) * 255 // 63 for q in (p, p + 2)]
        t = straight
        if a0 < a1:
            a0, a1, t = a1, a0, swapped
        bits = 0 if a0 == a1 else t[src[p + 4]] | t[src[p + 5]] << 12 | t[src[p + 6]] << 24 | t[src[p + 7]] << 36
        body += bytes((a0, a1)) + bits.to_bytes(6, 'little') + grey
    return dds_header(height.w, height.h, height.mips, b'DXT5') + bytes(body)


# ---------------------------------------------------------------------------------------------------------------- thm
def thm_chunks(b):
    o = 0
    while o + 8 <= len(b):
        i, s = struct.unpack_from('<II', b, o)
        yield i, b[o + 8:o + 8 + s]
        o += 8 + s


def thm_info(path):
    """(material, bump name or None, detail name or None), names from gamedata"""
    material, bump, detail = 0, None, None
    with open(path, 'rb') as f:
        for i, c in thm_chunks(f.read()):
            if i == THM_MATERIAL and len(c) >= 4:
                material = struct.unpack_from('<I', c)[0]
            elif i == THM_BUMP and len(c) > 8 and struct.unpack_from('<I', c, 4)[0] in (2, 3):
                bump = c[8:].split(b'\0')[0].decode('cp1251').lower()
            elif i == THM_DETAIL:
                detail = c.split(b'\0')[0].decode('cp1251').lower()
    return material, bump and 'textures\\' + bump, detail and 'textures\\' + detail


def thm_rename_bump(path, name):
    out = b''
    with open(path, 'rb') as f:
        for i, c in thm_chunks(f.read()):
            if i == THM_BUMP:
                c = c[:8] + name.replace('textures\\', '', 1).encode('cp1251') + b'\0' + c[8:].split(b'\0', 1)[1]
            out += struct.pack('<II', i, len(c)) + c
    return out


# ----------------------------------------------------------------------------------------------------------- textures
DONE = set()  # every file of all the layers


class Layer:
    def __init__(self, name):
        self.name, self.out, self.count, self.bytes, self.skipped, self.done = name, new_layer(name), 0, 0, [], set()

    def put(self, rel, data):
        write(self.out, rel, data)
        self.done.add(rel)
        DONE.add(rel)
        self.count += rel.endswith('.dds')
        self.bytes += len(data)

    def report(self):
        print('%-16s %4d textures, %5.0f MB' % (self.name, self.count, self.bytes / 1e6))
        for s in self.skipped:
            print('    ! ' + s)


def take(layer, files, src, dst=None, match=None, colour=None, relief=None):
    """one texture of a mod with its bump and description, under the game's name `dst`.
    match: None = as it is, 'light' = as bright as the game's own, 'colour' = also the same mean colour,
    (r, g, b) = this mean colour
    colour: the finished picture, if somebody else has made it; relief: the size limit of the bump"""
    dst = dst or src
    dds, bump_name = files[src + '.dds'], None
    ours, theirs = GAME.get(dst + '.thm'), files.get(src + '.thm')
    thm = None
    if theirs:
        material, bump, detail = thm_info(theirs)
        if material < PBR and (not detail or detail + '.dds' in GAME):
            if not bump:
                thm = open(theirs, 'rb').read()
            elif bump + '.dds' in files:
                bump_name = dst + '_bump' if src != dst else bump
                thm, bump_src = thm_rename_bump(theirs, bump_name), bump
            elif bump + '.dds' in GAME:
                thm = open(theirs, 'rb').read()
    if not thm:
        if ours and thm_info(ours)[0] == PBR:
            layer.skipped.append('%s: the game has a PBR version' % dst)
            return
        if src + '_bump.dds' in files and dst + '_bump.dds' in GAME:
            bump_name, bump_src = dst + '_bump', src + '_bump'
    relief = min(relief or ARGS.max, ARGS.max)
    try:
        t = None if colour else Dds(dds)
        old = match if isinstance(match, tuple) else Dds(GAME[dst + '.dds']).mean() if match else None
        new = t.mean() if old else None
        if new and min(new) > 0:
            light = sum(x * y for x, y in zip(old, (.3, .59, .11))) / sum(x * y for x, y in zip(new, (.3, .59, .11)))
            k = [x / y for x, y in zip(old, new)] if match != 'light' else [light] * 3
            t.gain([min(4, max(.5, x)) for x in k])
        data = colour or t.shrink(ARGS.max).data()
        bumps = []
        if bump_name and bump_name + '.dds' not in layer.done:
            bumps.append((bump_name + '.dds', Dds(files[bump_src + '.dds']).shrink(relief).data()))
            if src + '_height.dds' in files and 'detail\\' in dst:
                x = bump_x_with_height(Dds(files[src + '_height.dds']).shrink(min(1024, ARGS.max)))
            elif bump_src + '#.dds' in files and os.path.getsize(files[bump_src + '#.dds']) > 1024:
                x = Dds(files[bump_src + '#.dds']).shrink(min(1024, relief)).data()
            else:
                x = flat_bump_x()
            bumps.append((bump_name + '#.dds', x))
    except (ValueError, struct.error) as e:
        layer.skipped.append('%s: %s' % (src, e))
        return
    layer.put(dst + '.dds', data)
    for rel, b in bumps:
        layer.put(rel, b)
    if thm:
        layer.put(dst + '.thm', thm)


def textures_of(*marker):
    """files of the mod that has `marker` below its gamedata, with paths from gamedata"""
    for root, dirs, _ in os.walk(ARGS.mods, followlinks=True):
        dirs.sort()
        if os.path.basename(root).lower() == 'gamedata':
            dirs[:] = []
            if os.path.exists(os.path.join(root, 'textures', *marker)):
                return index(root)
    print('- not in %s, skipped: the mod with textures\\%s' % (ARGS.mods, '\\'.join(marker)))


def mains(files, folders=None):
    """names of the textures themselves: no bumps, no heights"""
    for f in sorted(files):
        name = f[:-4]
        if f.startswith('textures\\') and f.endswith('.dds') and not re.search(r'_(bump#?|height|mask)$', name):
            if folders is None or f.split('\\')[1] in folders:
                yield name


def ixrtr():
    files = textures_of('mtl', 'mtl_barrel_01_bump#.dds')
    if not files:
        return
    layer = Layer('53_gw_ixrtr')
    # act, item, ui: characters and items here are not those of Anomaly; detail goes to layer 55
    world = 'briks crete decal door floor glas glass grnd lfo mtl prop roof ston tile trees veh wall wind wood'.split()
    for name in mains(files, world):
        # what a later layer has replaced must not get the bump and description from here
        if name + '.dds' in GAME and name + '.dds' not in DONE:
            take(layer, files, name)
    layer.report()


def vehicles():
    files = textures_of('veh', 'veh_zil_130.dds')
    if not files:
        return
    layer = Layer('54_gw_vehicles')
    for name in mains(files, ['veh']):
        if name + '.dds' in GAME:
            take(layer, files, name)
    layer.report()


# the mean colour is that of ours, or the one given here: dry ground, to go with the yellow grass of layer 56
GROUND = {'grass': ('ground_grass_03', (108, 105, 80)), 'asphalt': ('ground_asphalt_01', 'colour'),
          'earth': ('ground_earth_01', (120, 111, 96)), 'yantar': ('ground_mud_01', 'colour'),
          'plates': ('detail_grnd_plates', 'colour')}


def terrain():
    files = None
    for size in ('2k', '4k', '8k') if ARGS.max <= 2048 else ('4k', '8k', '2k'):
        for d in sorted(os.listdir(ARGS.mods)):
            for root, dirs, _ in os.walk(os.path.join(ARGS.mods, d)):
                if os.path.basename(root).lower().startswith(size) and os.path.isdir(os.path.join(root, 'gamedata', 'textures', 'detail')):
                    files = files or index(os.path.join(root, 'gamedata'))
                if root.count(os.sep) - ARGS.mods.count(os.sep) > 3:
                    dirs[:] = []
    if not files:
        print('- not in %s, skipped: Terrain Textures Redone' % ARGS.mods)
        return
    layer = Layer('55_gw_terrain')
    d = 'textures\\detail\\'
    # a detail texture is multiplied by the colour of the ground, grey 128 = no change. Anomaly's shaders expect
    # them two or three times darker, so the mean colour comes from ours
    for ours, (theirs, colour) in GROUND.items():
        ours = d + 'detail_grnd_' + ours
        if ours + '.dds' in GAME and d + theirs + '.dds' in files:
            take(layer, {k: v for k, v in files.items() if not k.endswith('.thm')}, d + theirs, ours, colour)
    more = textures_of('detail', 'detail_grnd_cracked_bump#.dds') or {}
    for n in ('cracked', 'sand'):
        n = d + 'detail_grnd_' + n
        if n + '.dds' in more and n + '.dds' in GAME:
            take(layer, {k: v for k, v in more.items() if not k.endswith('.thm')}, n, n, 'colour')
    # IX-Ray's ground shader can do relief, but nothing in the engine switches it on
    rel = 'shaders\\d3d11\\deffer_impl.ps.hlsl'
    with open(os.path.join(IX, 'gamedata_coc', *rel.split('\\')), encoding='cp1251', newline='') as f:
        t = f.read().replace('\r\n', '\n')
    line = '#include "common.hlsli"\n'
    if t.count(line) != 1 or 'USE_TERRAIN_PARALLAX' not in t:
        die('deffer_impl.ps.hlsl has changed')
    base = '    M.Color = s_base.Sample(smp_base, I.tcdh.xy);\n'
    if t.count(base) != 1:
        die('deffer_impl.ps.hlsl has changed')
    t = t.replace(line, '// [GW IX] relief of the ground, works with "steep parallax" in the options\n#define USE_TERRAIN_PARALLAX\n\n' +
                  line + '#include "gw_ground.hlsli"\n')
    ready = '    M.Normal = mul(float3x3(I.M1, I.M2, I.M3), M.Normal);\n'
    if t.count(ready) != 1:
        die('deffer_impl.ps.hlsl has changed')
    t = t.replace(ready, '    M.Color.xyz = GwGroundSand(M.Color.xyz); // [GW IX]\n' + ready)
    layer.put(rel, t.replace(base, base + '    M.Color.xyz = GwGroundColor(M.Color.xyz); // [GW IX]\n').encode('cp1251'))
    with open(os.path.join(HERE, 'gw_gamma', 'gw_ground.hlsli'), 'rb') as f:
        layer.put('shaders\\d3d11\\gw_ground.hlsli', f.read())
    layer.report()


# --------------------------------------------------------------------------------------------------------------- flora
# the mod names them lfo\lftrees_x and lfo\lfo_trees\bark\trees_x; kamysh, tina, osoka have another layout there
# not taken: vetkagreen3 (a spruce twig, but the game hangs it on leafy trees), vetkabig (bare instead of autumn leaves),
# vetkasux2 (grows from another corner of the picture, so it hangs in the air beside its branch)
BRANCHES = ['vetkasux1_v', 'kamish_big_01', 'kamish_big_02']
BARKS = ['bark', 'bark_a_01', 'bark_a_02', 'bark_sux_mox', 'dub_bark']


def flora():
    files = textures_of('lfo', 'lftrees_vetkagreen1.dds')
    if not files:
        return
    layer, t = Layer('56_gw_flora'), 'textures\\'
    pairs = [(t + 'lfo\\lftrees_' + n, t + 'trees\\trees_' + n) for n in BRANCHES]
    pairs += [(t + 'lfo\\lfo_trees\\bark\\trees_' + n, t + 'trees\\trees_' + n) for n in BARKS]
    pairs += [(n, n) for n in (t + 'vine\\vine_rich', t + 'vine\\vine_dried_up', t + 'wood\\wood_fire')]
    for src, dst in pairs:
        if src + '.dds' in files and dst + '.dds' in GAME:
            take(layer, files, src, dst, 'light')
    try:
        from PIL import Image
    except ImportError:
        layer.skipped.append('grass: needs Pillow, run "python -m pip install pillow" and start again')
    else:
        Image.MAX_IMAGE_PIXELS = None
        src, dst = t + 'lfo\\lftrees_vetkagreen1.dds', t + 'trees\\trees_vetkagreen1.dds'
        if src in files and dst in GAME:
            layer.put(dst, leafy_branch(files[src], GAME[dst], Image))
        grass(layer, files, Image)
    layer.report()


def leafy_branch(new, old, Image):
    """The mod's willow branch is thin for trees made of a few dozen cards: the same branch is laid behind it twice,
    smaller, darker and turned round its root in the lower left corner. The game's description without relief stays."""
    from PIL import ImageChops, ImageStat
    n = min(2048, ARGS.max)
    a = picture(Image, open(new, 'rb').read(), n).resize((n, n), Image.LANCZOS)
    # its catkins are nearly white and look like holes from afar
    r, g, b, alpha = a.split()
    white = b.point(lambda v: min(255, max(0, v - 45) * 6))
    green = Image.merge('RGB', [a.convert('L').point(lambda v, k=k: round(v * k)) for k in (.62, .7, .36)])
    a = Image.composite(green, a.convert('RGB'), ImageChops.multiply(white, alpha))
    a.putalpha(alpha)
    out = Image.new('RGBA', (n, n))
    for turn, size, light in ((-7, .85, .62), (8, .88, .74), (0, 1, 1)):
        c = Image.new('RGBA', (n, n))
        m = round(n * size)
        c.paste(a.resize((m, m), Image.LANCZOS), (0, n - m))
        c = c.rotate(turn, Image.BICUBIC, center=(0, n - 1))
        c = Image.merge('RGBA', [x.point(lambda v: round(v * light)) for x in c.split()[:3]] + [c.getchannel('A')])
        out = Image.alpha_composite(out, c)

    def mean(im):
        return ImageStat.Stat(im.convert('RGB'), im.getchannel('A').point(lambda v: 255 * (v > 127))).mean
    k = [x / y for x, y in zip(mean(picture(Image, open(old, 'rb').read(), 1024)), mean(out))]
    alpha = out.getchannel('A')
    out = Image.merge('RGB', [c.point(lambda v: min(255, round(v * x))) for c, x in zip(clean_edges(out, Image).split(), k)])
    out.putalpha(alpha)
    return encoded(out, Image, b'DXT5')


# plants in the mod's atlases, in 1/256 of the side: left, top, right, bottom. The ground line is the bottom.
# A fifth number is how far the plant leans outwards, in its heights (ferns; grass leans about .25).
PLANTS = {
    'l01_escape': [(132, 99, 194, 192), (198, 69, 256, 192), (38, 150, 82, 192), (0, 191, 33, 256), (199, 193, 256, 256), (162, 211, 198, 256), (135, 2, 168, 64), (55, 67, 82, 128), (169, 11, 197, 64),
                   (35, 200, 64, 256), (86, 91, 119, 192)],
    'k00_marsh': [(129, 98, 192, 192), (200, 72, 256, 192), (1, 198, 33, 256), (198, 193, 256, 256),
                  (135, 0, 163, 64), (160, 194, 198, 256), (85, 88, 128, 192), (166, 0, 197, 64), (124, 192, 161, 256, .55)],
    'zaton': [(116, 65, 185, 159), (71, 0, 129, 64), (195, 3, 255, 128), (129, 0, 189, 64), (191, 130, 256, 192),
              (103, 169, 158, 224), (0, 130, 29, 192), (34, 67, 73, 128), (72, 68, 106, 170), (0, 195, 32, 256),
              (34, 2, 67, 64), (194, 193, 222, 256)],
}
ATLAS = {'k00_marsh': 'k00_marsh', 'l08_yantar': 'k00_marsh', 'zaton': 'zaton', 'jupiter': 'zaton', 'pripyat': 'zaton',
         'l11_pripyat': 'zaton', 'l10_red_forest': 'zaton', 'l10_limansk': 'zaton', 'l12_stancia': 'zaton', 'l12_stancia_2': 'zaton',
         'l13_generators': 'zaton'}


def detail_models(data):
    """[(names and flags as they lie in the file, vertices, indices)] of a level.details"""
    body = next(d for i, d in thm_chunks(data) if i & 0x7fffffff == 1)
    r = []
    for _, m in thm_chunks(body):
        o = m.index(b'\0', m.index(b'\0') + 1) + 13
        nv, ni = struct.unpack_from('<2I', m, o)
        r.append((m[:o], [struct.unpack_from('<5f', m, o + 8 + 20 * k) for k in range(nv)],
                  struct.unpack_from('<%dH' % ni, m, o + 8 + 20 * nv)))
    return r


def upright_quads(v):
    """the bushes are made of separate upright quads; None for anything else (leaves on the ground and so on)"""
    if len(v) % 4 or not 4 <= len(v) < 60:
        return None
    quads = [v[k:k + 4] for k in range(0, len(v), 4)]
    high = sorted(max(p[1] for p in q) - min(p[1] for p in q) for q in quads)[len(quads) // 2]
    wide = sorted(max(math.dist(a[::2], b[::2]) for a in q for b in q) for q in ([p[:3] for p in q] for q in quads))[len(quads) // 2]
    return quads if high > .15 and wide > .1 else None


def uv_rect(v):
    return tuple(f(p[c] for p in v) for f, c in ((min, 3), (min, 4), (max, 3), (max, 4)))


CARDS = 10      # at most so many cards in a tuft
RISE = 1.15     # the tufts are that much higher than the game's own
BEND = 3        # segments of a card, so that the wind can bend it


def tuft(quads, shape, lean_by, rnd):
    """The game's bush is a few flat quads, and the picture is stretched over them whatever its shape. Here the cards
    stand where the quads stood, but have the shape of the plant, a narrow foot, different heights, lean outwards and
    consist of several segments. A quad that stands alone gets a second card across it."""
    v, idx, places = [], [], []
    for q in quads:
        low = min(p[1] for p in q)
        a, b = max(((a, b) for a in q for b in q), key=lambda t: math.dist(t[0][:3:2], t[1][:3:2]))
        places.append((sum(p[0] for p in q) / 4, sum(p[2] for p in q) / 4, math.atan2(b[2] - a[2], b[0] - a[0]),
                       low, max(p[1] for p in q) - low))
    cards = [(x, z, yaw, low, high, 1) for x, z, yaw, low, high in places]
    for x, z, yaw, low, high in places:
        crossed = any(math.dist((x, z), (o[0], o[1])) < .2 and abs(math.sin(o[2] - yaw)) > .5 for o in places)
        if not crossed and len(cards) < CARDS:
            cards.append((x, z, yaw + math.pi / 2 + rnd.uniform(-.35, .35), low, high, .85))
    cx, cz = sum(p[0] for p in places) / len(places), sum(p[1] for p in places) / len(places)
    top = max(low + high for _, _, _, low, high in places) * RISE
    for x, z, yaw, low, high, k in cards:
        yaw += rnd.uniform(-.25, .25)
        high = min(high * RISE * k * rnd.uniform(.78, 1.12), top - low)
        half = min(high * shape, .6) / 2
        along, away = (math.cos(yaw), math.sin(yaw)), (x - cx, z - cz)
        n = math.hypot(*away)
        turn = rnd.uniform(0, 2 * math.pi)
        away = (away[0] / n, away[1] / n) if n > .08 else (math.cos(turn), math.sin(turn))
        lean, mirror, first = high * lean_by * rnd.uniform(.5, 1.5), rnd.random() < .5, len(v)
        for s in range(BEND + 1):
            t = s / BEND
            w, o = half * (.72 + .28 * min(1, t * 1.5)), lean * t * t
            for side in (-1, 1):
                v.append((x + along[0] * w * side + away[0] * o, low + high * t, z + along[1] * w * side + away[1] * o,
                          float((side > 0) != mirror), 1 - t))
            if s:
                i = first + 2 * s
                idx += [i - 2, i, i - 1, i - 1, i, i + 1]
    return v, idx


def clean_edges(im, Image):
    """The mod's plants were cut out over black, thin blades are nearly black: half-transparent pixels get the colour of
    the solid ones around them."""
    solid = im.copy()
    solid.putalpha(im.getchannel('A').point(lambda a: 255 * (a > 215)))
    steps = [solid.convert('RGBa')]
    while max(steps[-1].size) > 1:
        steps.append(steps[-1].resize([max(1, n // 2) for n in steps[-1].size], Image.BOX))
    colour = None
    for lvl in reversed(steps):
        lvl = lvl.convert('RGBA')
        rgb = lvl.convert('RGB')
        if colour:
            rgb = Image.composite(rgb, colour.resize(lvl.size, Image.BILINEAR), lvl.getchannel('A').point(lambda a: 255 * (a > 8)))
        colour = rgb
    colour.putalpha(im.getchannel('A'))
    return colour


def grass(layer, files, Image):
    """The plants of a level lie in one atlas, and where each of them lies is baked into the level. The mod's atlases
    are for Anomaly's levels and laid out otherwise, so its plants are put into the places of ours, and the bushes are
    built anew in the shape of the plants."""
    from PIL import ImageStat
    sheets = {}
    for name in PLANTS:
        f = files.get('levels\\%s\\build_details.dds' % name)
        if not f:
            layer.skipped.append('grass: no atlas of ' + name)
            return
        sheets[name] = Image.open(f).convert('RGBA')

    def light(im):
        mask = im.getchannel('A').point(lambda a: 255 * (a > 127))
        return ImageStat.Stat(im.convert('L'), mask).mean[0] if mask.getbbox() else 0

    for level in sorted({k.split('\\')[1] for k in GAME if re.match(r'levels\\[^\\]+\\build_details\.dds$', k)}):
        d = 'levels\\%s\\' % level
        if d + 'level.details' not in GAME:
            continue
        with open(GAME[d + 'level.details'], 'rb') as f:
            data = f.read()
        models = [(head, v, i, uv_rect(v), upright_quads(v)) for head, v, i in detail_models(data)]
        old = Image.open(GAME[d + 'build_details.dds']).convert('RGBA')
        up = max(1, min(4, 2048 // max(old.size)))
        W, H = old.width * up, old.height * up
        old = old.convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA')
        new = old.copy()
        keep = [r for _, _, _, r, quads in models if not quads]
        plants, places = PLANTS[ATLAS.get(level, 'l01_escape')], {}
        sheet = sheets[ATLAS.get(level, 'l01_escape')]
        for _, _, _, r, quads in models:
            box = (round(r[0] * W), round(r[1] * H), round(r[2] * W), round(r[3] * H))
            if quads and 0 <= box[0] < box[2] <= W and 0 <= box[1] < box[3] <= H and \
                    not any(r[0] < k[2] - .01 and k[0] < r[2] - .01 and r[1] < k[3] - .01 and k[1] < r[3] - .01 for k in keep):
                places.setdefault(box)
        for i, box in enumerate(sorted(places)):
            # the plant fills its place whole; its shape comes back with the shape of the cards
            plant = sheet.crop([round(x * sheet.width / 256) for x in plants[i % len(plants)][:4]])
            plant = plant.crop(plant.getchannel('A').point(lambda a: 255 * (a > 40)).getbbox())
            places[box] = plant.width / plant.height, (*plants[i % len(plants)], .25)[4]
            w, h = box[2] - box[0], box[3] - box[1]
            edge = max(2, w // 40)
            plant = clean_edges(plant, Image).convert('RGBa').resize((w - 2 * edge, h - 2 * edge), Image.LANCZOS).convert('RGBA')
            before, after = light(old.crop(box)), light(plant)
            if before and after:
                k = min(1.6, max(.5, before / after))
                plant = Image.merge('RGBA', [c.point(lambda v: min(255, round(v * k))) for c in plant.split()[:3]] + [plant.getchannel('A')])
            new.paste((0, 0, 0, 0), box)
            new.paste(plant, (box[0] + edge, box[1] + 2 * edge))
        if not places:
            continue
        body = b''
        for i, (head, v, idx, r, quads) in enumerate(models):
            box = (round(r[0] * W), round(r[1] * H), round(r[2] * W), round(r[3] * H))
            if quads and box in places:
                v, idx = tuft(quads, *places[box], random.Random('%s %d' % (level, i)))
                v = [(x, y, z, r[0] + (r[2] - r[0]) * s, r[1] + (r[3] - r[1]) * t) for x, y, z, s, t in v]
            m = head + struct.pack('<2I', len(v), len(idx)) + b''.join(struct.pack('<5f', *p) for p in v) + struct.pack('<%dH' % len(idx), *idx)
            body += struct.pack('<2I', i, len(m)) + m
        layer.put(d + 'level.details', b''.join(struct.pack('<2I', i, len(c)) + c for i, c in
                                                ((i, body if i & 0x7fffffff == 1 else c) for i, c in thm_chunks(data))))
        layer.put(d + 'build_details.dds', atlas_dds(new, Image, ImageStat))


def atlas_dds(im, Image, ImageStat, dxt5=False):
    import io
    alpha = im.getchannel('A')
    # the colour under the holes shows through at the edges of the leaves
    fill = [round(x) for x in ImageStat.Stat(im.convert('RGB'), alpha.point(lambda a: 255 * (a > 127))).mean]
    body, n, w, h = b'', 0, im.width, im.height

    full = ImageStat.Stat(alpha.point(lambda a: 255 * (a > 127))).mean[0]
    small = im.convert('RGBa')
    while True:
        lvl = small.resize((w, h), Image.BOX).convert('RGBA')
        a = lvl.getchannel('A')
        if n and min(w, h) >= 4:
            # far grass must not get thinner: the same share of the picture stays opaque
            hist, need, total = a.histogram(), full / 255 * w * h, 0
            for cut in range(255, 0, -1):
                total += hist[cut]
                if total >= need:
                    break
            a = a.point(lambda v: min(255, round(v * 128 / max(1, cut))))
        rgb = Image.composite(lvl.convert('RGB'), Image.new('RGB', (w, h), tuple(fill)), lvl.getchannel('A').point(lambda v: 255 * (v > 8)))
        r, g, b = rgb.split()
        if dxt5:
            whole, f = Image.new('RGBA', ((w + 3) // 4 * 4, (h + 3) // 4 * 4), tuple(fill) + (0,)), io.BytesIO()
            whole.paste(Image.merge('RGBA', (r, g, b, a)))
            whole.save(f, 'DDS', pixel_format='DXT5')
            body += f.getvalue()[128:]
        else:
            body += Image.merge('RGBA', (b, g, r, a)).tobytes()
        n += 1
        if w == h == 1:
            return dds_header(im.width, im.height, n, b'DXT5' if dxt5 else b'') + body
        w, h = max(1, w // 2), max(1, h // 2)


# --------------------------------------------------------------------------------------------------------------- skies
def sky_print(t):
    """brightness of a cube map on a coarse grid: the same sky gives the same print at any size"""
    if not t.block or t.cc not in (b'DXT1', b'DXT3', b'DXT5') or t.w != t.h:
        return None
    face = sum(t.size(w, h) for _, w, h in t.levels())
    n, r = t.w // 4, []
    if len(t.body) < face * 6 or n < 64:
        return None
    step, cell = n // 64, n // 16
    for f in range(6):
        for y in range(16):
            for x in range(16):
                s = 0
                for j in range(0, cell, step):
                    for i in range(0, cell, step):
                        c = struct.unpack_from('<2H', t.body, f * face + ((y * cell + j) * n + x * cell + i) * t.block + t.block - 8)
                        s += sum((v >> 11) * 2.4 + (v >> 5 & 63) * 2.36 + (v & 31) * .88 for v in c)
                r.append(s / 32)
    return r


def alike(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va, vb = sum((x - ma) ** 2 for x in a), sum((x - mb) ** 2 for x in b)
    if not va or not vb or not .85 < (ma + 2) / (mb + 2) < 1.18:
        return 0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** .5


def skies():
    """The weather settings of the mod are balanced for Anomaly's light and have no sun position, so ours stay. Its
    skies are taken where they are the very same sky, only sharper: the sun is then where our light comes from."""
    files = textures_of('sky', 'af3_a_clear')
    if not files:
        return
    layer, s = Layer('57_gw_skies'), 'textures\\sky\\'
    better = []
    for f in sorted(files):
        if f.startswith(s + 'af') and f.endswith('.dds') and '#small' not in f:
            try:
                t = Dds(files[f])
                p = t.w >= 1024 and sky_print(t)
            except (ValueError, struct.error):
                continue
            if p:
                better.append((p, t.w, f))
    for f in sorted(GAME):
        if f.startswith(s + 'af') and f.endswith('.dds') and '#small' not in f:
            t = Dds(GAME[f])
            p = sky_print(t)
            best = max(((alike(p, q), n) for q, w, n in better if w > t.w), default=(0, '')) if p else (0, '')
            if best[0] > .98:
                with open(files[best[1]], 'rb') as g:
                    layer.put(f, g.read())
    layer.report()


# --------------------------------------------------------------------------------------------------------------- packs
def picture(Image, data, limit):
    """the first level that fits into `limit`, decoded; Pillow knows BC7, Dds only the layout"""
    import io
    t = Dds.__new__(Dds)
    t.load(data)
    for o, w, h in t.levels():
        if max(w, h) <= limit:
            break
    head = bytearray(t.head)
    struct.pack_into('<2I', head, 12, h, w)
    struct.pack_into('<I', head, 28, 1)
    im = Image.open(io.BytesIO(bytes(head) + bytes(t.body[o:o + t.size(w, h)])))
    # an opaque DXT1 has no alpha at all
    return im.convert('RGBA')


def encoded(im, Image, cc):
    """DXT1 or DXT5 with all the mip levels"""
    import io
    body, n, w, h = b'', 0, im.width, im.height
    im = im if cc == b'DXT5' else im.convert('RGB')
    small = im
    while True:
        f = io.BytesIO()
        lvl = Image.new(im.mode, ((small.width + 3) // 4 * 4, (small.height + 3) // 4 * 4))
        lvl.paste(small.resize(lvl.size, Image.BILINEAR) if lvl.size != small.size else small)
        lvl.convert('RGBA').save(f, 'DDS', pixel_format=cc.decode())
        body += f.getvalue()[128:]
        n += 1
        if small.size == (1, 1):
            return dds_header(w, h, n, cc) + body
        small = small.resize((max(1, small.width // 2), max(1, small.height // 2)), Image.BOX)


def pack_picture(job):
    """(name, dds in the game's own light and hue or None, note). Runs in a process of its own"""
    from PIL import Image, ImageStat
    name, new, old, limit, hue = job
    try:
        im, was = [picture(Image, d if isinstance(d, bytes) else open(d, 'rb').read(), n) for d, n in ((new, limit), (old, 256))]
        holes = []
        for i in (im.resize(was.size, Image.BOX), was):
            solid = i.getchannel('A').point(lambda a: 255 * (a > 127))
            holes.append(1 - ImageStat.Stat(solid).mean[0] / 255)
        cut = holes[1] > .01
        if cut and abs(holes[0] - holes[1]) > .1:
            return name, None, 'holes %.0f %% instead of %.0f %%' % (holes[0] * 100, holes[1] * 100)
        mask = was.getchannel('A').point(lambda a: 255 * (a > 127)) if cut else None
        a, b = [ImageStat.Stat(i.convert('RGB').resize(was.size, Image.BOX), mask).mean for i in (im, was)]
        lum = lambda c: max(1, sum(x * y for x, y in zip(c, (.3, .59, .11))))
        light = lum(b) / lum(a)
        k = [min(4, max(.5, light * (max(1, y) / max(1, x) / light) ** hue)) for x, y in zip(a, b)]
        # the brightest parts bend towards white instead of being cut off
        r, g, bl = [c.point([min(255, round(v if v < 200 else 200 + 55 * (1 - 2.718 ** ((200 - v) / 55)))) for v in (i * q for i in range(256))])
                    for c, q in zip(im.convert('RGB').split(), k)]
        rgb = Image.merge('RGB', (r, g, bl))
        if cut:
            return name, encoded(Image.merge('RGBA', (*rgb.split(), im.getchannel('A'))), Image, b'DXT5'), ''
        return name, encoded(rgb, Image, b'DXT1'), ''
    except Exception as e:
        return name, None, repr(e)


def packs():
    """Three packs for Anomaly. Each of them has its own idea of light: ATO and Rotten Life are a third darker than the
    game, so the brightness is brought to the game's own and the hue most of the way."""
    import concurrent.futures, tempfile
    sys.path.insert(0, os.path.join(HERE, 'tools'))
    from xdb import Xdb
    choice, who = {}, None
    with open(os.path.join(HERE, 'gw_gamma', 'texture_packs.txt')) as f:
        for line in f:
            line = line.strip()
            if line.startswith('['):
                who = choice.setdefault(line[1:-1], [])
            elif line and line[0] != ';':
                who.append(line)
    found = {w: {} for w in choice}
    marks = {'ato': 'ato 5', 'rotten': 'rotten_life'}
    for root, dirs, names in os.walk(ARGS.packs):
        dirs.sort()
        low = root.lower()
        if os.path.basename(low) == 'gamedata':
            dirs[:] = []
            for w, m in marks.items():
                if m in low and not re.search(r'\\\d+_[12]k grounds|/\d+_[12]k grounds', low):
                    found[w].update(index(root))
        for n in names:
            if n.lower() == 'classic textures.db0':
                db, found['classic'] = Xdb(os.path.join(root, n)), None
    layer = Layer('61_gw_packs')
    with tempfile.TemporaryDirectory() as tmp:
        if found['classic'] is None:
            found['classic'] = {}
            for n in choice['classic']:
                for tail in ('.dds', '.thm', '_bump.dds', '_bump#.dds'):
                    k = 'textures\\' + n.rstrip(' ~') + tail
                    if k in db.names:
                        p = os.path.join(tmp, '%d%s' % (len(found['classic']), tail[-4:]))
                        with open(p, 'wb') as f:
                            f.write(db.read(k))
                        found['classic'][k] = p
        jobs, whose, flat = [], {}, set()
        for w, ns in choice.items():
            for n in ns:
                k = 'textures\\' + n.rstrip(' ~')
                if k + '.dds' not in found[w] or k + '.dds' not in GAME:
                    layer.skipped.append('%s: %s' % (k, 'not in the game' if k + '.dds' in found[w] else 'not found in ' + w))
                    continue
                whose[k] = found[w]
                if n.endswith('~'):
                    flat.add(k)
                jobs.append((k, found[w][k + '.dds'], GAME[k + '.dds'], ARGS.max, 0 if '\\veh\\' in k or '\\sign\\' in k else .7))
        with concurrent.futures.ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as ex:
            for k, data, note in ex.map(pack_picture, jobs):
                if not data:
                    layer.skipped.append('%s: %s' % (k, note))
                    continue
                take(layer, whose[k], k, colour=data, relief=1024)
                if k in flat and k + '.dds' in layer.done and k + '_bump.dds' not in layer.done and k + '_bump.dds' in GAME:
                    # normal straight up and no gloss: x in alpha, y in blue, z in green, gloss in red
                    layer.put(k + '_bump.dds', dds_header(4, 4, 1, b'DXT5') + struct.pack('<2B6x2HI', 128, 128, 4 << 11 | 63 << 5 | 16, 4 << 11 | 63 << 5 | 16, 0))
                    layer.put(k + '_bump#.dds', flat_bump_x())
    layer.report()


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('mods')
    a.add_argument('game')
    a.add_argument('--out')
    a.add_argument('--max', type=int, default=2048)
    a.add_argument('--packs')
    a.add_argument('--only', type=int)
    ARGS = a.parse_args()
    OUT = ARGS.out or os.path.join(ARGS.game, 'ixr_addons')
    GAME = {k: v for k, v in index(os.path.join(ARGS.game, 'gamedata')).items() if k.startswith(('textures\\', 'levels\\'))}
    if not GAME:
        die('no gamedata\\textures in ' + ARGS.game)
    addons = os.path.join(ARGS.game, 'ixr_addons')
    for d in sorted(os.listdir(addons)) if os.path.isdir(addons) else []:
        if os.path.isdir(os.path.join(addons, d)) and not re.match(r'(5[0-7]|61)_gw_', d):
            GAME.update((k, v) for k, v in index(os.path.join(addons, d)).items() if k.startswith(('textures\\', 'levels\\')))
    os.makedirs(OUT, exist_ok=True)
    for part in (vehicles, terrain, flora, skies, ixrtr) if ARGS.only != 61 else ():
        part()
    if ARGS.packs:
        packs()
