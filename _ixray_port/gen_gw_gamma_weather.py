"""Makes the layer 60_gw_weather: nine more weather cycles for the war, with skies from "Weather Expansion for
Atmospherics". The mod's own weather settings do not fit: a third of their skies belong to Atmospherics, and they say
nothing about the sun. So the light, fog and rain are those of our AtmosFear cycles, and only the skies are new:
 - a sky with a painted sun is turned (in the texture) so that this sun stands where the game's light comes from;
 - the small cube of each sky, which lights the shade, is made the way the original ones are.
Nights are ours: gw_gamma\\gw_weather.script uses the new cycles by day only.

  python gen_gw_gamma_weather.py <unpacked mods> <out folder for layers>      needs numpy and Pillow
The skies belong to their authors: do not put the layer into the repository or a release without their permission."""
import io
import math
import os
import re
import shutil
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WEATHERS = os.path.join(HERE, '..', 'gamedata_coc', 'configs', 'environment', 'weathers')
SIZE = 1024

# sky: (azimuth, elevation) of the painted sun in degrees; azimuth from +Z to +X, as the cube is stored
SUN = {
    'vivid_pure/6-00': (187, 5), 'vivid_pure/7-00': (183, 6), 'vivid_pure/8-00': (180, 15), 'vivid_pure/10-00': (181, 18),
    'vivid_pure/12-00': (43, 46), 'vivid_pure/17-00': (180, 38), 'vivid_pure/18-00': (180, 21), 'vivid_pure/19-00': (188, 5),
    'vivid_2/7-00': (177, 7), 'vivid_2/8-00': (180, 19), 'vivid_2/9-00': (180, 54), 'vivid_2/10-00': (179, 35),
    'vivid_2/11-00': (178, 21), 'vivid_2/15-00': (181, 15), 'vivid_2/16-00': (188, 28), 'vivid_2/17-00': (181, 31),
    'vivid_2/18-00': (181, 24), 'vivid_2/19-00': (181, 10),
    # no disc, only the brighter side of the sky
    'vivid_stormy/7-00': (180, 0), 'vivid_stormy/9-00': (170, 0), 'vivid_stormy/18-00': (180, 0), 'vivid_stormy/19-00': (180, 0),
}
RAIN = {6: 'af_cloudy_rain/06-00', 7: 'af_cloudy_rain/07-00', 8: 'af_cloudy_rain/08-00', 13: 'af_cloudy_rain/13-00',
        14: 'af_cloudy_rain/14-00', 15: 'af_cloudy_rain/15-00', 17: 'af_cloudy_rain/17-00'}
CLOUDY = {**RAIN, **{h: 'expedition_rain/%02d-00' % h for h in (9, 10, 11, 12, 16, 18, 19)}}
# cycle: (the cycle that gives light, fog, rain and night, {hour: sky from this hour on})
CYCLES = {
    'gw_clear_1': ('af3_slight_clear_3', {6: 'vivid_pure/6-00', 7: 'vivid_pure/7-00', 8: 'vivid_pure/8-00', 10: 'vivid_pure/10-00',
                                          12: 'vivid_pure/12-00', 15: 'vivid_pure/17-00', 18: 'vivid_pure/18-00', 19: 'vivid_pure/19-00'}),
    'gw_clear_2': ('af3_slight_clear_3', {6: 'vivid_2/7-00', 8: 'vivid_2/8-00', 10: 'vivid_2/10-00', 11: 'vivid_2/11-00',
                                          14: 'vivid_2/16-00', 17: 'vivid_2/17-00', 18: 'vivid_2/19-00'}),
    'gw_partly_1': ('af3_slight_partly_3', {6: 'vivid_pure/7-00', 8: 'vivid_2/8-00', 9: 'vivid_2/9-00', 11: 'vivid_2/15-00',
                                            13: 'vivid_2/18-00', 16: 'vivid_2/17-00', 18: 'vivid_2/19-00'}),
    'gw_cloudy_1': ('af3_slight_cloudy', CLOUDY),
    'gw_cloudy_2': ('af3_slight_cloudy', {6: 'vivid_stormy/7-00', 8: 'vivid_stormy/9-00', 10: 'vivid_2/12-00', 12: 'vivid_2/13-00',
                                          14: 'vivid_2/14-00', 16: 'vivid_stormy/10-00', 18: 'vivid_stormy/18-00', 19: 'vivid_stormy/19-00'}),
    'gw_rain_1': ('af3_slight_rain', {**RAIN, **{h: 'af_cloudy_rain/%02d-00' % h for h in (9, 10, 11, 18)}}),
    'gw_rain_2': ('af3_slight_rain', CLOUDY),
    'gw_storm_1': ('af3_slight_storm', {6: 'expedition_storm/08-00-storm', 9: 'expedition_storm/10-00-storm', 11: 'expedition_storm/12-00-storm',
                                        15: 'expedition_storm/15-00-storm', 16: 'expedition_storm/17-00-storm', 19: 'expedition_storm/19-00-storm'}),
    'gw_storm_2': ('af3_slight_storm', {6: 'expedition_storm/17-00-storm', 8: 'vivid_stormy/11-00', 10: 'vivid_stormy/10-00', 12: 'vivid_stormy/12-00',
                                        14: 'vivid_stormy/14-00', 15: 'vivid_stormy/15-00', 16: 'vivid_stormy/16-00', 17: 'vivid_stormy/17-00',
                                        19: 'expedition_storm/19-00-storm'}),
}
DAY = 6 * 60, 19 * 60 + 59
DUSK = {'20:00:00': .8, '20:30:00': .52, '21:00:00': .43, '21:30:00': .39}  # the brightest sky


