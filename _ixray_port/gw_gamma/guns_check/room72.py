# After gen_gw_gamma_allguns: room72.py is a part of the build (distance to the eye, fire points, kick, glass); the rest are checks. Paths are of the build machine.
"""After run72: room between the eye and the gun, the point the bullets leave from, the most backward kick."""
import sys,os,re,glob,json
sys.path[:0]=['/root/ak','/root/gg/_ixray_port']
from near import *
import fire as F
from an2 import SFX
from multiprocessing import Pool
NEAR=.05
def cfgkeys(d,x): return d[x]
def shots(d,aim):
    c=['shoot_aim','shoot'] if aim else ['shoot']
    return next((k for k in c if 'anm_'+k in d),None) or next((k for k in ('shots',) if 'anm_'+k in d),None)
class Look:
    """gun points in item space at some moments: then a push of the gun is only a sum"""
    def __init__(o,s,aim,sc):
        d=r.sec(s);o.s=s;o.L=[]
        ks=[('idle_aim' if aim else 'idle',(0,)),('idle_aim_moving' if aim else 'idle_moving',(0,.3))]
        k=shots(d,aim)
        if k:ks.append((k,(.02,.05,.09)))
        for key,T in ks:
            if 'anm_'+key not in d: continue
            for t in T:
                try:g,G,I=mats(s,key,0,aim,t)
                except IndexError: continue
                hide={'wpn_launcher','grenade','wpn_silencer'}|(set() if sc else {'wpn_scope'})
                mask=np.array([b in hide for b in g.bones])
                for m in g.m:
                    if 'lens' in m['tex'].lower() or 'crosshair' in m['tex']: continue
                    f=m['f'][~mask[m['bi'][m['f'][:,0],0]]]
                    if not len(f): continue
                    P,_=skin(g,m,G);P=(np.c_[P,np.ones(len(P))]@I)[:,:3]
                    c=np.concatenate([P[f].mean(1),P[np.unique(f)]]);o.L.append(c[(c[:,2]>-.12)&(c[:,2]<.3)&(np.abs(c[:,1])<.2)&(np.abs(c[:,0])<.3)])
        o.P=np.concatenate(o.L) if o.L else np.zeros((0,3))
    def near(o,dz):
        c=o.P+[0,0,dz];ty=np.tan(np.radians(25));k=(c[:,2]>0)&(np.abs(c[:,1])<c[:,2]*ty*1.02)&(np.abs(c[:,0])<c[:,2]*ty*1.8)
        return float(c[k][:,2].min()) if k.any() else .3
def push(l,want,most):
    a=l.near(0)
    if a>=want: return 0.,a,a
    best=(0.,a)
    for dz in np.arange(.004,most+.001,.004):
        n=l.near(dz)
        if n>=want: return float(dz),a,n
        if n>best[1]+.002: best=(float(dz),n)
    return best[0],a,best[1]
def one(s):
    try:
        d=r.sec(s);sc=any(s.endswith('_'+x+'_hud') for x in SFX);x={}
        h=push(Look(s,0,sc),.10,.09);a=push(Look(s,1,sc),.09,.08)
        p,o=vec(d['aim_hud_offset_pos_16x9']),vec(d['aim_hud_offset_rot_16x9'])
        hp0,ho=hp(d,'hands_position'),hp(d,'hands_orientation')
        X=attach(hp0,ho)@aim(p,o);X[3,2]+=a[0]
        hp1=np.array(hp0,float);hp1[2]+=h[0]
        if h[0] or a[0]:
            q,rr=A.aim_numbers(np.linalg.inv(attach(hp1,ho))@X)
            assert np.abs(attach(hp1,ho)@aim(q,rr)-X).max()<2e-4,'aim'
            for e in ('','_16x9'):
                x['hands_position'+e]=A.txt(hp1);x['aim_hud_offset_pos'+e]=A.txt(q);x['aim_hud_offset_rot'+e]=A.txt(rr)
                if 'gl_hud_offset_pos_16x9' in d:
                    Y=attach(hp0,ho)@aim(vec(d['gl_hud_offset_pos_16x9']),vec(d['gl_hud_offset_rot_16x9']));Y[3,2]+=a[0]
                    q2,r2=A.aim_numbers(np.linalg.inv(attach(hp1,ho))@Y);x['gl_hud_offset_pos'+e]=A.txt(q2);x['gl_hud_offset_rot'+e]=A.txt(r2)
        fp=None
        if 'rpg' not in s:
            now,tip,df=F.fire(s,0)
            if not -.03<df[2]<.06 or abs(df[0])>.012 or abs(df[1])>.03:
                t=[tip[0],tip[1],tip[2]+.005];g,_=r.gun(d['item_visual'],False);fp=df.round(3).tolist()
                x['fire_bone']=x['fire_bone2']=g.bones[0];x['fire_point']=x['fire_point2']=A.txt(t)
        return s,x,h,a,fp,None
    except Exception as e:
        import traceback;return s,{},(0,0,0),(0,0,0),None,repr(e)[:90]+str(traceback.extract_tb(e.__traceback__)[-1][1])
