# GW configs that also exist in IX (gamedata_coc over gamedata): which ones differ in content
# (sections, keys, values, includes), ignoring comments, spacing and order. -> TSV
import os, re, sys
GW = 'D:/Games/Global War/gamedata/configs'
IXC = 'D:/Games/ixray-1.6-stcop/gamedata_coc/configs'
IXB = 'D:/Games/ixray-1.6-stcop/gamedata/configs'
def parse(p):
    d = {}; inc = []; cur = None
    for line in open(p, encoding='cp1251', errors='replace'):
        line = line.split(';')[0].strip()
        if not line: continue
        if line.startswith('#include'): inc.append(re.sub(r'\s+', '', line).lower()); continue
        m = re.match(r'^!?\[([^\]]+)\]\s*(?::\s*(.*))?$', line)
        if m:
            cur = m.group(1).strip().lower(); d.setdefault(cur, {'__parent': re.sub(r'\s+', '', (m.group(2) or '').lower())}); continue
        if cur is None: continue
        k, _, v = line.partition('=')
        d[cur][k.strip().lower()] = re.sub(r'\s+', '', v).lower()
    return d, sorted(inc)
same = []; diff = []
for root, _, fs in os.walk(GW):
    for f in fs:
        if not f.endswith('.ltx'): continue
        rel = os.path.relpath(os.path.join(root, f), GW)
        o = os.path.join(IXC, rel)
        if not os.path.exists(o): o = os.path.join(IXB, rel)
        if not os.path.exists(o): continue
        g, i = parse(os.path.join(root, f)), parse(o)
        if g == i: same.append(rel); continue
        gs, ist = g[0], i[0]
        addsec = [s for s in gs if s not in ist]; delsec = [s for s in ist if s not in gs]
        chg = [s for s in gs if s in ist and gs[s] != ist[s]]
        diff.append((rel, len(addsec), len(delsec), len(chg), ' '.join(chg[:6]), g[1] != i[1]))
print('same', len(same), 'diff', len(diff), file=sys.stderr)
with open(sys.argv[1], 'w') as fo:
    for r in sorted(same): fo.write(r + '\n')
for r in sorted(diff, key=lambda x: -(x[1] + x[3])):
    print('\t'.join(map(str, r)))
