import sys,ctypes,os;sys.path[:0]=['/root/ak','/root/gl']
from xr import *
from mip import small
from PIL import Image,ImageDraw
C=ctypes.CDLL('/root/ak/r.so')
U="/mnt/user-data/uploads/Global War IX/"
OW=U+"ixr_addons/15_stcop_assets/meshes/dynamics/weapons/";AG="/root/rx/ak2/AK Reanimation/gamedata/";AW=AG+"meshes/anomaly_weapons/"
TX=[U+"ixr_addons/15_stcop_assets/textures/",AG+"textures/",U+"gamedata/textures/"]
_t={}
def tex(n):
    if n in _t: return _t[n]
    r=np.full((4,4,3),110,np.uint8)
    for d in TX:
        a,b=os.path.split(n.replace('\\','/').replace('kali_ak','kali_AK'))
        if os.path.isdir(d+a):
            for f in os.listdir(d+a):
                if f.lower()==b.lower()+'.dds': r=np.array(small(d+a+'/'+f,512)[0].convert('RGB'));break
            else: continue
            break
    _t[n]=np.ascontiguousarray(r);return _t[n]
def P(a,t): return a.ctypes.data_as(ctypes.POINTER(t))
class Shot:
    def __init__(s,W=960,H=540,fov=55): s.W,s.H=W,H;s.f=H/2/np.tan(np.radians(fov)/2);s.z=np.zeros((H,W),np.float32);s.im=np.full((H,W,3),70,np.uint8)
    def add(s,m,P3,N,V=np.eye(4)):
        p=np.c_[P3,np.ones(len(P3))]@V;n=N@V[:3,:3];n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        zz=p[:,2];iz=np.where(zz>0.02,1/np.maximum(zz,.02),-1)
        v=np.c_[s.W/2+p[:,0]*iz*s.f,s.H/2-p[:,1]*iz*s.f,iz].astype(np.float32)
        L=np.array([-.4,.8,-.45]);L/=np.linalg.norm(L);sh=(.45+1.0*np.maximum(0,n@L)+.15*np.maximum(0,-n[:,2])).astype(np.float32)*1.2
        t=tex(m['tex']);f=np.ascontiguousarray(m['f']).astype(np.int32);uv=np.ascontiguousarray(m['uv']).astype(np.float32);v=np.ascontiguousarray(v)
        C.tri(s.W,s.H,P(s.z,ctypes.c_float),P(s.im,ctypes.c_uint8),len(f),P(f,ctypes.c_int),P(v,ctypes.c_float),P(uv,ctypes.c_float),P(sh,ctypes.c_float),P(t,ctypes.c_uint8),t.shape[1],t.shape[0])
HANDS=ogf(U+"gamedata/meshes/dynamics/weapons/wpn_hand/wpn_hand_01.ogf");LG=HANDS.bones.index('lead_gun')
class Rig:
    """gun, its motions, hands motions and the four hud numbers"""
    def __init__(s,gun,gomf,homfs,hp,ho,ip=(0,0,0),io=(0,0,0),hide=()):
        s.g=ogf(gun);s.go=omf(gomf);s.ho=[omf(x) for x in homfs];s.hp=tuple(hp),tuple(ho);s.ip=tuple(ip),tuple(io);s.hide=set(hide)
        s.gm={d['name']:(s.go,d['mot']) for d in s.go.defs};s.hm={d['name']:(o,d['mot']) for o in s.ho for d in o.defs};s.c={}
    def attach(s,pr): (p,r)=pr;r=np.radians(r);M=hpb(*r);M[3,:3]=p;return M
    def mot(s,which,n,sk):
        k=(which,n)
        if k not in s.c:
            o,i=(s.gm if which=='g' else s.hm)[n];M=motion(o,i);L=np.repeat(sk.local[None],len(M),0)
            for j in range(M.shape[1]):
                b=o.order[j]
                if b in sk.bones:L[:,sk.bones.index(b)]=M[:,j]
            if which=='g': L[:,0]=np.eye(4)      # the engine overwrites the root of the gun (attachable_hud_item::anim_play)
            s.c[k]=L
        return s.c[k]
    def at(s,hn,gn,f,aim=None):
        h=s.mot('h',hn,HANDS);g=s.mot('g',gn,s.g);H=pose(HANDS,h[min(f,len(h)-1)]);G=pose(s.g,g[min(f,len(g)-1)])
        X=s.attach(s.hp)
        if aim:
            (p,r)=aim;R=hpb(0,0,0);rx=np.eye(4);  # Rx, then Ry, then Rz on the left side of the row vector product
            X=X@aimm(p,r)
        return H,G,X,s.attach(s.ip)@H[LG]@X
    def draw(s,sh,hn,gn,f,aim=None,V=np.eye(4)):
        H,G,X,I=s.at(hn,gn,f,aim)
        for m in HANDS.m: a,n=skin(HANDS,m,H);sh.add(m,(np.c_[a,np.ones(len(a))]@X)[:,:3],n@X[:3,:3],V)
        for m in s.g.m:
            b=s.g.bones[np.bincount(m['bi'][:,0]).argmax()]
            if b in s.hide or 'crosshair' in m['tex']: continue
            fs=m['f'];mask=np.array([s.g.bones[i] in s.hide for i in range(len(s.g.bones))]);keep=~mask[m['bi'][fs[:,0],0]]
            a,n=skin(s.g,m,G);sh.add(dict(m,f=fs[keep]),(np.c_[a,np.ones(len(a))]@I)[:,:3],n@I[:3,:3],V)
def rot(ax,a):
    c,s=np.cos(a),np.sin(a);M=np.eye(4)
    if ax==0: M[1,1:3]=c,s;M[2,1:3]=-s,c
    if ax==1: M[0,0]=c;M[0,2]=-s;M[2,0]=s;M[2,2]=c
    if ax==2: M[0,:2]=c,s;M[1,:2]=-s,c
    return M
def aimm(p,r):
    M=rot(0,r[0])@rot(1,r[1])@rot(2,r[2]);M[3,:3]=p;return M   # mulA = applied after
OURS=dict(gun=OW+"wpn_ak74/wpn_ak74_hud.ogf",gomf=OW+"wpn_ak74/wpn_ak74_hud_animation.omf",homfs=[OW+"wpn_ak74/wpn_hand_ak74_hud_animation.omf"],hp=(.0048,-.0084,0),ho=(0,0,0),hide=('wpn_launcher','grenade','grenade1','grenade2','launcher_scope','wpn_scope','wpn_silencer','planka'))
GAM=dict(gun=AW+"wpn_ak74/wpn_ak74_hud.ogf",gomf=AW+"hud_animation/wpn_ak_sedulur_hud_animation.omf",homfs=[AW+"hud_hands_animation/wpn_ak_hud_hands_animation.omf"],hp=(-0.000318,0.000213,0.040481),ho=(0.002562,0.001138,0),hide=('wpn_launcher','trigger_gl','grenade','wpn_scope','wpn_silencer'))
def sheet(rows,path,W=640,H=360,fov=55):
    S=Image.new('RGB',(W*max(len(r) for r in rows),H*len(rows)))
    for j,r in enumerate(rows):
        for i,(rig,hn,gn,f,aim,V,lab) in enumerate(r):
            s=Shot(W,H,fov);rig.draw(s,hn,gn,f,aim,np.eye(4) if V is None else V);im=Image.fromarray(s.im);ImageDraw.Draw(im).text((8,6),lab,fill=(255,255,0));S.paste(im,(W*i,H*j))
    S.save(path,quality=88)