if __name__=='__main__':
    OUT=os.environ.get('OUT','/root/ak/72')
    S=[s for s in sorted(r.new) if s.endswith('_hud')]
    with Pool(4) as P: R=P.map(one,S,4)
    kick={};U=dict((a.strip(),b.strip()) for l in open('/mnt/user-data/uploads/Global War IX/ixr_addons/10_gw_ixray_compat/configs/gw_recoil.ltx',encoding='cp1251') if l.startswith('wpn_') and '=' in l for a,b in [l.split('=',1)])
    def key(s):
        if s in U:return s
        s=C.full(s).get('parent_section',s)
        while s and s not in U: s=s.rpartition('_')[0]
        return s
    byhud={}
    for w in C.own:
        h=C.full(w).get('hud') if not w.endswith('_hud') else None
        if h: byhud.setdefault(h,[]).append(w)
    for s,x,h,a,fp,e in R:
        print('%-34s hip %.3f>%.3f (+%.3f) aim %.3f>%.3f (+%.3f) fire %s %s'%(s[4:-4],h[1],h[2],h[0],a[1],a[2],a[0],fp or '',e or ''))
        if not e:
            for w in byhud.get(s,[]):
                k=key(w)
                if k: kick[k]=min(kick.get(k,9),max(.006,(a[2]-NEAR)*.85))
    p=glob.glob(OUT+'/configs/mod_system*guns.ltx')[0];T=open(p,encoding='cp1251',newline='').read().split('\r\n')
    new={s:x for s,x,*_ in R};cur=None;out=[]
    def flush():
        for k,v in left.items(): out.append('%s = %s'%(k,v))
    left={}
    for l in T:
        m=re.match(r'!\[(.+)\]',l)
        if m or not l.strip(): flush();left={}
        if m: left=dict(new.get(m[1],{}))
        k=l.split('=')[0].strip()
        if k in left and '=' in l: l='%s = %s'%(k,left.pop(k))
        out.append(l)
    flush()
    if '![gw_recoil_weapons]' in out: out=out[:out.index('![gw_recoil_weapons]')]
    if 1:
        out+=['![gw_recoil_weapons]']
        for k,v in sorted(kick.items()):
            p_=[y.strip() for y in U[k].split(',')];print('kick',k,p_[4],'> %.3f'%v);p_[4]='%.3f'%v;out.append('%s = %s'%(k,', '.join(p_)))
    # the glass stays as big on the screen as it was: the eye may stand farther now
    from lens import lens
    if '![gw_scopes]' in out: i=out.index('![gw_scopes]');out=out[:i]+out[next((j for j in range(i+1,len(out)) if out[j].startswith('![')),len(out)):]
    out+=['![gw_scopes]'];GS="/mnt/user-data/uploads/Global War IX/ixr_addons/10_gw_ixray_compat/configs/gw_scopes.ltx"
    open(p,'w',encoding='cp1251',newline='').write('\r\n'.join(out)+'\r\n');r.__init__()
    for l in open(GS,encoding='cp1251'):
        m=re.match(r'(wpn_\w[\w-]*)\s*=\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)',l)
        if not m or m[1] not in r.new: continue
        f=float(m[3]);o,n=[[b for b in lens(m[1],k,f) if np.hypot(*b[4])<.03] for k in (1,0)]
        if not o or not n: print('scope',m[1],'?');continue
        a_,b_=max(b[1] for b in o),max(b[1] for b in n);nf=2*np.degrees(np.arctan(np.tan(np.radians(f/2))*b_/a_))
        if abs(b_/a_-1)>.01: out.append('%s = %s, %.2f, %s'%(m[1],m[2],nf,m[4]));print('scope',m[1],f,'> %.2f'%nf,'glass %.3f > %.3f'%(a_,b_))
    open(p,'w',encoding='cp1251',newline='').write('\r\n'.join(out)+'\r\n')
