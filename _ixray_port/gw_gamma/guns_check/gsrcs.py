import sys;sys.path.insert(0,'/root/gg/_ixray_port')
from gamma_tree import *
G='/home/user/grokitach/stalker_gamma/G.A.M.M.A/'
B="/mnt/user-data/uploads/GAMMA RC3/.Grok's Modpack Installer/G.A.M.M.A/modpack_addons/"
TZ='/root/gsrc/tz/';TX='/root/gd/gs/teivaz_anomaly_gunslinger-main/'
extra=[]
for x in ('AEK/gamedata','Groza/Groza/gamedata','MP5TACO, MP5, MP5SD/gamedata','P90/P90/gamedata','PISTOL PACK SERIES REPLACER/gamedata','PM,PB,PMM, APS/gamedata','SIG550/Sig Replacer/gamedata','TOZ/gamedata'): extra+=[TZ+x,TX+x]
rx=['/root/rx/ak2/AK Reanimation/gamedata','/root/rx/val/ASS_VAL/Main_file/gamedata','/root/rx/sv/SV98 TRG42 Reanimation/gamedata','/root/gd/ak/gamedata','/root/gd/m4/gamedata','/root/gd/sv98/gamedata']
roots=installed(G+'modpack_data/modlist.txt',G+'modpack_addons',['/root/gsrc/lg/',B])
roots+=rx+['/root/gsrc/gm/bas/patch','/root/gsrc/gm/bas/main','/root/gsrc/gm',B+'76- BAS patch 28-12-21 (2nd 76) - Mich/gamedata',B+'76- Boomsticks and Sharpsticks - Mich/gamedata']+extra
import os
seen=[];roots=[r for r in roots if os.path.isdir(r) and not (r in seen or seen.append(r))]
T_=Tree(roots)
def cfg():
    bases=[p for k,p in T_.files.items() if re.match(r'configs\\items\\weapons\\w_[^\\]*\.ltx$',k)]
    bases+= [p for k,p in T_.files.items() if re.match(r'configs\\items\\weapons\\weapon_[^\\]*\.ltx$',k)]
    ov=[p for k,p in T_.files.items() if re.match(r'configs\\mod_system[^\\]*\.ltx$',k)]
    return Settings(bases,ov)