def die(text):
    sys.exit('gen_gw_gamma_weather: ' + text)


def cube_dirs(n):
    """the vectors of the six faces' texels, largest component 1"""
    a = (np.arange(n, dtype='f4') + .5) / n * 2 - 1
    u, v = np.meshgrid(a, a)
    o = np.ones_like(u)
    return [np.stack(d, -1) for d in ((o, -v, -u), (-o, -v, u), (u, o, v), (u, -o, -v), (u, -v, o), (-u, -v, -o))]


def read_cube(path):
    with open(path, 'rb') as f:
        b = f.read()
    w, cc = struct.unpack_from('<I', b, 16)[0], b[84:88]
    if b[:4] != b'DDS ' or cc not in (b'DXT1', b'DXT5'):
        die('format of ' + path)
    face, top = (len(b) - 128) // 6, (w // 4) ** 2 * (8 if cc == b'DXT1' else 16)
    head = bytearray(b[:128])
    head[112:116] = bytes(4)
    struct.pack_into('<I', head, 28, 1)
    struct.pack_into('<I', head, 108, 0x1000)
    return [np.asarray(Image.open(io.BytesIO(bytes(head) + b[128 + face * k:128 + face * k + top])).convert('RGB')) for k in range(6)]


def sample(faces, d):
    """bilinear; d are vectors with the largest component 1"""
    n, a = faces[0].shape[0], np.abs(d)
    axis = np.where((a[..., 0] >= a[..., 1]) & (a[..., 0] >= a[..., 2]), 0, np.where(a[..., 1] >= a[..., 2], 1, 2))
    out = np.zeros(d.shape, 'f4')
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    for k, (ax, s, u, v) in enumerate(((0, 1, -z, -y), (0, -1, z, -y), (1, 1, x, z), (1, -1, x, -z), (2, 1, x, -y), (2, -1, -x, -y))):
        m = (axis == ax) & (d[..., ax] * s > 0)
        if not m.any():
            continue
        p, q = (np.clip((t[m] + 1) * n / 2 - .5, 0, n - 1) for t in (u, v))
        i, j = np.minimum(p.astype('i4'), n - 2), np.minimum(q.astype('i4'), n - 2)
        p, q, f = (p - i)[:, None], (q - j)[:, None], faces[k]
        out[m] = (f[j, i] * (1 - p) + f[j, i + 1] * p) * (1 - q) + (f[j + 1, i] * (1 - p) + f[j + 1, i + 1] * p) * q
    return out


def turned(faces, angle, n):
    """The sky turned by `angle` radians, azimuth + angle. The engine stretches the upper half of the world over the
    whole cube (RemapVector in common_functions.hlsli), so the turn is done in the world, not in the cube."""
    out, c, s = [], math.cos(angle), math.sin(angle)
    for k, d in enumerate(cube_dirs(n)):
        if k == 3:  # below the horizon
            out.append(np.broadcast_to(np.concatenate([faces[i][-2:].reshape(-1, 3) for i in (0, 1, 4, 5)]).mean(0), d.shape).astype('f4'))
            continue
        w = d.copy()
        w[..., 1] = (w[..., 1] + 1) / 2
        r = np.stack([w[..., 0] * c - w[..., 2] * s, w[..., 1], w[..., 0] * s + w[..., 2] * c], -1)
        r /= np.abs(r).max(-1, keepdims=True)
        r[..., 1] = r[..., 1] * 2 - 1
        out.append(sample(faces, r))
    return out


