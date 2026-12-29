#!/usr/bin/env python3
"""Layer 66_gw_flora_mix: plants of "Aydin's Grass Tweaks" among our own grass.

    gen_gw_gamma_flora.py <layer 56 with levels/> <Aydin's AUTUMN .../gamedata> <out folder of the layer>

The tufts of layer 56 keep their shape and get drier (WITHER). Every level gets new detail objects (bushes, ferns, reeds, dry stalks), their
pictures are put beside the old ones in the atlas, and a part of the slots of level.details gets the new plants: in
patches of one or two kinds, and here and there alone. Where a slot has an empty place it is taken, otherwise one of the
bushes there gives way, so the number of tufts on the ground does not grow.
Deleting the layer brings the old grass back. The pictures are other people's work: not for the repo."""
import math
import os
import random
import struct
import sys

import numpy as np
from PIL import Image, ImageStat

from gen_gw_gamma_textures import atlas_dds, clean_edges, detail_models, thm_chunks, upright_quads

SIZE = 1.0      # height of all the new plants at once
PATCHES = .72   # share of the ground where the new plants grow in patches
THIRD = .6      # share of the patches with a third kind of plants
ALONE = .55     # share of the rest where a single one stands
LIGHT = 1.2     # brightness against the old grass of the level
COLOUR = .6, .8  # saturation of the dry new plants and of the green ones, 1 as in the mod: too orange beside our dry olive grass
BROWN = {'red twig': (1.12, .86, .8), 'dry umbels': (1.1, .9, .85), 'dry bush': (1.06, .92, .9)}  # they stand apart from the straw
SPREAD = 1.4, 1.4  # the game multiplies them by r__detail_rnd_scale_min and _max, .5 and .9 by default
STRAW = 1.13, .6    # red and blue of the dry plants against their green
WITHER = .5, (.97, .86, .74)  # saturation and tint of the old tufts, so that they stand as dry as the new ones
BEND = 3        # segments of a card, so that the wind can bend it
SHEET = (2048, 1024)

# name: atlas, place in 1/256 of its sides, height in metres, how it is built, how often, how often near water
P = {
    'leafy bush':   ('l01_escape', (20, 0, 83, 64), .62, 'cross', 1.0, .6),
    'fern small':   ('l01_escape', (96, 16, 132, 64), .42, 'fan', .8, .8),
    'fern wide':    ('l01_escape', (124, 192, 160, 256), .50, 'fan', 1.0, 1.0),
    'fern narrow':  ('l01_escape', (94, 192, 122, 256), .46, 'fan', .7, .7),
    'red twig':     ('l01_escape', (236, 0, 250, 64), .42, 'clump', .8, .5),
    'thistle':      ('l01_escape', (51, 65, 86, 128), .55, 'cross', .8, .6),
    'dry bush':     ('l01_escape', (84, 86, 128, 192), .85, 'cross', .7, .7),
    'long grass':   ('l01_escape', (128, 97, 192, 192), .85, 'clump', 1.8, 1.8),
    'reed grass':   ('l01_escape', (192, 65, 256, 192), 1.2, 'clump', 1.7, 3.4),
    'low grass':    ('l01_escape', (128, 64, 192, 96), .28, 'clump', .8, .8),
    'green shrub':  ('zaton', (192, 131, 256, 192), .55, 'cross', .8, .8),
    'broad blades': ('zaton', (103, 162, 160, 224), .50, 'clump', .8, 1.2),
    'dry umbels':   ('zaton', (222, 192, 256, 256), .85, 'cross', 1.2, 1.2),
    'plumes':       ('l10_red_forest', (0, 0, 64, 128), 1.1, 'clump', 1.8, 3.0),
    'horsetail':    ('l10_red_forest', (160, 0, 192, 128), .52, 'clump', .8, 1.0),
    'burdock':      ('l10_red_forest', (192, 0, 224, 128), .60, 'cross', .7, .7),
}
DRY = {'dry bush', 'long grass', 'reed grass', 'low grass', 'dry umbels', 'plumes', 'red twig', 'thistle'}
WET = {'k00_marsh', 'l08_yantar', 'zaton', 'l10_red_forest'}


