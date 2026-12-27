import struct, os, glob, math, numpy as np
from PIL import Image
def chunks(d,o=0,e=None):
    e=len(d) if e is None else e; r=[]
    while o+8<=e:
        t,s=struct.unpack_from('<II',d,o); r.append((t&0x7fffffff,o+8,s)); o+=8+s
    return r
def cstr(d,o):
    e=d.index(b'\0',o); return d[o:e].decode('cp1251'),e+1
def rot(r):   # xray setXYZi
    x,y,z=r; 
    # setHPB(-y,-x,-z) row matrix
    h,p,b=-y,-x,-z
    sh,ch,sp,cp,sb,cb=math.sin(h),math.cos(h),math.sin(p),math.cos(p),math.sin(b),math.cos(b)
    cc=ch*cb; cs=ch*sb; sc=sh*cb; ss=sh*sb
    return np.array([[cc-sp*ss, -cp*sb, sp*cs+sc],[sp*sc+cs, cp*cb, ss-sp*cc],[-cp*sh, sp, cp*ch]])
class Ogf:
    def __init__(s,path):
        d=open(path,'rb').read(); s.path=path; s.meshes=[]; s.bones=[]; C=chunks(d)
        for t,o,n in C:
            if t==13:
                cnt,=struct.unpack_from('<I',d,o); o+=4
                for _ in range(cnt):
                    nm,o=cstr(d,o); par,o=cstr(d,o); o+=60; s.bones.append([nm,par,None,None])
        for t,o,n in C:
            if t==16:
                for i in range(len(s.bones)):
                    ver,=struct.unpack_from('<I',d,o); o+=4
                    mat,o=cstr(d,o)
                    o+=112             # shape
                    o+=0
                    # joint ik data
                    typ,=struct.unpack_from('<I',d,o); o+=4
                    o+=3*16            # limits: vec2 + spring + damping
                    o+=8               # spring, damping
                    o+=4+4+4           # ik_flags, break_force, break_torque
                    if ver>0: o+=4     # friction
                    r=struct.unpack_from('<3f',d,o); p=struct.unpack_from('<3f',d,o+12); o+=24
                    o+=4+12            # mass, center
                    s.bones[i][2]=(rot(r),np.array(p))
        ix={b[0].lower():i for i,b in enumerate(s.bones)}
        def bind(i):
            b=s.bones[i]
            if b[3] is None:
                R,p=b[2]
                if b[1]:
                    PR,Pp=bind(ix[b[1].lower()]); b[3]=(R@PR, p@PR+Pp)
                else: b[3]=(R,p)
            return b[3]
        s.ix=ix
        if s.bones and s.bones[0][2] is not None:
            for i in range(len(s.bones)): bind(i)
        kids=[(o,n) for t,o,n in C if t==9]
        parts=[]
        for o,n in kids:
            for t2,o2,n2 in chunks(d,o,o+n): parts.append((o2,n2))
        if not kids: parts=[(0,len(d))]
        for o,n in parts:
            m={}
            for t,o3,n3 in chunks(d,o,o+n):
                if t==2: m['tex'],p=cstr(d,o3); m['sh'],_=cstr(d,p)
                elif t==3:
                    fmt,cnt=struct.unpack_from('<II',d,o3); b=o3+8; m['fmt']=fmt
                    st=(n3-8)//cnt
                    a=np.frombuffer(d,dtype=np.uint8,count=cnt*st,offset=b).reshape(cnt,st)
                    f=lambda x,k: a[:,x:x+4*k].copy().view('<f4').reshape(cnt,k)
                    if st==60: m['v'],m['n'],m['uv'],m['b']=f(0,3),f(12,3),f(48,2),a[:,56:60].copy().view('<u4').ravel()
                    elif st==64: 
                        m['b']=a[:,0:2].copy().view('<u2').ravel(); m['v'],m['n'],m['uv']=f(4,3),f(16,3),f(56,2)
                    elif st==70 or st==76: 
                        k=st-(12*4+8+ (8 if st==70 else 12)); m['b']=a[:,0:2].copy().view('<u2').ravel(); hd=6 if st==70 else 8; m['v'],m['n'],m['uv']=f(hd,3),f(hd+12,3),f(st-8,2)
                    elif st==32: m['v'],m['n'],m['uv'],m['b']=f(0,3),f(12,3),f(24,2),np.zeros(cnt,int)
                    else: print('stride',st,fmt,path); 
                elif t==4:
                    c,=struct.unpack_from('<I',d,o3); m['i']=np.frombuffer(d,'<u2',c,o3+4).reshape(-1,3)
                elif t==6:
                    c,=struct.unpack_from('<I',d,o3+16); off,nt,nv=struct.unpack_from('<IHH',d,o3+20); m['swi']=(off,nt)
            if 'swi' in m and 'i' in m:
                off,nt=m['swi']; m['i']=m['i'].reshape(-1)[off:off+nt*3].reshape(-1,3)
            if 'v' in m and 'i' in m: s.meshes.append(m)
    def tris(s,skip=()):
        V=[];N=[];U=[];T=[]
        for k,m in enumerate(s.meshes):
            tri=m['i']
            if skip:
                bad=[i for i,b in enumerate(s.bones) if b[0].lower() in skip]
                tri=tri[~np.isin(m['b'][tri[:,0]],bad)]
            V.append(m['v'][tri]);N.append(m['n'][tri]);U.append(m['uv'][tri]);T.append(np.full(len(tri),k))
        return np.concatenate(V),np.concatenate(N),np.concatenate(U),np.concatenate(T)
