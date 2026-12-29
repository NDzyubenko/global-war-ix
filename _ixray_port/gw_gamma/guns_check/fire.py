from an2 import *
from near import mats
def fire(s,old):
    d=r.sec(s,old);g,G,I=mats(s,'idle',old,0)
    b=d['fire_bone'].lower();fp=vec(d['fire_point']);B=G[g.bones.index(b)]
    p=(np.r_[fp,1]@B)[:3]
    # the gun is pointing along: take points without silencer etc.
    hide={'wpn_silencer','wpn_launcher','grenade','grenade1','grenade2'};P=[]
    for m in g.m:
        if A.JUNK.search(m['tex'].lower()) or 'laser' in m['tex'].lower():continue
        Q,_=skin(g,m,G);ok=np.array([g.bones[x] not in hide and not A.JUNK.search(g.bones[x]) for x in m['bi'][:,0]]);P.append(Q[ok])
    P=np.concatenate(P);n=np.abs(P[:,0]-np.median(P[:,0]))<.03;ax=2
    e=P[n&(P[:,2]>np.percentile(P[n,2],99.7)-.02)];tip=np.array([e[:,0].mean(),e[:,1].mean(),P[n][:,2].max()])
    return p,tip,p-tip
if __name__=='__main__':
    for s in base:
        try:
            a=fire(s,0)[2];b=fire(s,1)[2];print('%-18s'%s[4:-4],a.round(3),'old',b.round(3),'<<<' if abs(a[2])>.06 or abs(a[0])>.015 or abs(a[1])>.03 else '')
        except Exception as e:print(s,repr(e)[:80])
