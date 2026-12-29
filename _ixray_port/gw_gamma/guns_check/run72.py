import sys,time,glob,os;sys.path[:0]=['/root/ak','/root/gg/_ixray_port']
from gsrcs import *
import cfg as C
import gen_gw_gamma_allguns as A
from cov import MAP
MAP={k:v for k,v in MAP.items() if k not in ('ak74','akm','ak103','bm16','sv98','svu','mosin','desert_eagle','oc33','g36','ak104')}
OUT=os.environ.get('OUT','/root/ak/72')
MAP.update({k:k for k in ('ak74u_snag','pkm_zulus','vintorez_m1','sig550_m1','toz34_obrez','pm_actor','saiga_m1')})
def full(s,_c={}):
    if s not in _c: _c[s]=C.full(s)
    return _c[s]
def env(out=OUT):
    return A.Env(T_,cfg(),C.own,C.up,full,'/root/gsrc/ours','/mnt/user-data/uploads/Global War IX/gamedata/meshes/dynamics/weapons/wpn_hand/wpn_hand_01.ogf',out)
import gsrcs
def cfg(): return gsrcs.cfg()
def report(g):
    print('== %s <- %s  hud %d world %d'%(g.n,g.t,*g.count),'fit k %.3f t %s err %.4f'%(g.fit[0],np.round(g.fit[1],3),g.fit[2]),*(['wfit k %.3f err %.4f tri %s'%(g.wfit[0],g.wfit[2],g.wtri)] if hasattr(g,'wfit') else []))
    if hasattr(g,'cut'): print('   cut',g.cut)
    if g.log: print('   log',sorted(set(g.log))[:6])
    print('   gone',sorted(getattr(g,'gone',[]))[:12],'nosound',sorted(getattr(g,'nosound',[])))
    for k,l in getattr(g,'reload',{}).items():
        f,d=g.e.hands.at[g.e.hands.group(l[0])[0]];s=A.seconds(f,d)/l[2];f2,d2=g.motions[l[1]];p=getattr(g,'sounds',{}).get('snd_'+k)
        dur=0
        if p:
            import subprocess;dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout or 0)
        print('   %s hands %.2f gun %.2f sound %.2f %s'%(k,s,A.seconds(f2,d2)/l[2],dur,p and p[-60:]))
import numpy as np

def work(names):
    import io,contextlib,traceback
    from guns72 import OPT
    e=E_;b=io.StringIO();bad=[]
    with contextlib.redirect_stdout(b):
        for n in names:
            try: report(e.do(n,OPT.get(n,{}).get('their',MAP.get(n)),**{k:v for k,v in OPT.get(n,{}).items() if k!='their'}))
            except Exception as x: bad.append(n);print('!!',n,repr(x)[:300],traceback.extract_tb(x.__traceback__)[-1][1:3])
    return b.getvalue(),e.text,e.snd,sorted(e.hands.used),sorted(e.pics.lost),bad
if __name__=='__main__':
    import multiprocessing as mp
    os.environ['OMP_NUM_THREADS']='1'
    t=time.time();E_=env();N=list(sys.argv[1:] or MAP);bad=[];lost=set();texts=[]
    with mp.get_context('fork').Pool(min(os.cpu_count(),len(N))) as p:
        for o,text,snd,used,l,b in p.imap(work_one:=work,[[n] for n in N]):
            print(o,end='');bad+=b;lost|=set(l);E_.snd.update(snd)
            new=[x for x in used if x not in E_.hands.used]
            for x in new: E_.hands.used[x]=E_.hands.at[x[4:]]
            texts.append(text)
    # a worker keeps the text of its earlier guns: take every block once
    seen=set();out=[]
    for tx in texts:
        blk=[];cur=[]
        for line in tx:
            if line=='' and cur: blk.append(tuple(cur));cur=[]
            if line: cur.append(line)
        if cur: blk.append(tuple(cur))
        for b_ in blk:
            if b_ not in seen: seen.add(b_);out+=['',*b_]
    E_.text=out
    print('%.0f s'%(time.time()-t),E_.finish(),'bad',bad,'lost',sorted(lost))
    import json;json.dump(E_.places,open(OUT+'.places.json','w'))
