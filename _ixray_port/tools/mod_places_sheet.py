# picture of the guns with modules on: python tools/mod_places_sheet.py out.png _hud|"" gun gun ... (no guns: all of gw_mods table)
import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_mod_places import *
from PIL import ImageDraw
D = 'D:/Games/Global War/gamedata/meshes/dynamics/weapons/wpn_addon_world_models/'
ROOTS = TEX + ['D:/Games/Global War/gamedata/textures']
MZ, GR = 'atch_ak_dtk_2', 'atch_tac_grip_2_5'
W, H = 460, 200
def one(v):
    P = PL[v]; o = Ogf(find(v+'.ogf')); names = [b[0].lower() for b in o.bones]
    skip = {n for n in names if OFF.search(n) and 'mag' not in n}
    V, N, U, T = o.tris(skip); sets = [(V, N, U, T, [m['tex'] for m in o.meshes])]
    ax, ay, z0, tip, rad = map(float, P[1:6])
    d = Ogf(D+MZ+'.ogf'); V2, N2, U2, T2 = d.tris(); L = V2[...,2].max(); r = np.abs(V2[...,0]).max(); k = max(1, (rad+.0015)/r)
    st = max(z0, tip-L+.012); sets.append((V2*[k,k,1]+[ax,ay,st], N2, U2, T2, [m['tex'] for m in d.meshes]))
    if P[6] != 'none':
        d = Ogf(D+GR+'.ogf'); V2, N2, U2, T2 = d.tris(); sets.append((V2+[float(P[6]),float(P[7]),float(P[8])], N2, U2, T2, [m['tex'] for m in d.meshes]))
    lo = np.array([-1, ay-.21, tip-.66]); hi = np.array([1, ay+.09, tip+.07])
    im, k, _ = draw(sets, (W, H), 'side', box=(lo, hi), roots=ROOTS); ImageDraw.Draw(im).text((3, 3), v.rsplit('\\', 1)[1], fill=(0, 0, 0)); return im
PL = {}
for l in open(HERE+'/generated/gw_mod_places.ltx', encoding='cp1251'):
    if l.startswith('[gw_mod_mags]'): break
    m = re.match(r'(\S+) = (.+)', l)
    if m: PL[m[1]] = [x.strip() for x in m[2].split(',')]
if __name__ == '__main__':
    suf, guns = sys.argv[2], sys.argv[3:]
    if not guns:
        t = open(A+'30_gw_mods/configs/gw_mods.ltx', encoding='cp1251').read() if os.path.exists(A+'30_gw_mods/configs/gw_mods.ltx') else ''.join(open(f, encoding='cp1251').read() for f in glob.glob(A+'30_gw_mods/configs/**/*.ltx', recursive=True))
        guns = [a for a, b in re.findall(r'^wpn_(\w+)\s*=([^\r\n]*)', t, re.M) if 'muzzle' in b or 'grip' in b]
    vs = [v for g in guns for v in PL if v.endswith('\\wpn_'+g+suf)]
    with ProcessPoolExecutor(6) as p: r = list(p.map(one, vs))
    c = 4; w = Image.new('RGB', (W*c, H*((len(r)+c-1)//c)))
    for i, im in enumerate(r): w.paste(im, (i%c*W, i//c*H))
    w.save(sys.argv[1]); print(len(r))