def dxt1(img):
    n = img.shape[0]
    b = img.reshape(n // 4, 4, n // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3)
    mean = b.mean(1, keepdims=True)
    d = b - mean
    axis = d[np.arange(len(d)), (d ** 2).sum(-1).argmax(1)]
    for _ in range(3):
        axis = ((d @ axis[:, :, None]) * d).sum(1)
        axis /= np.sqrt((axis ** 2).sum(-1, keepdims=True)) + 1e-6
    t = (d @ axis[:, :, None])[..., 0]
    lo, hi = t.min(1), t.max(1)
    inset = (hi - lo) / 32
    ends = [np.clip(mean[:, 0] + axis * e[:, None], 0, 255) for e in (hi - inset, lo + inset)]
    q = [np.rint(e * np.array([31, 63, 31]) / 255).astype('u4') for e in ends]
    c0, c1 = (x[:, 0] << 11 | x[:, 1] << 5 | x[:, 2] for x in q)
    swap = c0 < c1
    c0, c1 = np.where(swap, c1, c0), np.where(swap, c0, c1)
    p0, p1 = (np.stack([c >> 11, c >> 5 & 63, c & 31], -1) * (255 / np.array([31, 63, 31])) for c in (c0, c1))
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], 1)
    idx = ((b[:, :, None] - pal[:, None]) ** 2).sum(-1).argmin(-1).astype('u4')
    idx[c0 == c1] = 0
    bits = (idx << np.arange(0, 32, 2, dtype='u4')).sum(1).astype('u4')
    return np.rec.fromarrays([c0.astype('<u2'), c1.astype('<u2'), bits.astype('<u4')]).tobytes()


