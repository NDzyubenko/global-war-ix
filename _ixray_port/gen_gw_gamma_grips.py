#!/usr/bin/env python3
"""Layer 69_gw_grips: the foregrips of "Boomsticks and Sharpsticks" (the ones GAMMA uses) as our grip modules.

    gen_gw_gamma_grips.py <Boomsticks and Sharpsticks/gamedata> <layer 30_gw_mods> <out folder of the layer>

The pack has no separate grips, they are parts of its guns: each one is cut out of a gun and hung by its top on the place our
modules have (point 0, top of the grip a little above it). Places on the guns, the hold of the hand and the numbers of the
modules stay ours. The icons are pictures of the same meshes. The result holds other people's work: not for the repo."""
import os
import shutil
import struct
import sys

import numpy as np
from PIL import Image, ImageChops, ImageFilter

from gen_gw_gamma_ak import child, children, vertices
from xr_motions import chunks, ogf, z

DIR = os.path.join('meshes', 'dynamics', 'weapons')
# module: (gun of the pack, texture of the part, how high its top stands over the place, how far it goes forward)
GRIPS = {
    'grip_vert': ('wpn_fal_sa58_osw', 'wpn_foregrip_kac_vertical_grip', .005, 0),
    'grip_angled': ('wpn_scar_siber_m2_custom', 'wpn_foregrip_all_magpul_afg_fde', .011, .0085),
    'grip_half': ('wpn_scar_siber_m1', 'wpn_foregrip_magpul_rvg_diff', .005, 0),
    'grip_light': ('wpn_ak74u_tac', 'wpn_vertgrip_rk1_diff', .006, 0),
    'grip_thumb': ('wpn_howa20', 'wpn_foregrip_all_bcm_mod_3_diff', .005, 0),
}


def cut(pack, gun, tex, top, ahead):
    path = os.path.join(pack, DIR, gun, gun + '_hud.ogf')
    g = ogf(path)
    (v, f), = [(vertices(c), m['f']) for (t, _, c), m in zip(children(g.d), g.m) if t.lower().endswith('\\' + tex)]
    p = v['P'][np.unique(f)]
    lo, hi = p.min(0), p.max(0)
    v['P'] -= [(lo[0] + hi[0]) / 2, hi[1] - top, (lo[2] + hi[2]) / 2 - ahead]
    v['m'] = 0
    return v, f


def chunk(t, b):
    return struct.pack('<2I', t, len(b)) + b


def mesh(frame, tex, v, f):
    """our module mesh with another part inside; its bounds go to the head"""
    d = open(frame, 'rb').read()
    fmt = struct.unpack_from('<I', children(d)[0][2][3])[0]
    c = child('wpn\\' + tex, 'models\\model', fmt, v, f)
    head = c[8 + 4:8 + 44]
    r = b''
    for t, o, s in chunks(d):
        b = d[o:o + s]
        r += chunk(t, chunk(0, c) if t == 9 else b[:4] + head if t == 1 else b)
    return r


def picture(v, f, img, size=88, up=6):
    """the part from the side, a little turned, lit from above; an icon of 100 px"""
    a, b = np.radians(62), np.radians(-14)
    ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    R = rx @ ry
    p, n = v['P'] @ R.T, v['N'] @ R.T
    used = p[np.unique(f)]
    lo, hi = used.min(0), used.max(0)
    k = size * up / max(hi[0] - lo[0], hi[1] - lo[1])
    w = 100 * up
    s = np.c_[(p[:, 0] - (lo[0] + hi[0]) / 2) * k + w / 2, w / 2 - (p[:, 1] - (lo[1] + hi[1]) / 2) * k]
    out, zb, tex = np.zeros((w, w, 4)), np.full((w, w), np.inf), np.asarray(img.convert('RGB')) / 255.
    L = np.array([-.45, .75, -.5]) / np.linalg.norm([-.45, .75, -.5])
    F = np.array([.8, .1, -.6])
    for t in f:
        q = s[t]
        x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 1, w)
        e1, e2 = q[1] - q[0], q[2] - q[0]
        area = e1[0] * e2[1] - e1[1] * e2[0]
        if x1 <= x0 or y1 <= y0 or abs(area) < 1e-9:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5 - q[0, 0], np.arange(y0, y1) + .5 - q[0, 1])
        b1, b2 = (X * e2[1] - Y * e2[0]) / area, (Y * e1[0] - X * e1[1]) / area
        W = np.stack([1 - b1 - b2, b1, b2], -1)
        depth = W @ p[t, 2]
        ok = (W.min(-1) >= -1e-6) & (depth < zb[y0:y1, x0:x1])
        if not ok.any():
            continue
        W = W[ok]
        N = W @ n[t]
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        N *= np.where(N[:, 2:] > 0, -1, 1)
        uv = (W @ v['uv'][t]) % 1
        c = tex[(uv[:, 1] * tex.shape[0]).astype(int) % tex.shape[0], (uv[:, 0] * tex.shape[1]).astype(int) % tex.shape[1]]
        lit = .35 + 1.5 * np.clip(N @ L, 0, 1) + .5 * np.clip(N @ F, 0, 1)
        shine = .25 * np.clip(N @ (L + [0, 0, -1]) / np.linalg.norm(L + [0, 0, -1]), 0, 1) ** 24
        zb[y0:y1, x0:x1][ok] = depth[ok]
        out[y0:y1, x0:x1][ok] = np.c_[c * lit[:, None] + shine[:, None], np.ones(len(c))]
    rgb = np.clip(out[..., :3], 0, 1) ** .55        # dark plastic has to stay readable on a dark cell
    im = Image.fromarray((np.dstack([rgb, out[..., 3]]) * 255).round().astype('uint8'), 'RGBA').convert('RGBa')
    im = im.resize((100, 100), Image.LANCZOS).convert('RGBA')
    im = Image.composite(im, Image.new('RGBA', im.size), im.getchannel('A').point(lambda a: 255 * (a > 12)))   # no stray colours at the edge
    shadow = Image.new('RGBA', im.size)
    shadow.putalpha(ImageChops.offset(im.getchannel('A'), 2, 3).filter(ImageFilter.GaussianBlur(2)).point(lambda a: a * .6))
    return Image.alpha_composite(shadow, im)


