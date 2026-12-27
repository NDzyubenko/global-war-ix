import sys; sys.path.insert(0,'.')
from ltx import *
import ltx, re
roots=[r'D:/Games/Global War IX/ixr_addons/20_gw_stcop/configs']
txt=open(roots[0]+'/weapons/weapons.ltx',encoding='cp1251',errors='replace').read()
secs={}; cur=None; par={}
for line in txt.splitlines():
    m=re.match(r'^\[([^\]]+)\]\s*(?::\s*(.*))?',line)
    if m: cur=m.group(1); secs[cur]={}; par[cur]=[p.strip() for p in (m.group(2) or '').split(',') if p.strip()]; continue
    if cur and '=' in line and not line.strip().startswith(';'):
        k,v=line.split('=',1); secs[cur][k.strip()]=v.split(';')[0].strip()
def get(s,k,d=0):
    if s not in secs or d>30: return None
    if k in secs[s]: return secs[s][k]
    for p in par[s]:
        r=get(p,k,d+1)
        if r is not None: return r
    return None
from collections import Counter
c=Counter(); miss=[]
for s in secs:
    cls=get(s,'class'); 
    if not cls or not get(s,'inv_grid_x'): continue
    t=get(s,'icons_texture'); c[t]+=1
    if not t: miss.append(s)
print(c.most_common(10)); print(len(miss), miss[:30])
print('---')
for s in ['wpn_ak74','wpn_svd','wpn_m4','wpn_pm','weapon_probability','default_weapon_params']:
    print(s, get(s,'inv_scale'), get(s,'icons_texture'), get(s,'inv_grid_width'), get(s,'inv_grid_height'), par.get(s))
