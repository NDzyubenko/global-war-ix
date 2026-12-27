# Scripts where GW mixed war edits with other ones: start from IX's copy and bring over only
# GW's functions that touch the war (or that other scripts call, or that GW added).
# Module-level code stays IX's unless GW changed it (then the whole GW copy is kept).
# Writes out/gw_merged/<name>.script and out/gw_merged/report.txt
import re, os, sys, subprocess
exec(open('tools/script_funcdiff.py').read().split('out = []')[0])
ns = {}
src = open('tools/war_classify.py').read()
exec(src.split('res = {')[0], ns)
WAR_WORDS, gw_only_re, alltext, new_literals, missing_calls = ns['WAR_WORDS'], ns['gw_only_re'], ns['alltext'], ns['new_literals'], ns['missing_calls']
LUAJIT = 'D:/Games/ixray-1.6-stcop/build/x64/Engine-Windows/packages/IXRay.LuaJIT.Binaries.win10.0.19041.0-x64.1626960173.0.0-open/bin/luajit.exe'
FN = re.compile(r'(?ms)^(?:local\s+)?function\s+([\w.:]+)\s*\(.*?^end\b')
mixed = [l.split()[0] for l in sys.stdin if l.strip()]
os.makedirs('out/gw_merged', exist_ok=True)
rep = []
for f in mixed:
    mod = f[:-7]
    ixp = os.path.join(IX, f) if os.path.exists(os.path.join(IX, f)) else os.path.join(IXB, f)
    gws = open(os.path.join(GW, f), encoding='latin-1').read()
    ixs = open(ixp, encoding='latin-1').read()
    g, i = funcs(os.path.join(GW, f)), funcs(ixp)
    if g.get('<top>') != i.get('<top>'):
        rep.append(f'{f}: GW (module-level code changed)'); continue
    gw_raw = {m.group(1): m for m in FN.finditer(gws)}
    ix_raw = {m.group(1): m for m in FN.finditer(ixs)}
    keep, added = [], []
    for k, m in gw_raw.items():
        body = m.group(0)
        if k not in ix_raw: added.append(k); continue
        if g.get(k) == i.get(k): continue
        short = k.split('.')[-1].split(':')[-1]
        used = any(x != f and re.search(r'\b' + re.escape(mod) + r'\s*\.\s*' + re.escape(short) + r'\b', t) for x, t in alltext.items())
        if WAR_WORDS.search(body) or gw_only_re.search(body) or used or new_literals(body, ix_raw[k].group(0)): keep.append(k)
    # replace kept functions (from the end so offsets stay valid)
    out = ixs
    for k in sorted(keep, key=lambda k: -ix_raw[k].start()):
        m = ix_raw[k]; out = out[:m.start()] + gw_raw[k].group(0) + out[m.end():]
    # added functions: after the function that precedes them in GW's file
    order = list(gw_raw)
    for k in added:
        prev = None
        for j in range(order.index(k) - 1, -1, -1):
            if order[j] in ix_raw: prev = order[j]; break
        text = gw_raw[k].group(0)
        if prev:
            cur = {m.group(1): m for m in FN.finditer(out)}[prev]
            out = out[:cur.end()] + '\n\n' + text + out[cur.end():]
        else:
            first = FN.search(out)
            pos = first.start() if first else len(out)
            out = out[:pos] + text + '\n\n' + out[pos:]
    miss = missing_calls(out)
    if miss:
        rep.append(f'{f}: GW (IX code calls {miss}, which GW does not have)'); continue
    dst = os.path.join('out/gw_merged', f)
    open(dst, 'w', encoding='latin-1', newline='').write(out)
    r = subprocess.run([LUAJIT, 'tools/chk_lua.lua', dst], capture_output=True, text=True)
    if r.returncode:
        os.remove(dst); rep.append(f'{f}: GW (merge does not parse: {r.stdout.strip()[:120]})')
    else:
        rep.append(f'{f}: merged, GW functions {len(keep)}+{len(added)} added, IX for {sum(1 for k in g if k in i and g[k]!=i[k] and k!="<top>")-len(keep)}')
open('out/gw_merged/report.txt', 'w').write('\n'.join(rep) + '\n')
print('\n'.join(rep))
