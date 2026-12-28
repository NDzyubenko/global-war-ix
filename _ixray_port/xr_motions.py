"""Reading and writing X-Ray meshes (ogf) and motions (omf). Matrices are 4x4, row vectors: v' = v @ M."""
import struct,zlib,numpy as np
def chunks(d,o=0,e=None):
    e=len(d) if e is None else e
    while o+8<=e:
        t,s=struct.unpack_from('<II',d,o); yield t&0x7fffffff,o+8,s; o+=8+s
def z(d,o):
    e=d.index(b'\0',o); return d[o:e].decode('cp1251','replace'),e+1
def q2m(q):
    x,y,zz,w=[q[...,i] for i in range(4)]
    M=np.zeros(q.shape[:-1]+(4,4))
    M[...,0,0]=1-2*(y*y+zz*zz);M[...,0,1]=2*(x*y-w*zz);M[...,0,2]=2*(x*zz+w*y)
    M[...,1,0]=2*(x*y+w*zz);M[...,1,1]=1-2*(x*x+zz*zz);M[...,1,2]=2*(y*zz-w*x)
    M[...,2,0]=2*(x*zz-w*y);M[...,2,1]=2*(y*zz+w*x);M[...,2,2]=1-2*(x*x+y*y)
    M[...,3,3]=1
    return M
def m2q(M):
    M=np.asarray(M);out=np.zeros(M.shape[:-2]+(4,)).reshape(-1,4);F=M.reshape(-1,4,4)
    for i,m in enumerate(F):
        K=np.array([[m[0,0]-m[1,1]-m[2,2],0,0,0],[m[0,1]+m[1,0],m[1,1]-m[0,0]-m[2,2],0,0],[m[0,2]+m[2,0],m[1,2]+m[2,1],m[2,2]-m[0,0]-m[1,1],0],
                    [m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],m[0,0]+m[1,1]+m[2,2]]])
        w,v=np.linalg.eigh(K);q=v[:,-1];out[i]=q if q[3]>=0 else -q
    for i in range(1,len(out)):
        if out[i]@out[i-1]<0: out[i]*=-1
    return out.reshape(M.shape[:-2]+(4,))
def hpb(h,p,b):
    sh,ch,sp,cp,sb,cb=np.sin(h),np.cos(h),np.sin(p),np.cos(p),np.sin(b),np.cos(b)
    M=np.eye(4);M[0,:3]=ch*cb-sp*sh*sb,-cp*sb,sp*ch*sb+sh*cb;M[1,:3]=sp*sh*cb+ch*sb,cp*cb,sh*sb-sp*ch*cb;M[2,:3]=-cp*sh,sp,cp*ch
    return M
def get_hpb(M):
    i,j,k=M[0],M[1],M[2];cy=np.hypot(j[1],i[1])
    return -np.arctan2(k[0],k[2]),-np.arctan2(-k[1],cy),-np.arctan2(i[1],j[1])
