from near import *
from multiprocessing import Pool
def lens(s,old,fov):
    """radius of the glass on the screen, parts of its height: outer, inner of the polygon, centre off"""
    g,G,I=mats(s,'idle_aim',old,1);B=[]
    for m in g.m:
        if 'crosshair' in m['tex'].lower() or 'lens' in m['tex'].lower():
            P,_=skin(g,m,G);P=(np.c_[P,np.ones(len(P))]@I)[:,:3];f=m['f'].reshape(-1,3)
            q=P[:,:2]/P[:,2:]/np.tan(np.radians(fov/2))/2
            e={}
            _,u=np.unique(P.round(5),axis=0,return_inverse=True);u=u.ravel()
            for t in f:
                for a,b in ((0,1),(1,2),(2,0)):
                    k=tuple(sorted((u[t[a]],u[t[b]])));e.setdefault(k,[]).append((t[a],t[b]))
            ed=[v[0] for v in e.values() if len(v)==1]
            if not ed: continue
            c=np.zeros(2);r1=[]
            for a,b in ed:
                A_,B_=q[a],q[b];d=B_-A_;t=np.clip(-(A_@d)/max(d@d,1e-12),0,1);r1.append(np.linalg.norm(A_+d*t))
            B.append((m['tex'][-24:],round(np.linalg.norm(q,axis=1).max(),3),round(min(r1),3),float(P[:,2].mean().round(3)),q.mean(0).round(3).tolist()))
    return B
def job(a):
    s,p,f,r_=a
    o=[s,p,f,r_]
    for old in (1,0):
        try:o.append(lens(s,old,f))
        except Exception as e:o.append(repr(e)[:50])
    return o
if __name__=='__main__':
    J=[]
    for l in open("/mnt/user-data/uploads/Global War IX/ixr_addons/10_gw_ixray_compat/configs/gw_scopes.ltx",encoding='cp1251'):
        m=re.match(r'(wpn_\w[\w-]*)\s*=\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)',l)
        if m and m[1] in r.new: J.append((m[1],m[2],float(m[3]),m[4]))
    with Pool(4) as p: R=p.map(job,J,2)
    import json;json.dump(R,open('/tmp/lens.json','w'),default=str)
    for x in R: print(x[0][4:-4],*x[1:4],'old',x[4] if isinstance(x[4],str) else [y[1:] for y in x[4]],'new',x[5] if isinstance(x[5],str) else [y[1:] for y in x[5]])