def textures(tex, pack, out):
    src, dst = (os.path.join(b, 'textures', 'wpn') for b in (pack, out))
    os.makedirs(dst, exist_ok=True)
    own = 'gw_' + tex[4:]
    thm, new = open(os.path.join(src, tex + '.thm'), 'rb').read(), b''
    for t, o, s in chunks(thm):
        c = thm[o:o + s]
        if t == 0x0817:
            bump = z(c, 8)[0]
            name = 'gw_' + bump.lower().split('\\')[-1][4:]
            c = c[:8] + ('wpn\\' + name).encode() + b'\0' + c[8 + len(bump) + 1:]
            for x in ('', '#'):
                shutil.copyfile(os.path.join(src, bump.lower().split('\\')[-1] + x + '.dds'), os.path.join(dst, name + x + '.dds'))
        new += chunk(t, c)
    open(os.path.join(dst, own + '.thm'), 'wb').write(new)
    shutil.copyfile(os.path.join(src, tex + '.dds'), os.path.join(dst, own + '.dds'))
    return own


def main(pack, mods, out):
    frame = os.path.join(mods, DIR, 'wpn_addon_world_models', 'atch_tac_grip_2_2.ogf')
    os.makedirs(os.path.join(out, DIR, 'gw_grips'), exist_ok=True)
    icons = Image.open(os.path.join(mods, 'textures', 'ui', 'ui_icon_gw_mods.dds')).convert('RGBA')
    text = ['; Generated by _ixray_port\\gen_gw_gamma_grips.py']
    names = [l.split(']')[0][1:] for l in open(os.path.join(mods, 'configs', 'gw_weapon_mods.ltx'), encoding='cp1251') if l.startswith('[gw_mod_') and 'identity' in l]
    for mod, (gun, tex, top, ahead) in GRIPS.items():
        v, f = cut(pack, gun, tex, top, ahead)
        own = textures(tex, pack, out)
        open(os.path.join(out, DIR, 'gw_grips', mod + '.ogf'), 'wb').write(mesh(frame, own, v, f))
        i = names.index('gw_mod_' + mod)
        icons.paste(picture(v, f, Image.open(os.path.join(out, 'textures', 'wpn', own + '.dds'))), (i % 10 * 100, i // 10 * 100))
        way = 'dynamics\\weapons\\gw_grips\\' + mod
        text += ['', '![gw_mod_%s]' % mod, 'visual = %s.ogf' % way, 'gw_mod_visual = ' + way, 'gw_mod_visual_scale = 1']
        p = v['P'][np.unique(f)]
        print('%-12s %5d triangles  %s .. %s' % (mod, len(f), p.min(0).round(3), p.max(0).round(3)))
    os.makedirs(os.path.join(out, 'textures', 'ui'), exist_ok=True)
    icons.save(os.path.join(out, 'textures', 'ui', 'ui_icon_gw_mods.dds'), pixel_format='DXT5')
    os.makedirs(os.path.join(out, 'configs'), exist_ok=True)
    open(os.path.join(out, 'configs', 'mod_system_gw_grips.ltx'), 'w', encoding='cp1251', newline='\r\n').write('\n'.join(text) + '\n')
    open(os.path.join(out, 'addon.init'), 'w', newline='\n').write('name: gw_grips\ndepends:\n  - ixray_core\n')


if __name__ == '__main__':
    main(*sys.argv[1:4])
