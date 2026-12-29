"""Which GAMMA gun replaces which of ours (layer 72_gw_gamma_guns), used by gen_gw_gamma_allguns.Env.do().

MAP: our gun -> section of GAMMA. The guns taken out below have no full source there;
g36 and ak104 stay ours: the user did not like GAMMA's.
OPT: per-gun options, see Gun in gen_gw_gamma_allguns.py.
"""
MAP=dict(mp5='mp5',aek971='aek',abakan='abakan_n',ak101='ak101',ak103='ak103',ak104='ak104',ak105='ak105',ak12='ak12',ak74='ak74',akm='akm',ak74m='ak74m',ak74u='ak74u',aps='aps',beretta92fs='beretta',bizon='bizon',colt1911='colt1911',desert_eagle='desert_eagle',dvl_10='dvl10',fal='fal_aus',fiveseven='fn57',fnx45='fnx45',g36='g36v_rwap',gauss='gauss',glock19='glock',groza='groza',groza_nimble='groza_nimble',gsh18='gsh18',hpsa='hpsa',kriss_vector='kriss_vector',l85='l85_m1',m4='m4a1_siber',m4_tac='m4_tac',mosin='mosin',mr153='mp153',oc33='oc33',p90='p90',pb='pb',pm='pm',pkm='pkm_siber',pkp='pkp_siber',rpg7='rpg7',saiga='saiga12s_m1',scar='scar_siber',sig220='sig220',sig550='sig550',sig552='sig552',sks='sks_b',sr25='sr25',sv98='sv98',svd='svds',svu='svu',toz34='toz34',tt33='tt33',usp45='usp45',val='val',vintorez='vintorez_n1',walther99='walther',bm16='bm16',aug_a3='aug_a3_bas')
MAP={k:v for k,v in MAP.items() if k not in ('ak74','akm','ak103','bm16','sv98','svu','mosin','desert_eagle','oc33','g36','ak104')}
MAP.update({k:k for k in ('ak74u_snag','pkm_zulus','vintorez_m1','sig550_m1','toz34_obrez','pm_actor','saiga_m1')})

from gamma_tree import Settings
import re
TZ='/root/gsrc/tz/';GM='/root/gsrc/gm/bas/'
def C(*p): return Settings(list(p),[])
P=TZ+'PISTOL PACK SERIES REPLACER/gamedata/configs/items/weapons/'
OPT=dict(
 walther99=dict(dir='wpn_walter99',stem='wpn_walter99',cfg=C(P+'w_walther.ltx')),
 glock19=dict(cfg=C(P+'w_glock.ltx')),
 saiga=dict(cfg=C(GM+'main/configs/items/weapons/w_saiga12s_m1.ltx')),
 m4=dict(cfg=C(GM+'patch/configs/items/weapons/w_m4a1_siber.ltx')),
 ak74m=dict(their='ak74m_n'),
 l85=dict(their='l85_m3',skip='mawlc1|dot_green'),
 groza=dict(only='^(?!.*nimble)',world='wpn_groza_new'),
 groza_nimble=dict(dir='wpn_groza',only='nimble'),
 dvl_10=dict(builtin=True), sr25=dict(builtin=True), g36=dict(builtin='lens',skip='crosshair_red_dot|all_lens2'), p90=dict(cfg=C(TZ+'P90/P90/gamedata/configs/items/weapons/w_p90.ltx'),builtin='lens',skip='p90_reticle|wpn_lenses'),
 gauss=dict(builtin=True),
 ak74u=dict(only='^(?!.*snag)'), ak74u_snag=dict(dir='wpn_ak74u',only='snag',their='ak74u_tac',add={'anm_shots':'wpn_hand_aksu_tact_shoot, wpn_aksu_tact_shoot'}),
 pkm=dict(only='^(?!.*zulus)'), pkm_zulus=dict(dir='wpn_pkm',only='zulus',their='pkm_zenit_siber'),
 vintorez=dict(only='^(?!.*_m1)'), vintorez_m1=dict(dir='wpn_vintorez',only='_m1'),
 sig550=dict(only='^(?!.*_m1)'), sig550_m1=dict(dir='wpn_sig550',only='_m1',their='sig550_luckygun'),
 toz34=dict(only='^(?!.*obrez)'), toz34_obrez=dict(dir='wpn_toz34',only='obrez'),
 sig220=dict(only='^(?!.*nimble)'), sig220_nimble=dict(dir='wpn_sig220',only='nimble'),
 pm=dict(only='^(?!.*actor)'), pm_actor=dict(dir='wpn_pm',only='actor'),
 saiga_m1=dict(dir='wpn_saiga',only='_m1',their='saiga12s_isg'),
 aug_a3=dict(irons='dynamics\\weapons\\wpn_aug_a3\\wpn_aug_a3_acog_hud'),
 usp45=dict(snd=dict(snd_reload='weapons\\usp\\usp_reload',snd_reload_empty='weapons\\usp\\usp_reload_full')),
 ak101=dict(their='ak74m_n'), rpg7=dict(rocket=True), m4_tac=dict(hold=['idle']),
)
OPT['saiga']['only']='^(?!.*_m1)'
