# PDA map: IX's global_rect for every level IX knows (IX makes the labs a 1x1 point, so they no longer
# cover the surface map they sit under); GW's own levels keep GW's rect.
# usage: python ix_map_rects.py <IX game_maps_single.ltx> <GW copy to patch>
import re, sys
def rects(p):
    d, cur = {}, None
    for line in open(p, encoding='cp1251', errors='replace'):
        m = re.match(r'\s*\[([^\]]+)\]', line)
        if m: cur = m.group(1); continue
        m = re.match(r'\s*global_rect\s*=\s*([^;\r\n]+)', line)
        if m and cur: d[cur] = m.group(1).strip()
    return d
ix = rects(sys.argv[1])
out, cur, n = [], None, 0
for line in open(sys.argv[2], encoding='cp1251', errors='replace', newline=''):
    m = re.match(r'\s*\[([^\]]+)\]', line)
    if m: cur = m.group(1)
    elif cur in ix and re.match(r'\s*global_rect\s*=', line):
        nl = '\r\n' if line.endswith('\r\n') else '\n'
        line = 'global_rect = ' + ix[cur] + nl; n += 1
    out.append(line)
open(sys.argv[2], 'w', encoding='cp1251', errors='replace', newline='').write(''.join(out))
print(f'ix_map_rects: {n} levels take IX rect')
