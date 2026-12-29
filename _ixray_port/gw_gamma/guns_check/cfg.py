import sys;sys.path.insert(0,'/root/gg/_ixray_port')
from gen_gw_gamma_guns import sections
W="/mnt/user-data/uploads/Global War IX/ixr_addons/20_gw_stcop/configs/weapons/weapons.ltx"
own,up,full=sections(W)
if __name__=='__main__':
    for s in sys.argv[1:]:
        print('[%s]:%s'%(s,up[s]))
        for k,v in own[s].items(): print('  ',k,'=',v)
