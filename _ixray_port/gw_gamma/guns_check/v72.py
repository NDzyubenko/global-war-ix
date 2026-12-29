import sys;sys.path[:0]=['/root/ak','/root/gg/_ixray_port']
import view as V, cfg as C, glob,os,re
from PIL import Image,ImageDraw
import numpy as np
from xr_motions import *
import gen_gw_gamma_allguns as A
from gen_gw_gamma_guns import aim,attach,vec
L=os.environ.get('OUT','/root/ak/72')+'/'
V.TX[:]=[L+'textures/',V.U+'ixr_addons/15_stcop_assets/textures/']+V.TX
class R:
    def __init__(s,layer=L):
        s.L=layer;own={};cur=None
        for l in open(glob.glob(layer+'configs/mod_system*guns.ltx')[0],encoding='cp1251'):
            l=l.strip();m=re.match(r'!\[(.+)\]',l)
            if m: cur=own.setdefault(m[1],{});continue
            if '=' in l and cur is not None: k,v=l.split('=',1);cur[k.strip()]=v.strip()
            elif l.startswith('!') and cur is not None: cur[l[1:]]=None
        s.new=own
        s.H={}
        for p in glob.glob(layer+'meshes/dynamics/weapons/hud_hands_animation/*.omf'):
            f=omf(p)
            for d in f.defs:s.H[d['name'].lower()]=(f,d)
        for p in glob.glob('/root/gsrc/ours/meshes/**/*hand*.omf',recursive=True):
            f=omf(p)
            for d in f.defs:s.H.setdefault(d['name'].lower(),(f,d))
    def sec(s,n,old=False):
        d=dict(C.full(n))
        if not old: d.update(s.new.get(n,{}))
        return {k:v for k,v in d.items() if v is not None}
    def gun(s,vis,old):
        p=(s.L if not old else '/root/gsrc/ours/')+'meshes/'+vis.lower().replace('.ogf','').replace('\\','/')+'.ogf'
        g=ogf(p);C_={t:(o,n) for t,o,n in chunks(g.d)};r=[]
        if 24 in C_:
            o=C_[24][0]+4
            for _ in range(struct.unpack_from('<I',g.d,o-4)[0]): x,o=z(g.d,o);r.append(x)
        elif 19 in C_: r=z(g.d,C_[19][0])[0].split(',')
        M={}
        for x in r:
            q=(s.L if not old else '/root/gsrc/ours/')+'meshes/'+x.lower().replace('\\','/')+'.omf'
            if os.path.isfile(q):
                f=omf(q)
                for d in f.defs:M.setdefault(d['name'].lower(),(f,d))
        return g,M
    def tr(s,sk,f,d,fr,root=False):
        M=motion(f,d['mot']);M=M[min(int(fr),len(M)-1)];X=sk.local.copy()
        for j,b in f.order.items():
            if b in sk.bones:X[sk.bones.index(b)]=M[j]
        if root:X[0]=np.eye(4)
        return pose(sk,X)
    def shot(s,n,key,t=0,a=False,old=False,W=640,H=360,fov=55,sil=False,scope=None,V_=np.eye(4),hands=True):
        d=s.sec(n,old);g,M=s.gun(d['item_visual'],old);p=[x.strip() for x in d['anm_'+key].split(',')]
        h=p[0].lower();h=h if h in s.H else h+'0' if h+'0' in s.H else h+'1'
        sp=float(p[2]) if len(p)>2 and p[2] else 1.
        f,x=s.H[h];gn=p[1].lower() if len(p)>1 and p[1] else 'idle'
        gn=gn if gn in M else ('idle' if 'idle' in M else sorted(M)[0])
        S=V.Shot(W,H,fov);HG=s.tr(V.HANDS,f,x,t*30*x['speed']*sp)
        gf,gx=M[gn];G=s.tr(g,gf,gx,t*30*gx['speed']*sp,True)
        hp=lambda k:vec(d.get(k+'_16x9',d.get(k)))
        X=attach(hp('hands_position'),hp('hands_orientation'))
        if a: X=X@aim(vec(d['aim_hud_offset_pos_16x9']),vec(d['aim_hud_offset_rot_16x9']))
        X=X@V_
        I=attach(vec(d['item_position']),vec(d['item_orientation']))@HG[V.LG]@X
        if hands:
            for m in V.HANDS.m:
                P,N=skin(V.HANDS,m,HG);S.add(m,(np.c_[P,np.ones(len(P))]@X)[:,:3],N@X[:3,:3])
        hide={'wpn_launcher','grenade'}|(set() if sil else {'wpn_silencer'})|(set() if scope else {'wpn_scope'})
        mask=np.array([b in hide for b in g.bones])
        for m in g.m:
            if 'crosshair' in m['tex'] or 'lens' in m['tex'].lower():continue
            fs=m['f'][~mask[m['bi'][m['f'][:,0],0]]]
            if not len(fs):continue
            P,N=skin(g,m,G);S.add(dict(m,f=fs),(np.c_[P,np.ones(len(P))]@I)[:,:3],N@I[:3,:3])
        return Image.fromarray(S.im)
def sheet(rows,out,W=640,H=360):
    im=Image.new('RGB',(W*max(map(len,rows)),H*len(rows)))
    for j,r in enumerate(rows):
        for i,(l,p) in enumerate(r):
            if p is None: continue
            ImageDraw.Draw(p).text((8,6),l,fill=(255,255,0));im.paste(p,(W*i,H*j))
    im.save(out,quality=85)