def write_cube(path, faces):
    n = faces[0].shape[0]
    head = b'DDS ' + struct.pack('<7I44x', 124, 0x81007, n, n, n * n // 2, 0, 1) + \
        struct.pack('<2I4s5I', 32, 4, b'DXT1', 0, 0, 0, 0, 0) + struct.pack('<5I', 0x1008, 0xFE00, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(head + b''.join(dxt1(x) for x in faces))


def small(faces):
    """The original small cubes are the sky blurred wide, half as colourful, with less contrast"""
    n, k = 32, faces[0].shape[0] // 32
    tiny = np.concatenate([f.reshape(n, k, n, k, 3).mean((1, 3)).reshape(-1, 3) for f in faces])
    d = np.concatenate([x.reshape(-1, 3) for x in cube_dirs(n)])
    d /= np.sqrt((d ** 2).sum(-1, keepdims=True))
    w = np.maximum(d @ d.T, 0) ** 12
    blur = w @ tiny / w.sum(1, keepdims=True)
    grey = blur @ np.array([.3, .59, .11], 'f4')
    out = (grey[:, None] + (blur - grey[:, None]) * .5) * .55 + .31 * 255
    return list(out.astype('f4').reshape(6, n, n, 3))


def bake(job):
    src, angle, dst = job
    faces = read_cube(src)
    faces = turned(faces, angle, SIZE) if angle or faces[0].shape[0] != SIZE else [f.astype('f4') for f in faces]
    write_cube(dst + '.dds', faces)
    write_cube(dst + '#small.dds', small(faces))


def sections(name):
    """[(time, {key: value})], with the included files, sorted by time"""
    out = {}
    with open(os.path.join(WEATHERS, name + '.ltx'), encoding='cp1251') as f:
        text = f.read()
    for inc in re.findall(r'^\s*#include\s*\(?"([^"]+)\.ltx"', text, re.M):
        out.update(sections(inc))
    for part in re.split(r'^(?=\[)', text, flags=re.M):
        m = re.match(r'\[(\d\d:\d\d:\d\d)\]', part)
        if m:
            out[m[1]] = {k: v.split(';')[0].strip() for k, v in re.findall(r'^\s*(\w+)\s*=[ \t]*(.*)$', part, re.M)}
    return dict(sorted(out.items()))


def without_sunset(s, most=.11):
    """A closed sky has no red sun: the originals light the ground with it at 6:10 and 19:00, brighter than at noon"""
    def grey(key, limit):
        rgb = [float(x) for x in s[key].split(',')]
        level = min(limit, .3 * rgb[0] + .59 * rgb[1] + .11 * rgb[2])
        s[key] = ', '.join('%f' % x for x in [level] * 3 + rgb[3:])
    grey('sun_color', most)
    grey('hemisphere_color', 1)
    if s['sun'].startswith('sun_rise'):
        s['sun'] = 'gradient1'


def write_cycle(path, secs):
    with open(path, 'w', newline='\r\n') as f:
        for time, s in secs.items():
            f.write('[%s]\n' % time + ''.join('        %-32s = %s\n' % kv for kv in s.items()) + '\n')


def main(mods, out):
    root = next((r for r, _, f in os.walk(mods) if os.path.basename(r) == 'vivid_stormy' and f), None) or die('no skies in ' + mods)
    root = os.path.dirname(root)
    layer = os.path.join(out, '60_gw_weather')
    shutil.rmtree(layer, ignore_errors=True)
    tex, cfg, scr = (os.path.join(layer, *p) for p in (('textures', 'sky', 'gw'), ('configs', 'environment', 'weathers'), ('scripts',)))
    for p in (tex, cfg, scr):
        os.makedirs(p)
    with open(os.path.join(layer, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: gw_weather\ndepends:\n  - ixray_core\n')
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'gw_weather.script'), scr)
    jobs = {}
    for cycle, (base, skies) in CYCLES.items():
        secs = sections(base)
        sun = {t: float(s['sun_altitude']) for t, s in secs.items()}
        if len(secs) < 24:
            die('%s has only %d hours' % (base, len(secs)))
        for time, s in secs.items():
            minute = int(time[:2]) * 60 + int(time[3:5])
            if not DAY[0] <= minute <= DAY[1]:
                continue
            hour = max(h for h in skies if h * 60 <= minute)
            sky = skies[hour]
            # the painted sun is turned to where ours is at the first hour of this sky; ours goes on along its way
            altitude = sun['%02d:00:00' % hour if hour > 6 else '07:00:00']
            azimuth, angle = 180 - altitude, 0
            if sky in SUN:
                angle = round((azimuth - SUN[sky][0]) % 360, 1)
            key = sky, angle
            if key not in jobs:
                jobs[key] = '%02d' % len(jobs)
            s['sky_texture'] = 'sky\\gw\\' + jobs[key]
            s['sky_rotation'] = '0.000000'
            if cycle.startswith('gw_storm'):
                s['sky_color'] = '0.600000, 0.610000, 0.630000'  # gw_light.hlsli knows a storm by it and lights the sky up
            if not cycle.startswith(('gw_clear', 'gw_partly')):
                without_sunset(s)
        write_cycle(os.path.join(cfg, cycle + '.ltx'), secs)
    # the days of the original cycles, one file for all kinds of nights
    # after sunset the painted skies stay as bright as by day and then go out at once
    for cycle in ('clear', 'partly'):
        secs = sections('af3_day_' + cycle)
        for time, most in DUSK.items():
            if time in secs:
                secs[time]['sky_color'] = ', '.join('%f' % min(float(x), most) for x in secs[time]['sky_color'].split(','))
        write_cycle(os.path.join(cfg, 'af3_day_%s.ltx' % cycle), secs)
    for cycle, most in (('cloudy', .11), ('foggy', .18), ('rain', .11), ('storm', .11)):
        secs = sections('af3_day_' + cycle)
        for s in secs.values():
            without_sunset(s, most)
        write_cycle(os.path.join(cfg, 'af3_day_%s.ltx' % cycle), secs)
    work = [(os.path.join(root, *sky.split('/')) + '.dds', math.radians(angle), os.path.join(tex, name)) for (sky, angle), name in jobs.items()]
    lost = [w[0] for w in work if not os.path.isfile(w[0])]
    if lost:
        die('no such skies: ' + ', '.join(lost))
    with ProcessPoolExecutor() as pool:
        list(pool.map(bake, work))
    print('60_gw_weather: %d cycles, %d skies' % (len(CYCLES), len(jobs)))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        die('usage: gen_gw_gamma_weather.py <unpacked mods> <out folder>')
    main(*sys.argv[1:])
