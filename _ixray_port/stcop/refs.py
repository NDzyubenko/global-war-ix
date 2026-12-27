import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ltx import Ltx
GD = r"D:\Games\Global War IX\gamedata"
gw = Ltx(); gw.load(GD + r"\configs\system.ltx")
wdir = (GD + r"\configs\weapons").lower()
wsecs = {s for s in gw.order if gw.origin[s].lower().startswith(wdir)}
print('sections in weapons dir', len(wsecs))
tok = re.compile(r'[A-Za-z0-9_.\-@]+')
refs = {}
for root, _, files in os.walk(GD):
    if root.lower().startswith(wdir):
        continue
    for f in files:
        if not f.lower().endswith(('.ltx', '.xml', '.script')):
            continue
        p = os.path.join(root, f)
        try:
            t = open(p, 'rb').read().decode('cp1251', 'replace')
        except Exception:
            continue
        for m in set(tok.findall(t)):
            if m in wsecs:
                refs.setdefault(m, []).append(os.path.relpath(p, GD))
json.dump({'wsecs': sorted(wsecs), 'refs': refs}, open('gw_refs.json', 'w'), indent=0)
from collections import Counter
c = Counter()
for s, fl in refs.items():
    for f in fl:
        c[f] += 1
print('referenced', len(refs))
for f, n in c.most_common(60):
    print(n, f)