def T(v): M=np.eye(4);M[3,:3]=v;return M
class Ogf: pass
def ogf(path):
    d=open(path,'rb').read();r=Ogf();r.d=d;r.m=[]
    C={t:(o,s) for t,o,s in chunks(d)}
    n,=struct.unpack_from('<I',d,C[13][0]);p=C[13][0]+4;r.bones=[];r.parent=[]
    for _ in range(n):
        a,p=z(d,p);q,p=z(d,p);p+=60;r.bones.append(a.lower());r.parent.append(q.lower())
    o,s=C[16];p=o;r.bind=[]
    for i in range(n):
        ver,=struct.unpack_from('<I',d,p);p+=4;mt,p=z(d,p)
        p+=112                       # SBoneShape: u16 type,flags + box 60 + sphere 16 + cylinder 32
        jt=struct.unpack_from('<I',d,p)[0];p+=4;p+=3*16;p+=8;p+=4;p+=8  # joint data
        if ver>0:p+=4
        rot=struct.unpack_from('<3f',d,p);t=struct.unpack_from('<3f',d,p+12);p+=24;p+=16
        M=hpb(-rot[1],-rot[0],-rot[2]);M[3,:3]=t;r.bind.append(M)
    assert p==o+s,(p,o+s)
    r.local=np.array(r.bind);r.glob=pose(r,r.local);r.inv=np.linalg.inv(r.glob)
    o,s=C[9]
    for i,oo,ss in chunks(d,o,o+s):
        m={};c={t:(a,b) for t,a,b in chunks(d,oo,oo+ss)}
        m['tex'],q=z(d,c[2][0]);m['sh'],_=z(d,q)
        vf,nv=struct.unpack_from('<II',d,c[3][0]);k={0x12071980:1,0x240E3300:2,1:1,2:2,3:3,4:4}[vf];a=c[3][0]+8
        if k==1:
            dt=np.dtype([('P','<f4',3),('N','<f4',3),('TB','<f4',6),('uv','<f4',2),('m','<u4')]);v=np.frombuffer(d,dt,nv,a);idx=v['m'].reshape(-1,1).astype(int);w=np.ones((nv,1))
        else:
            dt=np.dtype([('m','<u2',k),('P','<f4',3),('N','<f4',3),('TB','<f4',6),('w','<f4',k-1),('uv','<f4',2)]);v=np.frombuffer(d,dt,nv,a);idx=v['m'].astype(int)
            ww=v['w'].reshape(nv,k-1)
            w=np.concatenate([1-ww,ww],1) if k==2 else np.concatenate([ww,1-ww.sum(1,keepdims=True)],1)
        m.update(P=v['P'].astype(float),N=v['N'].astype(float),uv=v['uv'].copy(),bi=idx,w=w)
        ni,=struct.unpack_from('<I',d,c[4][0]);f=np.frombuffer(d,'<u2',ni,c[4][0]+4).astype(np.int32)
        if 6 in c:   # lods: first window is the full one
            a=c[6][0]+16;nw,=struct.unpack_from('<I',d,a);off,nt,nvv=struct.unpack_from('<IHH',d,a+4);f=f[off:off+nt*3]
        m['f']=f.reshape(-1,3);r.m.append(m)
    return r
def pose(r,local):
    G=np.zeros_like(local)
    for i,b in enumerate(r.bones):
        p=r.parent[i];G[...,i,:,:]=local[...,i,:,:] if not p else local[...,i,:,:]@G[...,r.bones.index(p),:,:]
    return G
def skin(r,m,G):
    S=r.inv@G;P=np.c_[m['P'],np.ones(len(m['P']))];out=np.zeros((len(P),3));N=np.zeros((len(P),3))
    for k in range(m['bi'].shape[1]):
        B=S[m['bi'][:,k]];out+=m['w'][:,k:k+1]*np.einsum('ij,ijk->ik',P,B)[:,:3];N+=m['w'][:,k:k+1]*np.einsum('ij,ijk->ik',m['N'],B[:,:3,:3])
    return out,N
class Omf: pass
def omf(path):
    d=open(path,'rb').read();r=Omf();r.d=d;C={t:(o,s) for t,o,s in chunks(d)}
    o,s=C[15];r.ver,np_=struct.unpack_from('<HH',d,o);p=o+4;r.parts=[];r.order={}
    for _ in range(np_):
        n,p=z(d,p);c,=struct.unpack_from('<H',d,p);p+=2;L=[]
        for _ in range(c):
            b,p=z(d,p);i,=struct.unpack_from('<I',d,p);p+=4;L.append((b.lower(),i));r.order[i]=b.lower()
        r.parts.append((n,L))
    nm,=struct.unpack_from('<H',d,p);p+=2;r.defs=[]
    for _ in range(nm):
        n,p=z(d,p);q=p;m,=struct.unpack_from('<H',d,p+6);head=d[p:p+24];p+=24
        if r.ver>=4:
            c,=struct.unpack_from('<I',d,p);p+=4
            for _ in range(c):
                p=d.index(b'\n',p)+1;k,=struct.unpack_from('<I',d,p);p+=4+8*k
        r.defs.append({'name':n,'mot':m,'head':head,'marks':d[q+24:p],'speed':struct.unpack_from('<f',d,q+8)[0]})
    r.raw={i-1:(oo,ss) for i,oo,ss in chunks(d,*[C[14][0],C[14][0]+C[14][1]]) if i}
    r.cnt=struct.unpack_from('<I',d,[a for i,a,b in chunks(d,C[14][0],C[14][0]+C[14][1]) if i==0][0])[0]
    return r
