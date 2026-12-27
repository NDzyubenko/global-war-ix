# For each GW script that also exists in IX's CoC scripts: which functions differ for real
# (comments, whitespace and a few equivalent idioms ignored). Prints a TSV summary.
import re, os, sys
IX = 'D:/Games/ixray-1.6-stcop/gamedata_coc/scripts'
IXB = 'D:/Games/ixray-1.6-stcop/gamedata/scripts'
GW = 'D:/Games/Global War/gamedata/scripts'
def norm(s):
    s = re.sub(r'--\[(=*)\[.*?\]\1\]', '', s, flags=re.S)
    s = re.sub(r'--[^\n]*', '', s)
    s = re.sub(r'table\.getn\(([\w.\[\]]+)\)', r'#\1', s)
    s = re.sub(r'table\.insert\(([\w.\[\]]+),', r'\1[#\1+1]=(', s)
    s = re.sub(r'string\.len\(([^()]+)\)', r'#\1', s)
    s = re.sub(r'(\w+):len\(\)', r'#\1', s)
    s = re.sub(r'string\.format\(', 'strformat(', s)
    s = re.sub(r'\bthen\s+return\s+end\b', 'then return end', s)
    s = s.replace("'", '"')
    s = re.sub(r',\s*([}\]])', r'\1', s)
    return re.sub(r'[\s;()]+', '', s)
def funcs(p):
    s = open(p, encoding='cp1251', errors='replace').read()
    d = {}
    for m in re.finditer(r'(?ms)^(?:local\s+)?function\s+([\w.:]+)\s*\(.*?^end\b', s):
        d[m.group(1)] = norm(m.group(0))
    rest = re.sub(r'(?ms)^(?:local\s+)?function\s+([\w.:]+)\s*\(.*?^end\b', '', s)
    d['<top>'] = norm(rest)
    return d
out = []
for f in sorted(os.listdir(GW)):
    if not f.endswith('.script'): continue
    o = os.path.join(IX, f)
    if not os.path.exists(o): o = os.path.join(IXB, f)
    if not os.path.exists(o): continue
    g, i = funcs(os.path.join(GW, f)), funcs(o)
    added = [k for k in g if k not in i]
    removed = [k for k in i if k not in g]
    changed = [k for k in g if k in i and g[k] != i[k]]
    out.append((len(added) + len(changed), f, added, removed, changed))
for n, f, a, r, c in sorted(out, key=lambda x: -x[0]):
    print(f"{f}\t+{len(a)}\t-{len(r)}\t~{len(c)}\t{' '.join(c[:12])}\t|+ {' '.join(a[:8])}\t|- {' '.join(r[:8])}")
