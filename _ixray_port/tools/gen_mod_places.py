# Where the modules sit on each gun model -> generated/gw_mod_places.ltx (gen_gw_mods.py adds it to the layer), needs numpy.
# usage: python tools/gen_mod_places.py [sheet folder]
import os, re, sys, glob
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ogf import *
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = 'D:/Games/Global War IX Clean/ixr_addons/'
LAYERS = [A + '25_gw_sights/', A + '20_gw_stcop/', A + '15_stcop_assets/', A + '12_ix_ui/', A + '10_gw_ixray_compat/', A + '05_gw_war/', A + '00_ixray_core/', 'D:/Games/Global War IX Clean/gamedata/']
TEX = [l + 'textures' for l in LAYERS]
OFF = re.compile(r'launch|gren|scope|silenc|laser|line|light|flash|shell|gilza|bull|ammo|mag|sight2|m203|gl$|_gl|vog|patron|clip|wpn_grip')
OWN_GRIP = re.compile(r'wpn_(aug|m4_tac|rpk203)')      # the gun has a foregrip of its own
BEHIND = {'galil': .25, 'rpk': .36, 'mk14': .2, 'val': .15, 'vintorez': .15, 'mr153': .22, 'rpd': .40, 'svu': .27, 'm60': .30, 'ppsh41': .13}                        # least way from the muzzle to the grip, .05 by default

PUMP = {'fort500': 'zatvor', 'spas12': 'pump', 'winchester1300': 'pompa', 'mr153': 'pompa', 'm3super90': 'mod_handguard'}   # the grip hangs on this bone

def find(vis):
    for l in LAYERS:
        p = l + 'meshes/' + vis.replace('\\', '/')
        if os.path.exists(p): return p

def points(V, step=.004):
    out = []; e = np.maximum(np.linalg.norm(V[:,1]-V[:,0],axis=1), np.linalg.norm(V[:,2]-V[:,0],axis=1)); n = np.clip((e/step).astype(int)+1, 1, 60)
    for k in np.unique(n):
        t = V[n == k]
        for i in range(k+1):
            for j in range(k+1-i):
                out.append(t[:,0]+(t[:,1]-t[:,0])*i/k+(t[:,2]-t[:,0])*j/k)
    return np.concatenate(out)

def place(vis):
    p = find(vis)
    if not p: return vis, None, 'no file'
    try: o = Ogf(p)
    except Exception as e: return vis, None, 'read: %r' % e
    o.meshes = [m for m in o.meshes if 'laser' not in m['tex'] and 'lens' not in m['tex']]
    if not o.meshes: return vis, None, 'no meshes'
    flip = 'm3super90_' in vis and vis.endswith('_hud.ogf')          # the only gun made facing back
    names = [b[0].lower() for b in o.bones]
    V = np.concatenate([m['v'][m['i']] for m in o.meshes]); B = np.concatenate([m['b'][m['i'][:,0]] for m in o.meshes]).astype(int)
    off = np.array([bool(OFF.search(n)) for n in names]); sil = np.array(['silenc' in n for n in names]); mag = np.array(['mag' in n and 'm203' not in n for n in names])
    for i, b in enumerate(o.bones):          # parts of a hidden part are hidden with it (the launcher's tube of the SCAR)
        up = o.ix.get(b[1].lower()) if b[1] else None
        while up is not None and not off[i]:
            off[i] = bool(re.search(r'launch|gren', names[up])); up = o.ix.get(o.bones[up][1].lower()) if o.bones[up][1] else None
    ok = B < len(names); V, B = V[ok], B[ok]
    if flip: V = V*np.array([-1, 1, -1])
    body = V[~off[B]]; P = points(body); r = {}
    S_ = V[sil[B]].reshape(-1, 3)
    front = P[P[:,2] > P[:,2].max()-.006]
    if len(S_):
        lo, hi = S_.min(0), S_.max(0); ax, ay, z0 = (lo[0]+hi[0])/2, (lo[1]+hi[1])/2, lo[2]
    else: ax, ay = (front[:,0].min()+front[:,0].max())/2, (front[:,1].min()+front[:,1].max())/2; z0 = None
    near = P[np.hypot(P[:,0]-ax, P[:,1]-ay) < .016]
    tip = near[:,2].max()
    if z0 is None or z0 > tip or z0 < tip-.12: z0 = tip-.045
    t = near[near[:,2] > tip-.03]; ax = (t[:,0].min()+t[:,0].max())/2; ay = (t[:,1].min()+t[:,1].max())/2
    q = near[near[:,2] > max(z0, tip-.06)]; r['m'] = (ax, ay, z0, tip, float(np.percentile(np.hypot(q[:,0]-ax, q[:,1]-ay), 97)))
    # foregrip: the foremost flat 46 mm of the underside behind the muzzle
    c = P[np.abs(P[:,0]-ax) < .012]; mg = V[mag[B]].reshape(-1, 3)
    zs = np.arange(P[:,2].min(), tip, .004); low = np.array([c[(c[:,2] >= z) & (c[:,2] < z+.004)][:,1].min(initial=9) for z in zs])
    mz = mg[:,2].max() if len(mg) else None
    best = None; k = 12
    free = next((v for g, v in BEHIND.items() if 'wpn_'+g in vis), .05)
    for thick, i in [] if OWN_GRIP.search(vis) else [(t, i) for t in (.019, .011) for i in range(len(zs)-k, 0, -1)]:
        w = low[i:i+k]
        if mz is not None and zs[i] < min(mz, tip-.16): continue
        if w.max()-w.min() < .007 and ay-w.min() > thick and w.max() < 8 and tip-zs[i+k-1] > free:
            best = (ax, float(np.median(w)), float(zs[i]+.024)); break
    pump = next((b for g, b in PUMP.items() if 'wpn_'+g in vis and b in names and (B == names.index(b)).sum() > 20), None)
    if pump:
        w = points(V[B == names.index(pump)]); w = w[np.abs(w[:,0]-ax) < .012]; z = w[:,2].max()-.035
        best = (ax, float(np.median([w[(w[:,2] >= t) & (w[:,2] < t+.006)][:,1].min(initial=9) for t in np.arange(z-.02, z+.02, .006)])), float(z))
    r['g'], r['pump'] = best, pump
    r['mags'] = []
    if not re.search(r'p90|bizon|sks|type63|ppsh', vis):
        for i, b in enumerate(o.bones):
            if not mag[i] or 'mag' in b[1].lower() or 'spring' in names[i] or 'fol' in names[i] or 'release' in names[i]: continue
            kin = {i}
            for _ in range(4): kin |= {j for j, c in enumerate(o.bones) if c[1].lower() in {names[q] for q in kin}}
            w = V[np.isin(B, list(kin))].reshape(-1, 3)
            if len(w) < 60: continue
            y0, y1 = w[:,1].min(), w[:,1].max()
            if y1-y0 < .05 or y1-y0 > .35: continue
            top, bot = w[w[:,1] > y1-.25*(y1-y0)], w[w[:,1] < y0+.25*(y1-y0)]
            c1, c0 = (top.min(0)+top.max(0))/2, (bot.min(0)+bot.max(0))/2; d = (c0-c1)/np.linalg.norm(c0-c1)
            r['mags'].append((b[0], *c1, *d))
    main = np.bincount(B[~off[B]]).argmax(); r['bone'] = names[main]
    return vis, r, ''

