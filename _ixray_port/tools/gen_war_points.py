# misc\war_points.ltx for the faction editor's map: points of every level in shares of the level's map picture.
# usage: python gen_war_points.py <points.txt: "name level x z" lines of autotest_dump_points> <levels folder> <game_maps_single.ltx> <out>
import re, sys
src, levels, maps, out = sys.argv[1:5]
pts = {}
for line in open(src):
    name, lvl, x, z = line.split()
    pts.setdefault(lvl, []).append((name, float(x), float(z)))
text = open(maps, encoding='cp1251', errors='replace').read()
order = re.findall(r'^\s*(\w+)\s*=', re.search(r'\[level_maps_single\](.*?)\n\[', text, re.S).group(1), re.M)
order = [l for l in order if l in pts] + sorted(l for l in pts if l not in order)
res = ['; made by tools/gen_war_points.py', '[levels]'] + order + ['']
for lvl in order:
    ini = open(f'{levels}/{lvl}/level.ltx', encoding='cp1251', errors='replace').read()
    m = re.search(r'\[level_map\](.*?)(\n\[|\Z)', ini, re.S).group(1)
    x1, z1, x2, z2 = map(float, re.search(r'bound_rect\s*=\s*([^;\r\n]+)', m).group(1).split(','))
    tex = re.search(r'texture\s*=\s*(\S+)', m).group(1)
    res += [f'[map_{lvl}]', f'texture = {tex}', f'aspect = {(x2 - x1) / (z2 - z1):.4f}', '', f'[points_{lvl}]']
    for name, x, z in sorted(pts[lvl]):
        u, v = (x - x1) / (x2 - x1), (z2 - z) / (z2 - z1)
        if not (0 <= u <= 1 and 0 <= v <= 1): print('outside', lvl, name, round(u, 2), round(v, 2))
        res.append(f'{name} = {min(max(u, 0), 1):.4f}, {min(max(v, 0), 1):.4f}')
    res.append('')
open(out, 'w', newline='\n').write('\n'.join(res))
print(len(order), 'levels', sum(map(len, pts.values())), 'points')