def motion(r,i):
    """-> frames x bones x 4x4 (local), bones in the file's order"""
    d=r.d;o,s=r.raw[i];n,p=z(d,o);L,=struct.unpack_from('<I',d,p);p+=4;nb=len(r.order);M=np.zeros((L,nb,4,4))
    for b in range(nb):
        fl=d[p];p+=1;assert not fl&8,'fft'
        if fl&2: q=np.frombuffer(d,'<i2',4,p)[None].repeat(L,0);p+=8
        else: p+=4;q=np.frombuffer(d,'<i2',4*L,p).reshape(L,4);p+=8*L
        q=q/32767.;M[:,b]=q2m(q/np.linalg.norm(q,axis=1,keepdims=True))
        if fl&1:
            p+=4
            if fl&4: t=np.frombuffer(d,'<i2',3*L,p).reshape(L,3);p+=6*L
            else: t=np.frombuffer(d,'i1',3*L,p).reshape(L,3);p+=3*L
            sz=np.frombuffer(d,'<f4',3,p);it=np.frombuffer(d,'<f4',3,p+12);p+=24;M[:,b,3,:3]=t*sz+it
        else: M[:,b,3,:3]=np.frombuffer(d,'<f4',3,p);p+=12
    assert p<=o+s,(p,o+s)
    return M
def enc(name,M):
    """a motion chunk body from frames x bones x 4x4"""
    L,nb=M.shape[:2];out=name.encode('cp1251')+b'\0'+struct.pack('<I',L)
    for b in range(nb):
        q=np.round(m2q(M[:,b])*32767).astype('<i2');t=M[:,b,3,:3];still=(np.abs(q-q[0])<=1).all();fix=np.abs(t-t[0]).max()<1e-6
        out+=bytes([(2 if still else 0)|(0 if fix else 5)])
        if still: out+=q[0].tobytes()
        else: k=q.tobytes();out+=struct.pack('<I',zlib.crc32(k))+k
        if fix: out+=t[0].astype('<f4').tobytes()
        else:
            lo,hi=t.min(0),t.max(0);c=(lo+hi)/2;s=np.maximum((hi-lo)/2/32000,1e-12);k=np.round((t-c)/s).astype('<i2').tobytes()
            out+=struct.pack('<I',zlib.crc32(k))+k+s.astype('<f4').tobytes()+c.astype('<f4').tobytes()
    return out
def write(path,ver,parts,items):
    """items: (def, body): def is the 24+marks bytes with name"""
    c=lambda t,b:struct.pack('<II',t,len(b))+b
    P=struct.pack('<HH',ver,len(parts))
    for n,L in parts:
        P+=n.encode()+b'\0'+struct.pack('<H',len(L))
        for b,i in L:P+=b.encode()+b'\0'+struct.pack('<I',i)
    P+=struct.pack('<H',len(items));Q=c(0,struct.pack('<I',len(items)))
    for i,(df,body) in enumerate(items):
        P+=df['name'].encode()+b'\0'+df['head'][:6]+struct.pack('<H',i)+df['head'][8:]+df['marks'];Q+=c(i+1,body)
    open(path,'wb').write(c(14,Q)+c(15,P))