def cut(sheets, name):
    """the plant alone, without the holes around it and without stray leaves of its neighbours"""
    atlas, box = P[name][:2]
    im = sheets[atlas]
    im = im.crop([round(c * s / 256) for c, s in zip(box, im.size * 2)])
    im = im.crop(im.getchannel('A').point(lambda a: 255 * (a > 60)).getbbox())
    return clean_edges(im, Image)


def withered(im):
    """the old tufts: less colour, and their white flowers are over"""
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]
    luma = (rgb @ np.array((.3, .59, .11), np.float32))[..., None]
    white = np.clip((rgb.min(-1, keepdims=True) - 70) / 60, 0, 1)
    rgb = (luma + (rgb - luma) * WITHER[0]) * np.array(WITHER[1], np.float32) * (1 - .5 * white)
    return Image.fromarray(np.concatenate([rgb, a[..., 3:]], -1).clip(0, 255).astype(np.uint8))


def pack(plants):
    """[(name, picture)] on shelves of one sheet; the biggest common scale that fits"""
    order = sorted(plants, key=lambda n: -P[n][2])
    full = {n: (plants[n].width / plants[n].height * P[n][2] ** .5, P[n][2] ** .5) for n in order}
    scale = 1400
    while True:
        x = y = high = 0
        places = {}
        for n in order:
            w, h = (max(8, round(v * scale)) for v in full[n])
            if x + w + 16 > SHEET[0]:
                x, y, high = 0, y + high, 0
            places[n] = (x + 8, y + 8, x + 8 + w, y + 8 + h)
            x, high = x + w + 16, max(high, h + 16)
        if y + high <= SHEET[1]:
            return places
        scale *= .98


def cards(kind, high, shape, rnd):
    """[(x, z, yaw, height, width, lean, direction of the lean)]"""
    r = []
    if kind == 'cross':             # a bush: pictures through one middle
        first = rnd.uniform(0, math.pi)
        for k in range(4):
            r.append((0, 0, first + k * math.pi / 4 + rnd.uniform(-.15, .15), high * (1, .92, .84, .76)[k], shape, .06, rnd.uniform(0, 6.28)))
    elif kind == 'fan':             # a fern: fronds from one root, each hangs outwards
        n, first = 6, rnd.uniform(0, 6.28)
        for k in range(n):
            out = first + k * 2 * math.pi / n + rnd.uniform(-.25, .25)
            r.append((math.cos(out) * .03, math.sin(out) * .03, out + math.pi / 2, high * rnd.uniform(.75, 1.05), shape, rnd.uniform(.6, .95), out))
    else:                           # grass: tufts beside each other
        for k in range(7):
            out, far = k * 2 * math.pi / 7 + rnd.uniform(-.4, .4), high * rnd.uniform(.1, .42)
            r.append((math.cos(out) * far, math.sin(out) * far, rnd.uniform(0, math.pi), high * rnd.uniform(.75, 1.08), shape, rnd.uniform(.1, .25), out))
    return r


def model(name, shape, uv, rnd):
    """a detail object as it lies in the file"""
    v, idx = [], []
    for x, z, yaw, high, k, lean, out in cards(P[name][3], P[name][2] * SIZE, shape, rnd):
        half, along, away, mirror, first = high * k / 2, (math.cos(yaw), math.sin(yaw)), (math.cos(out), math.sin(out)), rnd.random() < .5, len(v)
        for s in range(BEND + 1):
            t = s / BEND
            o, y = high * lean * t ** 1.6, high * t * (1 - .3 * lean * t)
            for side in (-1, 1):
                u = (side > 0) != mirror
                v.append((x + along[0] * half * side + away[0] * o, y - .03, z + along[1] * half * side + away[1] * o,
                          uv[0] + (uv[2] - uv[0]) * u, uv[1] + (uv[3] - uv[1]) * (1 - t)))
            if s:
                i = first + 2 * s
                idx += [i - 2, i, i - 1, i - 1, i, i + 1]
    return struct.pack('<I2f2I', 0, *SPREAD, len(v), len(idx)) + b''.join(struct.pack('<5f', *p) for p in v) + struct.pack('<%dH' % len(idx), *idx)


