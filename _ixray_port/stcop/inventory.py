import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from ltx import Ltx
GW = r"D:\Games\Global War IX\gamedata\configs\system.ltx"
ST = r"D:\STCoP Weapon Pack\ixr_addons\ixray-stcop-wp-3.8-cop\configs"
def weapons(l):
    out = {}
    for s in l.order:
        d = l.get(s)
        c = d.get('class', '')
        if c.startswith('WP_') or c in ('G_F1', 'G_RGD5', 'G_FAKE'):
            if s.endswith('_hud'):
                continue
            out[s] = {'class': c, 'ammo': d.get('ammo_class', '').split(',')[0].strip(), 'cost': d.get('cost', ''),
                      'name': d.get('inv_name', ''), 'scope': d.get('scope_status', ''), 'scopes': d.get('scopes', ''),
                      'scope_name': d.get('scope_name', ''), 'parent': ','.join(l.raw[s][0])}
    return out
gw = Ltx(); gw.load(GW)
st = Ltx()
for f in ['weapons\\weapons.ltx']:
    st.load(os.path.join(ST, f))
print(len(gw.order), len(st.order))
gww = weapons(gw); stw = weapons(st)
print('gw weapons', len(gww), 'stcop weapons', len(stw))
json.dump({'gw': gww, 'st': stw}, open('inventory.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
