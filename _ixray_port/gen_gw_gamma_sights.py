# Layer 64_gw_optics: sharper textures for the sights we already have, from "Sights and Optics Retexture" by Meowie
# (one of GAMMA's downloads). Only textures whose layout is the same as ours are taken; models, marks and glass stay.
# The mod is other people's work and is NOT in the repository.
# usage: python gen_gw_gamma_sights.py <unpacked mod> <layer 15_stcop_assets of the game> <out dir with layers>
# needs: pillow, numpy, etcpak
import os, shutil, struct, sys
from multiprocessing import Pool

import etcpak
import numpy as np
from PIL import Image

# ours: theirs. Checked by eye and by the outlines of the parts
SAME = {
    'wpn_addon_scope_1pn93_1': 'wpn_scope_1pn93x1',
    'wpn_addon_scope_1pn93_4': 'wpn_scope_1pn93x4',
    'wpn_addon_scope_acog_mount': 'acogmount',
    'wpn_addon_scope_aimpoint': 'wpn_scope_aimpoint',
    'wpn_addon_scope_barska': 'wpn_addon_scope_barska',
    'wpn_addon_scope_docter_sight': 'wpn_docter',
    'wpn_addon_scope_eotech_553': 'wpn_scope_all_eotech_553',
    'wpn_addon_scope_kobra_ekp-8-02': 'wpn_addon_scope_kobra_ekp-8-02',
    'wpn_addon_scope_march': 'wpn_scope_march_diff',
    'wpn_addon_scope_okp7': 'wpn_addon_scope_okp7',
    'wpn_addon_scope_pn23': 'wpn_scope_pn23',
    'wpn_addon_scope_pso_1m2_1': 'wpn_new_scope_dovetail_belomo_pso_1m2',
}
NO_RELIEF = ('wpn_addon_scope_docter_sight',) # the game has no thm for it
GLOSS = 1.75    # their gloss is painted for another light, about half of ours
GAIN_MOST = 1.8 # the same for colour: brought to the brightness of ours, but not more than this

BC3, BC7 = 77, 98 # DXGI numbers


def load(path):
    return Image.open(path).convert('RGBA')


def save(im, path, kind):
    data, levels = b'', 0
    w, h = im.size
    while True:
        side = im.resize((max(4, w), max(4, h)), Image.BOX) if levels else im
        raw = side.tobytes()
        data += etcpak.compress_bc3(raw, *side.size) if kind == BC3 else etcpak.compress_bc7(raw, *side.size)
        levels += 1
        if w == h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
    head = b'DDS ' + struct.pack('<7I44x', 124, 0xA1007, im.size[1], im.size[0], im.size[0] * im.size[1], 0, levels)
    if kind == BC3:
        head += struct.pack('<2I4s5I', 32, 4, b'DXT5', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0)
    else:
        head += struct.pack('<2I4s5I', 32, 4, b'DX10', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0)
        head += struct.pack('<5I', kind, 3, 0, 1, 0)
    with open(path, 'wb') as f:
        f.write(head + data)


def scaled(im, gains):
    # one table per channel: no floats for a whole 2048 picture
    return im.point([min(255, int(v * g + 0.5)) for g in gains for v in range(256)])


def grey(im):
    return np.asarray(im.convert('RGB').resize((256, 256), Image.BOX), np.float32).mean()


def one(ours, name, theirs, stcop, tex):
    im = load(theirs[name + '.dds'])
    gain = min(GAIN_MOST, max(1.0, 0.95 * grey(load(os.path.join(stcop, 'textures', 'wpn', ours + '.dds'))) / max(grey(im), 1.0)))
    save(scaled(im, (gain, gain, gain, 1)), os.path.join(tex, ours + '.dds'), BC7)
    bump = theirs.get(name + '_bump.dds')
    if bump:
        # red is gloss, the rest is the normal
        save(scaled(load(bump), (GLOSS, 1, 1, 1)), os.path.join(tex, ours + '_bump.dds'), BC3)
        shutil.copy(theirs[name + '_bump#.dds'], os.path.join(tex, ours + '_bump#.dds'))
    if not os.path.exists(os.path.join(stcop, 'textures', 'wpn', ours + '.thm')) and ours in NO_RELIEF:
        # the name of the relief in a thm: the last string of chunk 0x817
        thm = open(theirs[name + '.thm'], 'rb').read()
        at = thm.index(b'\x17\x08\0\0')
        body = thm[at + 8:at + 16] + b'wpn\\' + ours.encode() + b'_bump\0'
        with open(os.path.join(tex, ours + '.thm'), 'wb') as f:
            f.write(thm[:at + 4] + struct.pack('<I', len(body)) + body)
    return '%-32s %s x%.2f%s' % (ours, im.size, gain, '' if bump else ', relief stays')


def main(mod, stcop, out):
    theirs = {}
    for d, _, files in os.walk(mod):
        for f in files:
            theirs[f.lower()] = os.path.join(d, f)
    layer = os.path.join(out, '64_gw_optics')
    tex = os.path.join(layer, 'textures', 'wpn')
    shutil.rmtree(layer, ignore_errors=True)
    os.makedirs(tex)
    with open(os.path.join(layer, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: gw_optics\ndepends:\n  - ixray_core\n')
    with Pool(4) as pool: # packing one picture takes seconds
        for line in pool.starmap(one, [(ours, name, theirs, stcop, tex) for ours, name in SAME.items()]):
            print(line)


if __name__ == '__main__':
    main(*sys.argv[1:4])
