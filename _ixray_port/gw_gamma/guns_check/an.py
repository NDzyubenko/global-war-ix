import sys;sys.path[:0]=['/root/ak']
from v72 import *
import re
r=R()
def hp(d,k): return vec(d.get(k+'_16x9',d.get(k)))
def T0(r,d,key,old,fr=None,cache={}):
    """hands lead and gun bones over the motion"""
    p=[x.strip() for x in d['anm_'+key].split(',')];h=p[0].lower();h=h if h in r.H else h+'0' if h+'0' in r.H else h+'1'
    f,x=r.H[h];g,M=r.gun(d['item_visual'],old)
    gn=p[1].lower() if len(p)>1 and p[1] else 'idle';gn=gn if gn in M else ('idle' if 'idle' in M else sorted(M)[0])
    return f,x,g,M[gn],float(p[2]) if len(p)>2 and p[2] else 1.
def ang(A,B): return np.degrees(np.arccos(np.clip((np.trace(A[:3,:3].T@B[:3,:3])-1)/2,-1,1)))
import run72
if __name__=='__main__':
    for s in sorted(r.new):
        if not s.endswith('_hud'): continue
        if any(s.endswith('_'+x+'_hud') for x in '1p78 1pn93-1 1pn93-4 ekp okp kobra ac10632 acog aimpoint eot pn23 pso1m2 pso1m21 wpn_addon_scope wpn_addon_scope_susat barska susat'.split()): continue
        d=r.sec(s)
        if 'anm_shoot' in r.new[s] and r.new[s]['anm_shoot'] is None: print(s,'NO SHOOT');continue
        if 'anm_shoot' not in d: print(s,'no line');continue
        try:
            f,x,g,(gf,gx),sp=T0(r,d,'shoot',False);fi,xi,_,(gi,gix),_=T0(r,d,'idle',False)
            M=motion(f,x['mot']);n=len(M);I=r.tr(V.HANDS,fi,xi,0)
            b=V.HANDS.bones
            E=r.tr(V.HANDS,f,x,n-1);S0=r.tr(V.HANDS,f,x,0)
            GI=r.tr(g,gi,gix,0,True);Gn=len(motion(gf,gx['mot']));GE=r.tr(g,gf,gx,Gn-1,True)
            mx={}
            for t in range(Gn):
                Q=r.tr(g,gf,gx,t,True)
                for i,bn in enumerate(g.bones): mx[bn]=max(mx.get(bn,0),np.linalg.norm(Q[i][3,:3]-GI[i][3,:3]))
            de=max((np.linalg.norm(E[i][3,:3]-I[i][3,:3]),b[i]) for i in range(len(b)));ds=max((np.linalg.norm(S0[i][3,:3]-I[i][3,:3]),b[i]) for i in range(len(b)))
            sec_=n/30/x['speed']/sp;gs=Gn/30/gx['speed']
            print('%-26s hand %.2fs gun %.2fs flags %s %s end-off %.3f %s start %.3f big %s'%(s[4:-4],sec_,gs,x.get('flags'),gx.get('flags'),de[0],de[1],ds[0],{k:round(v,3) for k,v in mx.items() if v>.09}))
        except Exception as e: print(s,repr(e)[:150])
