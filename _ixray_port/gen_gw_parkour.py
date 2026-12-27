# Parkour: takes the hands animation, the camera path and the sounds of "Ledge Climbing | Mantling" by demonized (MIT licence).
#   gen_gw_parkour.py <mod's folder> <gw_ixray_compat> <engine src>
# Writes the camera path as a table for the engine (xrGame/GwParkourData.h), copies the rest into the layer with the licence.
import os, re, shutil, sys
M, D, SRC = sys.argv[1:4]
g = os.path.join(M, 'gamedata')
lua = open(os.path.join(g, 'scripts', 'demonized_ledge_grabbing_animation_data.script'), encoding='utf-8').read()
C = {}
for name in ('locationX', 'locationY', 'locationZ', 'rotation_eulerX', 'rotation_eulerY', 'rotation_eulerZ'):
    body = re.search(name + r'\s*=\s*\{(.*?)\n\t\t\}', lua, re.S).group(1)
    segs = []
    for t, pts in re.findall(r'\[([\d.]+)\]\s*=\s*\{(.*?)\},?\s*(?=\n)', body):
        v = [float(y) for _, y in re.findall(r'set\((-?[\d.e-]+),\s*(-?[\d.e-]+)', pts)]
        assert len(v) == 4, (name, t, pts); segs.append((float(t), v))
    assert len(segs) > 1; C[name] = sorted(segs)
def at(segs, t):
    if t <= segs[0][0]: return segs[0][1][0]
    for (a, v), (b, _) in zip(segs, segs[1:]):
        if t <= b:
            k = (t - a) / (b - a); q = 1 - k
            return q**3*v[0] + 3*q*q*k*v[1] + 3*q*k*k*v[2] + k**3*v[3]
    return segs[-1][1][-1]
rows = [[at(C[n], i / 60) for n in C] for i in range(87)]
with open(os.path.join(SRC, 'xrGame', 'GwParkourData.h'), 'w', encoding='utf-8', newline='\r\n') as f:
    f.write('#pragma once\n// Written by gen_gw_parkour.py. Camera of the climb, 60 frames a second: right, up, forward (m), yaw, pitch, roll (rad).\n'
            '// From "Ledge Climbing | Mantling", Copyright (c) 2023 demonized, MIT licence\nstatic const float GwClimbPath[87][6] = {\n')
    for r in rows: f.write('\t{ ' + ', '.join('%.5ff' % x for x in r) + ' },\n')
    f.write('};\n')
h = os.path.join(D, 'meshes', 'dynamics', 'weapons', 'hud_hands_animation'); os.makedirs(h, exist_ok=True)
shutil.copyfile(os.path.join(g, 'meshes/anomaly_weapons/hud_hands_animation/climbing_in.omf'), os.path.join(h, 'gw_climbing_in.omf'))
s = os.path.join(D, 'sounds', 'gw_parkour'); os.makedirs(s, exist_ok=True)
for kind, src in (('naked', 'Vaulting/Naked'), ('light', 'Vaulting/Light'), ('medium', 'Vaulting/Medium'), ('heavy', 'Vaulting/Heavy'), ('exo', 'Vaulting/Exo'), ('grunt', 'Grunts/naked'), ('grunt_mask', 'Grunts/mask')):
    p = os.path.join(g, 'sounds', 'ledge_grabbing', src)
    if not os.path.isdir(p): print('no', src); continue
    F = sorted(x for x in os.listdir(p) if x.lower().endswith('.ogg'))
    for i, x in enumerate(F): shutil.copyfile(os.path.join(p, x), os.path.join(s, f'{kind}_{i+1}.ogg'))
    print(kind, len(F))
shutil.copyfile(os.path.join(M, 'LICENSE'), os.path.join(D, 'configs', 'gw_parkour_license.txt'))
print('min/max', [('%.3f' % min(c), '%.3f' % max(c)) for c in zip(*rows)])
