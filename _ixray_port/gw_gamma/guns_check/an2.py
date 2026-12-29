from an import *
import collections
SFX='1p78 1pn93-1 1pn93-4 ekp okp kobra ac10632 acog aimpoint eot pn23 pso1m2 pso1m21 wpn_addon_scope wpn_addon_scope_susat barska susat po4x34'.split()
base=[s for s in sorted(r.new) if s.endswith('_hud') and not any(s.endswith('_'+x+'_hud') for x in SFX)]
if __name__=='__main__':
  for s in base:
    d=r.sec(s)
    out=[]
    for k in sorted(d):
        if not k.startswith('anm_') or not d[k].startswith('gwg_') or k.endswith(('_g','_w_gl')) or 'jammed' in k: continue
        try: f,x,g,(gf,gx),sp=T0(r,d,k[4:],False)
        except Exception as e: out.append(k+' ERR '+repr(e)[:60]);continue
        fl=struct.unpack_from('<I',gx['head'])[0]; hf=struct.unpack_from('<I',x['head'])[0]
        a=len(motion(f,x['mot']))/30/max(x['speed'],1e-6)/sp; b=len(motion(gf,gx['mot']))/30/max(gx['speed'],1e-6)/sp
        if gx['name'].lower()!='idle' and not fl&2 and b<a-.02: out.append('%s hand %.2f gun %.2f LOOPS'%(k[4:],a,b))
        elif re.search('shoot|reload|show|hide|bore|mode',k) and not hf&2: out.append('%s hand loops (%.2f,%.2f)'%(k[4:],a,b))
    if out: print(s[4:-4],out[:9],len(out))
