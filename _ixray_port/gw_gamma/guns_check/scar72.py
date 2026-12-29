"""The front sight of GAMMA's SCAR is one mesh with the gun: on the models with a scope it is laid forward over the gas block
(the ear behind the hinge does not let it go back). usage: scar72.py <folder with wpn_scar_*_hud.ogf> <out folder>"""
import struct,sys,os,glob,numpy as np
from xr import chunks,z
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
PIN=(-.0136,.388)                       # y, z of the hinge
def comp(P,f):
    u,inv=np.unique((P/1e-5).round().astype(int),axis=0,return_inverse=True);F=inv.ravel()[f]
    n=len(u);A=coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(n,n))
    return cc(A,False)[1][inv.ravel()]
def fold(src,dst):
    d=bytearray(open(src,'rb').read());b=bytes(d);done=0
    o,s=[(o,s) for t,o,s in chunks(b) if t==9][0]
    for _,oo,ss in chunks(b,o,o+s):
        c={t:(a,n) for t,a,n in chunks(b,oo,oo+ss)}
        if 'scar_main' not in z(b,c[2][0])[0]: continue
        vf,nv=struct.unpack_from('<II',b,c[3][0]);k={0x12071980:1,0x240E3300:2,1:1,2:2,3:3,4:4}[vf];a=c[3][0]+8
        T=[('P','<f4',3),('N','<f4',3),('T','<f4',3),('B','<f4',3)]
        dt=np.dtype(T+[('uv','<f4',2),('m','<u4')] if k==1 else [('m','<u2',k)]+T+[('w','<f4',k-1),('uv','<f4',2)])
        v=np.frombuffer(d,dt,nv,a);P=v['P'].astype(float)
        ni,=struct.unpack_from('<I',b,c[4][0]);f=np.frombuffer(b,'<u2',ni,c[4][0]+4).astype(int).reshape(-1,3)
        lab=comp(P,f);arm=np.zeros(nv,bool)
        for q in np.unique(lab):
            w=lab==q;lo,hi=P[w].min(0),P[w].max(0)
            if lo[2]>.38 and hi[2]<.398 and lo[1]>-.023 and hi[1]>0 and hi[0]-lo[0]<.02: arm|=w&(P[:,1]>-.0125)
        assert 600<arm.sum()<1300,arm.sum()
        for n in 'PNTB':
            x=v[n].copy();p=x[arm]
            if n=='P': p=p-np.float32([0,PIN[0],PIN[1]])
            p=np.c_[p[:,0],-p[:,2],p[:,1]]           # up goes forward
            if n=='P': p=p+np.float32([0,PIN[0],PIN[1]])
            x[arm]=p;v[n]=x
        done+=int(arm.sum())
    assert done
    os.makedirs(dst,exist_ok=True);open(os.path.join(dst,os.path.basename(src)),'wb').write(d);print(os.path.basename(src),done)
if __name__=='__main__':
    for p in sorted(glob.glob(sys.argv[1]+'/wpn_scar_*_hud.ogf')): fold(p,sys.argv[2])
