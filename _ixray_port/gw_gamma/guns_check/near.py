from an import *
def mats(s,key,old,a,t=0):
    d=r.sec(s,old);f,x,g,(gf,gx),sp=T0(r,d,key,old)
    HG=r.tr(V.HANDS,f,x,t*30*x['speed']);G=r.tr(g,gf,gx,t*30*gx['speed'],True)
    X=attach(hp(d,'hands_position'),hp(d,'hands_orientation'))
    if a: X=X@aim(vec(d['aim_hud_offset_pos_16x9']),vec(d['aim_hud_offset_rot_16x9']))
    return g,G,attach(vec(d['item_position']),vec(d['item_orientation']))@HG[V.LG]@X
def near(s,key,old,a,scope,fov=50,t=0):
    g,G,I=mats(s,key,old,a,t);hide={'wpn_launcher','grenade','wpn_silencer'}|(set() if scope else {'wpn_scope'})
    mask=np.array([b in hide for b in g.bones]);best=(9,'')
    ty=np.tan(np.radians(fov/2))
    for m in g.m:
        if 'lens' in m['tex'].lower() or 'crosshair' in m['tex']: continue
        P,_=skin(g,m,G);P=(np.c_[P,np.ones(len(P))]@I)[:,:3]
        f=m['f'][~mask[m['bi'][m['f'][:,0],0]]]
        if not len(f): continue
        c=np.concatenate([P[f].mean(1),P[np.unique(f)]]);ok=(c[:,2]>0)&(np.abs(c[:,1])<c[:,2]*ty*1.02)&(np.abs(c[:,0])<c[:,2]*ty*1.8)
        if ok.any():
            z_=c[ok][:,2].min()
            if z_<best[0]: best=(z_,m['tex'][-22:])
    return best
if __name__=='__main__':
    for s in sorted(r.new):
        if not s.endswith('_hud') or 'nimble_' in s: continue
        sc=not s[:-4] in ('wpn_'+x for x in ()) and any('_'+x+'_hud' in s for x in '1p78 1pn93-1 1pn93-4 ekp okp kobra ac10632 acog aimpoint eot pn23 pso1m2 pso1m21 wpn_addon_scope wpn_addon_scope_susat barska susat po4x34'.split())
        o=[]
        for k,a in (('idle',0),('idle_aim',1)):
            for old in (1,0):
                try:o.append(near(s,k,old,a,sc))
                except Exception as e:o.append((-1,repr(e)[:30]))
        flag=('HIP ' if o[1][0]<o[0][0]-.02 and o[1][0]<.1 else '')+('AIM' if o[3][0]<o[2][0]-.015 and o[3][0]<.12 else '')
        print('%-34s hip %.3f>%.3f aim %.3f>%.3f %s %s'%(s[4:-4],o[0][0],o[1][0],o[2][0],o[3][0],flag,(o[1][1],o[3][1]) if flag else ''))