def noise(rng, h, w, cell):
    """smooth, 0..1 with an even spread"""
    g = rng.random((h // cell + 3, w // cell + 3))
    y, x = np.arange(h) / cell, np.arange(w) / cell
    iy, ix = y.astype(int), x.astype(int)
    fy, fx = y - iy, x - ix
    fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None]
    a = (g[iy][:, ix] * (1 - fx) + g[iy][:, ix + 1] * fx) * (1 - fy) + (g[iy + 1][:, ix] * (1 - fx) + g[iy + 1][:, ix + 1] * fx) * fy
    return a


def plant_slots(raw, w, h, upright, first, weights, seed):
    """new ids in the slots; returns the slots and what was done"""
    a = np.frombuffer(raw, '<u8').reshape(-1, 2).copy()
    lo, pal, n = a[:, 0], a[:, 1].copy(), len(a)
    rng = np.random.default_rng(seed)
    ids = np.stack([(lo >> np.uint64(20 + 6 * i)) & np.uint64(63) for i in range(4)], 1).astype(int)
    pals = np.stack([(pal >> np.uint64(16 * i)) & np.uint64(0xffff) for i in range(4)], 1)
    is_up = np.isin(ids, upright)
    grassy = is_up.any(1)
    # what would grow here, and what beside it
    score = np.stack([(noise(rng, h, w, 7).ravel() + rng.random(n) * .12) * k ** .5 for k in weights], 1)
    best = np.argsort(-score, 1)[:, :3]
    where = noise(rng, h, w, 9).ravel() + noise(rng, h, w, 4).ravel() * .5
    patch = grassy & (where > np.quantile(where[grassy], 1 - PATCHES))
    alone = grassy & ~patch & (rng.random(n) < ALONE)
    best[alone, 0] = rng.choice(len(weights), alone.sum(), p=np.array(weights) / sum(weights))
    for turn, mask in ((0, patch | alone), (1, patch), (2, patch & (rng.random(n) < THIRD))):
        # an empty place next to a bush first; otherwise a bush gives way, but never the last one
        empty, up = ids == 63, is_up & (ids < first)
        order = rng.random((n, 4)) + np.where(empty, 2, np.where(up, 1, -9))
        to = order.argmax(1)
        rows = np.arange(n)
        take = mask & (empty[rows, to] | (up.sum(1) > 1))
        like = np.where(up, pals.astype(float) + 1, 0).argmax(1)
        r, t = rows[take], to[take]
        fresh = empty[r, t]
        pals[r[fresh], t[fresh]] = pals[r[fresh], like[r[fresh]]]
        ids[r, t] = first + best[r, turn]
    lo &= ~np.uint64(0xffffff << 20)
    pal[:] = 0
    for i in range(4):
        lo |= ids[:, i].astype(np.uint64) << np.uint64(20 + 6 * i)
        pal |= pals[:, i] << np.uint64(16 * i)
    a[:, 1] = pal
    return a.tobytes(), (ids[ids < 63] >= first).mean(), ((ids >= first) & (ids < 63)).any(1).sum() / max(1, grassy.sum())


def level(name, src, sheets, out):
    data = open(os.path.join(src, 'level.details'), 'rb').read()
    version, count, ox, oz, w, h = struct.unpack('<2I2i2I', next(d for i, d in thm_chunks(data) if i == 0))
    models = detail_models(data)
    # the tufts of layer 56 are cards of 8 vertices; leaves on the ground are flat
    upright = [i for i, (_, v, _) in enumerate(models) if max(p[1] for p in v) - min(p[1] for p in v) > .3]
    assert count == len(models) and count + len(P) < 63 and upright, name
    old = Image.open(os.path.join(src, 'build_details.dds')).convert('RGBA')
    plants = {n: cut(sheets, n) for n in P}
    places = pack(plants)
    size = (old.width, old.height + SHEET[1]) if old.height == SHEET[1] else (old.width * 2, old.height)
    at = (0, old.height) if size[0] == old.width else (old.width, 0)
    new = Image.new('RGBA', size)
    
    def light(im):
        return ImageStat.Stat(im.convert('L'), im.getchannel('A').point(lambda a: 255 * (a > 127))).mean[0]

    def tone(name, im):
        # the mod's ferns are blue-grey, our grass is olive; what is dry becomes straw
        a = np.asarray(im).astype(np.float32)
        red, blue = STRAW if name in DRY else (.98, .6)
        a[..., 0] = np.maximum(a[..., 0], a[..., 1] * red)
        a[..., 2] = np.minimum(a[..., 2], a[..., 1] * blue)
        return Image.fromarray(np.minimum(a, 255).astype(np.uint8))
    plants = {n: tone(n, im) for n, im in plants.items()}
    old = withered(old)
    mean = sum(light(p) for p in plants.values()) / len(plants)
    k = light(old) / mean * LIGHT
    new.paste(old, (0, 0))
    heads = []
    for i, n in enumerate(P):
        box = [c + at[j % 2] for j, c in enumerate(places[n])]
        # dark plants stay darker than light ones, but only half as much as in the mod
        own = k * (mean / light(plants[n])) ** .5
        im = plants[n].convert('RGBa').resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS).convert('RGBA')
        im = Image.merge('RGBA', [c.point(lambda v: min(255, round(v * own))) for c in im.split()[:3]] + [im.getchannel('A')])
        im = Image.composite(im, Image.merge('RGBA', [im.convert('L')] * 3 + [im.getchannel('A')]), Image.new('L', im.size, round(255 * COLOUR[n not in DRY])))
        if n in BROWN:
            im = Image.merge('RGBA', [c.point(lambda v, f=f: min(255, round(v * f))) for c, f in zip(im.split(), (*BROWN[n], 1))])
        new.paste(im, box[:2])
        uv = (box[0] / size[0], box[1] / size[1], box[2] / size[0], box[3] / size[1])
        heads.append(model(n, plants[n].width / plants[n].height, uv, random.Random('%s %s' % (name, n))))
    names = models[0][0][:-12]          # shader and texture, the same for every object
    ku, kv = old.width / size[0], old.height / size[1]
    body = b''
    for i, (head, v, idx) in enumerate(models):
        m = head + struct.pack('<2I', len(v), len(idx)) + b''.join(struct.pack('<5f', x, y, z, s * ku, t * kv) for x, y, z, s, t in v) + struct.pack('<%dH' % len(idx), *idx)
        body += struct.pack('<2I', i, len(m)) + m
    for i, m in enumerate(heads):
        body += struct.pack('<2I', count + i, len(names + m)) + names + m
    weights = [p[5 if name in WET else 4] for p in P.values()]
    parts = []
    for i, c in thm_chunks(data):
        t = i & 0x7fffffff
        if t == 0:
            c = struct.pack('<2I2i2I', version, count + len(P), ox, oz, w, h)
        elif t == 1:
            c = body
        elif t == 2:
            assert len(c) == 16 * w * h
            c, share, ground = plant_slots(c, w, h, upright, count, weights, sum(name.encode()))
        parts.append(struct.pack('<2I', i, len(c)) + bytes(c))
    d = os.path.join(out, 'levels', name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'level.details'), 'wb').write(b''.join(parts))
    open(os.path.join(d, 'build_details.dds'), 'wb').write(atlas_dds(new, Image, ImageStat, dxt5=True))
    return '%-20s %d objects, new plants: %2.0f %% of all, on %2.0f %% of the grass, light x%.2f' % (name, count + len(P), share * 100, ground * 100, k)


if __name__ == '__main__':
    layer, mod, out = sys.argv[1:4]
    sheets = {a: Image.open(os.path.join(mod, 'levels', a, 'build_details.dds')).convert('RGBA') for a in {p[0] for p in P.values()}}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: %s\ndepends:\n  - ixray_core\n' % os.path.basename(out.rstrip('/\\'))[3:])
    for n in sys.argv[4:] or sorted(os.listdir(os.path.join(layer, 'levels'))):
        print(level(n, os.path.join(layer, 'levels', n), sheets, out), flush=True)
