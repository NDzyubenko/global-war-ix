#!/usr/bin/env python3
"""Layer 67_gw_autumn: withering trees, bushes and reeds of "Aydin's Grass Tweaks - AUTUMN TREES" on the game's trees.

    gen_gw_gamma_autumn.py <game's gamedata/textures/trees> <Aydin's AUTUMN TREES .../gamedata/textures/lfo> <layer 56> <out folder of the layer>

The meshes of the trees stay: only branches drawn from the same corner of the picture are swapped, needles are dulled.
Far trees are flat pictures baked with the old green leaves: lod.ps.hlsl of the layer turns them to the same colour.
Bark is not touched, it belongs to IXRTR (layer 53). Deleting the layer brings the old trees back.
The pictures are other people's work: not for the repo."""
import os
import shutil
import struct
import sys

import numpy as np
from PIL import Image, ImageStat

from gen_gw_gamma_textures import atlas_dds, clean_edges

HERE = os.path.dirname(os.path.abspath(__file__))
SIDE = 2048
BRIGHT = .85    # the mod is 2-3 times darker than the game: 0 = leave it so, 1 = as bright as the game's own

# ours: theirs, saturation
SWAP = {
    'vetkagreen1': ('lftrees_vetkagreen1', .72), 'vetkagreen3': ('lftrees_vetka', .85), 'vetkagreen5': ('lftrees_orex_red_dry', .85),
    'dub': ('lftrees_dub_red', .8), 'dub_red': ('lftrees_dub_red', .95), 'orex': ('lftrees_vetkabig_rotten', .9),
    'orex_red': ('lfo_trees/bushes/trees_bushes_00', .9), 'vetkabig': ('lftrees_vetkabig_rotten', .9), 'vetkasux2': ('lfo_trees/bushes/trees_bushes_dead', 1),
    'sosna': ('lfo_trees/pine/trees_atp_pine', 1), 'sosna_sux': ('lfo_trees/spruce/trees_atp_spruce_dead', 1),
    'kamish_big_01': ('lftrees_kamish_big_01', .8), 'kamish_big_02': ('lftrees_kamish_big_02', .45), 'kamish_sux': ('lftrees_kamish_sux', 1),
    'kamysh': ('lftrees_kamysh', 1), 'osoka_sux': ('lftrees_osoka_sux', 1),
}
NEEDLES = 'elka', 'elka_sux', 'sosna_low', 'sosna_sux_low', 'sosna_red_low'   # nothing alike in the mod: dulled
NO_RELIEF = 'vetkagreen1', 'vetkagreen3', 'vetkabig', 'vetkasux2', 'kamish_big_01', 'kamish_big_02'  # layer 56 gave them a relief of other leaves


def dull(rgb):
    """the same as GwAutumn in lod.ps.hlsl"""
    luma = rgb @ np.array((.3, .59, .11), np.float32)
    c = luma[..., None] + (rgb - luma[..., None]) * .5
    green = np.clip((rgb[..., 1] - rgb[..., 0]) / np.maximum(rgb[..., 1], 1) * 4, 0, 1)[..., None]
    return c * (1 + (np.array((1.02, .86, .74), np.float32) - 1) * green)


def mean(im):
    return ImageStat.Stat(im.convert('L'), im.getchannel('A').point(lambda a: 255 * (a > 127))).mean[0]


def picture(path):
    im = Image.open(path).convert('RGBA')
    k = SIDE / max(im.size)
    return im.resize([round(s * k) for s in im.size], Image.LANCZOS) if k < 1 else im


def no_relief(old):
    """the description of a texture with its bump switched off (1 = none)"""
    out, o = b'', 0
    while o + 8 <= len(old):
        i, s = struct.unpack_from('<2I', old, o)
        c = old[o + 8:o + 8 + s]
        if i == 0x0817:
            c = c[:4] + struct.pack('<I', 1) + b'\0'
        out += struct.pack('<2I', i, len(c)) + c
        o += 8 + s
    return out


def main(game, mod, layer56, out):
    trees = os.path.join(out, 'textures', 'trees')
    os.makedirs(trees, exist_ok=True)
    os.makedirs(os.path.join(out, 'shaders', 'd3d11'), exist_ok=True)
    with open(os.path.join(out, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: %s\ndepends:\n  - ixray_core\n' % os.path.basename(out.rstrip('/\\'))[3:])
    shutil.copyfile(os.path.join(HERE, 'gw_gamma', 'lod.ps.hlsl'), os.path.join(out, 'shaders', 'd3d11', 'lod.ps.hlsl'))
    for name in list(SWAP) + list(NEEDLES):
        old = picture(os.path.join(game, 'trees_%s.dds' % name))
        if name in SWAP:
            im = picture(os.path.join(mod, SWAP[name][0] + '.dds'))
            gain, colour = (mean(old) / mean(im)) ** BRIGHT, SWAP[name][1]
            a = np.asarray(clean_edges(im, Image).convert('RGB')).astype(np.float32)
            luma = (a @ np.array((.3, .59, .11), np.float32))[..., None]
            a = (luma + (a - luma) * colour) * gain
        else:
            im, gain = old, 1.05
            a = dull(np.asarray(clean_edges(im, Image).convert('RGB')).astype(np.float32)) * gain
        new = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB')
        new.putalpha(im.getchannel('A'))
        with open(os.path.join(trees, 'trees_%s.dds' % name), 'wb') as f:
            f.write(atlas_dds(new, Image, ImageStat, dxt5=True))
        print('%-14s %s light x%.2f' % (name, new.size, gain), flush=True)
    for name in NO_RELIEF:
        with open(os.path.join(layer56, 'textures', 'trees', 'trees_%s.thm' % name), 'rb') as f:
            data = no_relief(f.read())
        with open(os.path.join(trees, 'trees_%s.thm' % name), 'wb') as f:
            f.write(data)


if __name__ == '__main__':
    main(*sys.argv[1:5])
