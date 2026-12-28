# Contact sheets of the same texture in the game and in several mods, to choose whose to take. Needs Pillow.
# usage: python compare_textures.py <game dir> <out dir> name=<gamedata dir, dir of such dirs or .db0> ...
# Writes textures.json (sizes, formats, mean colours) and a sheet for each group of textures. Changes nothing else.
import concurrent.futures, io, json, os, re, struct, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xdb import Xdb

CELL, FOUR = 200, {b'DXT1': 8, b'ATI1': 8, b'BC4U': 8}


def known(n):
    return n.endswith('.dds') and (n.startswith('textures\\') or n.startswith('levels\\'))


def scan(root):
    """{path from gamedata: [(label of the variant, real path)]}"""
    r = {}
    for d, _, files in os.walk(root):
        rel = os.path.relpath(d, root).replace('/', '\\').lower().split('\\')
        rel = [] if rel == ['.'] else rel
        k = rel.index('gamedata') + 1 if 'gamedata' in rel else 0
        for f in files:
            n = '\\'.join(rel[k:] + [f.lower()])
            if known(n):
                r.setdefault(n, []).append((rel[k - 2] if k > 1 else '', os.path.join(d, f)))
    return r


def small(b):
    """(w, h, format, mips, picture) from the level of about 256 px"""
    h, w, mips, cc = *struct.unpack_from('<2I', b, 12), max(1, struct.unpack_from('<I', b, 28)[0]), b[84:88]
    start, block, bits = 128, FOUR.get(cc, 16), struct.unpack_from('<I', b, 88)[0]
    if cc == b'DX10':
        dx = struct.unpack_from('<I', b, 128)[0]
        start, block = 148, 8 if dx in (70, 71, 72, 79, 80, 81) else 16
        name = 'dx%d' % dx
    else:
        name = cc.decode('latin1') if cc.strip(b'\0') else 'raw%d' % bits
    o, x, y = start, w, h
    size = lambda x, y: (x + 3) // 4 * ((y + 3) // 4) * block if cc.strip(b'\0') else x * y * bits // 8
    for _ in range(mips - 1):
        if max(x, y) <= 256:
            break
        o, x, y = o + size(x, y), max(1, x // 2), max(1, y // 2)
    head = bytearray(b[:start])
    struct.pack_into('<2I', head, 12, y, x)
    struct.pack_into('<I', head, 28, 1)
    im = Image.open(io.BytesIO(bytes(head) + b[o:o + size(x, y)]))
    return w, h, name, mips, im.convert('RGBA')


def one(job):
    who, label, src, name = job
    try:
        if src.lower().endswith(('.db0', '.xdb0')):
            b = DBS.setdefault(src, None) or DBS.__setitem__(src, Xdb(src)) or DBS[src]
            b = b.read(name)
        else:
            with open(src, 'rb') as f:
                b = f.read()
        w, h, fmt, mips, im = small(b)
        rgb = im.convert('RGB').resize((1, 1), Image.BOX).getpixel((0, 0))
        im = im.convert('RGB')
        im.thumbnail((CELL, CELL))
        s = io.BytesIO()
        im.save(s, 'JPEG', quality=88)
        return who, label, name, dict(w=w, h=h, fmt=fmt, mips=mips, mean=rgb, bytes=len(b)), s.getvalue()
    except Exception as e:
        return who, label, name, dict(error=repr(e)), None


DBS = {}


def main():
    game, out = sys.argv[1:3]
    os.makedirs(out, exist_ok=True)
    now, addons = {}, os.path.join(game, 'ixr_addons')
    for d in [os.path.join(game, 'gamedata')] + [os.path.join(addons, x) for x in sorted(os.listdir(addons))]:
        for n, v in scan(d).items():
            now[n] = os.path.basename(d), v[0][1]
    mods, order = {}, ['game']
    for a in sys.argv[3:]:
        who, p = a.split('=', 1)
        order.append(who)
        mods[who] = {n: [('', p)] for n in Xdb(p).names if known(n)} if os.path.isfile(p) else scan(p)
    main_ = lambda n: not re.search(r'_(bump#?|height|mask)\.dds$', n)
    names = sorted({n for m in mods.values() for n in m if main_(n)} & set(now))
    print('game knows', len(now), 'files; common names:', len(names), flush=True)
    for who, m in mods.items():
        mine = {n for n in m if main_(n)}
        print(who, len(mine), 'textures, known to the game:', len(mine & set(now)), flush=True)
    jobs = [('game', *now[n], n) for n in names]
    jobs += [(who, l, p, n) for who, m in mods.items() for n in names for l, p in m.get(n, ())]
    data, pics = {}, {}
    with concurrent.futures.ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as ex:
        for who, label, n, info, pic in ex.map(one, jobs, chunksize=8):
            info['bump'] = (n[:-4] + '_bump.dds') in (now if who == 'game' else mods[who])
            data.setdefault(n, {}).setdefault(who, []).append(dict(info, label=label))
            pics.setdefault(n, []).append((order.index(who), who, label, info, pic))
    with open(os.path.join(out, 'textures.json'), 'w') as f:
        json.dump(dict(textures=data, unknown={w: sorted(n for n in m if main_(n) and n not in now) for w, m in mods.items()},
                       bumps={w: sorted(n for n in m if not main_(n)) for w, m in mods.items()}), f)
    groups = {}
    for n in names:
        groups.setdefault(n.split('\\')[1] if n.startswith('textures') else 'levels', []).append(n)
    for g, ns in groups.items():
        for part in range(0, len(ns), 12):
            rows = ns[part:part + 12]
            wide = max(len(pics[n]) for n in rows)
            im = Image.new('RGB', (wide * (CELL + 6), len(rows) * (CELL + 30)), (20, 20, 20))
            dr = ImageDraw.Draw(im)
            for y, n in enumerate(rows):
                for x, (_, who, label, info, pic) in enumerate(sorted(pics[n], key=lambda p: p[:3])):
                    at = x * (CELL + 6), y * (CELL + 30)
                    if pic:
                        im.paste(Image.open(io.BytesIO(pic)), at)
                    t = '%s %s %s' % (who, label[:14], '%dx%d %s' % (info['w'], info['h'], info['fmt']) if pic else 'ERROR')
                    dr.text((at[0] + 2, at[1] + CELL + 2), t[:36], fill=(255, 220, 90))
                    if x == 0:
                        dr.text((at[0] + 2, at[1] + CELL + 14), n, fill=(200, 200, 200))
            im.save(os.path.join(out, '%s_%02d.jpg' % (g, part // 12)), quality=85)
    print('done', flush=True)


if __name__ == '__main__':
    main()