_t={}
def tex(name,roots):
    if name not in _t:
        _t[name]=None
        for r in roots:
            p=os.path.join(r,*name.split('\\'))+'.dds'
            if os.path.exists(p):
                try: _t[name]=np.asarray(Image.open(p).convert('RGB').resize((512,512))).astype(float)/255
                except Exception as e: print(name,e)
                break
        else: print('no tex',name)
    return _t[name]
def draw(sets,size,view,box=None,roots=(),bg=(.55,.58,.62)):
    """sets: list of (V,N,U,T,texnames); view 'side' (z right, y up), 'top','front'"""
    W,H=size; img=np.ones((H,W,3))*np.array(bg); zb=np.full((H,W),1e9)
    ax={'side':(2,1,0,1,1,-1),'left':(2,1,0,-1,1,1),'top':(2,0,1,1,1,-1),'front':(0,1,2,1,1,-1)}[view]
    allv=np.concatenate([s[0].reshape(-1,3) for s in sets])
    if box is None:
        lo,hi=allv.min(0),allv.max(0)
    else: lo,hi=map(np.array,box)
    a,b,c,sa,sb,sc=ax
    k=min(W/(hi[a]-lo[a]),H/(hi[b]-lo[b]))*.95
    ca,cb=(lo[a]+hi[a])/2,(lo[b]+hi[b])/2
    L=np.array([.0,.0,.0]); L[c]=sc*.75; L[b]=.6; L[a]=.25; L/=np.linalg.norm(L)
    for V,N,U,T,names in sets:
        X=(V[...,a]-ca)*sa*k+W/2; Y=H/2-(V[...,b]-cb)*sb*k; Z=-V[...,c]*sc
        for q in range(len(V)):
            x,y,z=X[q],Y[q],Z[q]
            x0,x1=max(0,int(x.min())),min(W-1,int(x.max())+1); y0,y1=max(0,int(y.min())),min(H-1,int(y.max())+1)
            if x1<x0 or y1<y0: continue
            den=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(den)<1e-9: continue
            gx,gy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1))
            w0=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/den; w1=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/den; w2=1-w0-w1
            m=(w0>=-.01)&(w1>=-.01)&(w2>=-.01)
            if not m.any(): continue
            zz=w0*z[0]+w1*z[1]+w2*z[2]; m&=zz<zb[y0:y1+1,x0:x1+1]
            if not m.any(): continue
            n=(w0[...,None]*N[q,0]+w1[...,None]*N[q,1]+w2[...,None]*N[q,2]); n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-9
            sh=.45+.9*np.clip(n@L,0,1)
            t=tex(names[T[q]],roots)
            if t is None: col=np.full(n.shape,.4)
            else:
                uv=w0[...,None]*U[q,0]+w1[...,None]*U[q,1]+w2[...,None]*U[q,2]; uv=np.floor((uv%1)*512).astype(int)%512; col=t[uv[...,1],uv[...,0]]
            zb[y0:y1+1,x0:x1+1][m]=zz[m]; img[y0:y1+1,x0:x1+1][m]=np.clip(col*sh[...,None]*1.6,0,1)[m]
    return Image.fromarray((img*255).astype('uint8')),k,(ca,cb)