if __name__ == '__main__':
    text = open(A+'20_gw_stcop/configs/weapons/weapons.ltx', encoding='cp1251', errors='replace').read()
    sec = {}
    for m in re.finditer(r'^\[([\w\-.]+)\][ \t]*:?([^\r\n;]*)(.*?)(?=^\[|\Z)', text, re.S | re.M):
        sec[m[1]] = ([x.strip() for x in m[2].split(',') if x.strip()], dict((k.strip().lower(), v.split(';')[0].strip()) for k, v in re.findall(r'^[ \t]*([\w$]+)[ \t]*=([^\r\n]*)', m[3], re.M)))
    def val(s, k):
        if s not in sec: return None
        if k in sec[s][1]: return sec[s][1][k]
        for p in reversed(sec[s][0]):
            v = val(p, k)
            if v is not None: return v
    guns = re.findall(r'^wpn_(\w+)\s*=', open(A+'30_gw_mods/configs/gw_mods.ltx', encoding='cp1251').read(), re.M) if os.path.exists(A+'30_gw_mods/configs/gw_mods.ltx') else None
    if guns is None:
        for f in glob.glob(A+'30_gw_mods/configs/**/*.ltx', recursive=True):
            t = open(f, encoding='cp1251').read()
            if '[gw_mod_weapons]' in t: guns = re.findall(r'^wpn_(\w+)\s*=', t, re.M)
    vis = {}
    for s in sec:
        b = s
        while b.startswith('wpn_') and b[4:] not in guns and '_' in b[4:]: b = b.rsplit('_', 1)[0]
        if b[4:] not in guns or not val(s, 'hud') or s.endswith('_hud'): continue
        for v in (val(s, 'visual'), val(val(s, 'hud'), 'item_visual')):
            if v: vis.setdefault((v if v.endswith('.ogf') else v+'.ogf').lower(), b)
    print(len(guns), 'guns', len(vis), 'models')
    with ProcessPoolExecutor(6) as p: res = list(p.map(place, vis, chunksize=4))
    out = ['; Generated by _ixray_port\\tools\\gen_mod_places.py: where the modules sit on a gun model', '[gw_mod_places]', '; model = bone, muzzle x, y, start z, tip z, radius, grip x, y, z (none - no place for a grip), bone of the grip if another one']
    bad = []
    for v, r, e in sorted(res):
        if not r: bad.append(v+' '+e); continue
        k = v[:-4].rsplit('\\', 1)[1]
        out.append('%s = %s, %s, %s' % (v[:-4], r['bone'], ', '.join('%.4f' % x for x in r['m']), ', '.join('%.4f' % x for x in r['g']) if r['g'] else 'none') + (', '+r['pump'] if r['g'] and r['pump'] else '') + (', back' if 'm3super90_' in k and k.endswith('_hud') else ''))
        if not r['g']: bad.append(k+' no grip')
    out += ['', '; model = magazine bone, top x, y, z, direction down x, y, z', '[gw_mod_mags]']
    for v, r, e in sorted(res):
        if r and r['mags']: out.append('%s = %s' % (v[:-4], ', '.join('%s, %s' % (m[0], ', '.join('%.4f' % x for x in m[1:])) for m in r['mags'])))
        elif r and vis[v] and not v.split(chr(92))[-1].count('_') > 2: bad.append(v.rsplit(chr(92), 1)[1]+' no mag')
    open(HERE+'/generated/gw_mod_places.ltx', 'w', encoding='cp1251', newline='').write('\r\n'.join(out)+'\r\n')
    print(len(out)-3, 'placed;', len(bad), 'notes:', '; '.join(bad)[:6000])
