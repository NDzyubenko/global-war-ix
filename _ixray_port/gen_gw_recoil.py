# Player recoil of every STCoP weapon -> gw_recoil.ltx (read by the engine, see SGwRecoil in CameraRecoil.h).
# usage: python gen_gw_recoil.py <20_gw_stcop weapons.ltx> <out gw_recoil.ltx>
# Profile numbers are tuned here by hand; a weapon only adds its own "climb, drift" factors.
import re, statistics, sys

SRC, OUT = sys.argv[1], sys.argv[2]

COMMON = dict(first_shot=1.2, ramp_from=0.8, ramp_shots=5, random=0.15, random_horz=0.35, recover=0.25, recover_speed=6,
              stiffness=1500, damping=52, impulse=24, hip=1.0, crouch=0.8, crouch_low=0.7, move=0.35, ads_spread=0.35,
              cam_pitch=0.45, cam_yaw=0.45, cam_roll=0.9, cam_fov=0.012, cam_stiffness=900, cam_damping=22,
              kick_back=0.028, kick_up=1.6, kick_side=0.7, kick_roll=2.5, kick_ads=0.8, kick_ads_rot=0.4,
              kick_stiffness=750, kick_damping=30)
# degrees per shot; metres for kick_back; cam_* is the shake on top of the climb
PROFILES = {
    'rifle_light':  dict(vert=0.75, horz=0.34, bias=0.15, period=16),                                   # 5.45, 5.56
    'rifle_heavy':  dict(vert=1.00, horz=0.50, bias=0.25, period=13, kick_back=0.034, cam_pitch=0.6, cam_yaw=0.6, cam_roll=1.2),
    'rifle_battle': dict(vert=1.30, horz=0.60, bias=0.2, period=12, kick_back=0.040, cam_pitch=0.8, cam_yaw=0.7, cam_roll=1.5),
    'rifle_quiet':  dict(vert=0.80, horz=0.32, bias=0.1, period=18, kick_back=0.024, cam_roll=0.7),     # 9x39
    'smg':          dict(vert=0.60, horz=0.30, bias=0.1, period=18, kick_back=0.020, kick_up=1.2, cam_pitch=0.35, cam_yaw=0.35,
                         cam_roll=0.7, move=0.2),
    'lmg':          dict(vert=0.80, horz=0.55, bias=0.1, period=20, ramp_shots=10, kick_back=0.034, cam_pitch=0.7, cam_yaw=0.7,
                         cam_roll=1.4, crouch=0.6, crouch_low=0.45, move=0.6),
    'pistol':       dict(vert=2.00, horz=0.60, period=9, first_shot=1, ramp_from=1, recover=0.65, recover_speed=9, kick_back=0.016,
                         kick_up=2.8, cam_pitch=0.3, cam_yaw=0.3, cam_roll=0.5, move=0.15),
    'pistol_auto':  dict(vert=0.95, horz=0.45, period=11, recover=0.35, kick_back=0.014, kick_up=1.7, cam_pitch=0.3, cam_yaw=0.3, cam_roll=0.5, move=0.2),
    'pistol_heavy': dict(vert=4.50, horz=1.00, period=7, first_shot=1, ramp_from=1, recover=0.6, recover_speed=7, kick_back=0.036,
                         kick_up=6.0, cam_pitch=0.9, cam_yaw=0.7, cam_roll=1.6, cam_fov=0.02),
    'shotgun':      dict(vert=5.50, horz=1.20, period=7, first_shot=1, ramp_from=1, recover=0.6, recover_speed=5, ads_spread=1,
                         kick_back=0.065, kick_up=4.5, cam_pitch=1.6, cam_yaw=1.0, cam_roll=2.8, cam_fov=0.035),
    'shotgun_auto': dict(vert=4.00, horz=1.00, period=7, first_shot=1, ramp_from=1, recover=0.4, recover_speed=5, ads_spread=1,
                         kick_back=0.055, kick_up=3.8, cam_pitch=1.3, cam_yaw=0.9, cam_roll=2.4, cam_fov=0.03),
    'dmr':          dict(vert=2.80, horz=0.70, period=8, first_shot=1, ramp_from=1, recover=0.45, recover_speed=6, kick_back=0.048,
                         kick_up=3.0, cam_pitch=1.0, cam_yaw=0.8, cam_roll=1.8, cam_fov=0.022),
    'sniper':       dict(vert=5.00, horz=0.90, period=6, first_shot=1, ramp_from=1, recover=0.7, recover_speed=4, kick_back=0.075,
                         kick_up=4.5, cam_pitch=1.8, cam_yaw=1.0, cam_roll=2.8, cam_fov=0.04),
}
SKIP = {'wpn_binoc', 'wpn_knife', 'wpn_ssrs_j', 'wpn_rpg7', 'wpn_flamer', 'wpn_gauss', 'wpn_crossbow'}
FIXED = {'wpn_mk14': 'dmr', 'wpn_sr25': 'dmr', 'wpn_sks': 'dmr', 'wpn_svd': 'dmr', 'wpn_vintorez': 'rifle_quiet',
         'wpn_svu': 'rifle_battle', 'wpn_type63': 'rifle_heavy', 'wpn_desert_eagle': 'pistol_heavy', 'wpn_glock': 'pistol_auto',
         'wpn_aps': 'pistol_auto', 'wpn_oc33': 'pistol_auto', 'wpn_saiga': 'shotgun_auto', 'wpn_vepr': 'shotgun_auto',
         'wpn_protecta': 'shotgun_auto', 'wpn_m134': 'lmg', 'wpn_rpk': 'lmg', 'wpn_rpk74': 'lmg', 'wpn_rpk203': 'lmg',
         'wpn_ace52': 'rifle_battle'}
CALIBRE = [('5.45x39', 'rifle_light'), ('5.56x45', 'rifle_light'), ('7.62x39', 'rifle_heavy'), ('7.62x51', 'rifle_battle'),
           ('7.62x54', 'rifle_battle'), ('9x39', 'rifle_quiet')]

# "By weapon" strength: Soviet, Russian and AK-like guns kick hard, western ones softly
HARD, SOFT = 1.5, 0.6
CLIMB = 3.0         # the sight of every gun climbs this much more (weapon modules take it back); drift, shake and kick don't change
PISTOL_CLIMB = {'pistol': 1.0, 'pistol_auto': 1.3, 'pistol_heavy': 1.8}     # the user: the PM kicked like an RPG
PISTOL_HARD = 1.0                                                              # no extra strength for Soviet pistols
EAST = set("""abakan aek971 ak101 ak103 ak104 ak105 ak12 ak74 ak74m ak74u akm type63 groza val vihr vintorez vsk94 svu svd sks
 pkm pkp rpd rpk rpk203 rpk74 bizon kedr kiparis pp2000 ppsh41 vityaz saiga vepr bm16 mr153 toz34 fort fort500 gsh18 oc27 oc33 pb pm
 tt33 aps mosin sv98 vssk dvl10""".split())

# room between the gun and the near plane (0.05 m) while aiming: a kick must not push the rear sight through the camera
import os
ROOM = {l.split()[0]: float(l.split()[1]) - 0.05 for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gw_aim_clearance.txt'))
        if l.startswith('wpn_')}

text = open(SRC, encoding='cp1251', errors='replace').read()
rows = []
for name, body in re.findall(r'^\[(wpn_\w+)\][^\r\n]*(.*?)(?=^\[|\Z)', text, re.S | re.M):
    val = lambda k, d='': (re.search(r'^%s[ \t]*=[ \t]*([^\s;,]+)' % k, body, re.M) or [0, d])[1]
    if name in SKIP or not val('cam_dispersion') or not val('ammo_class'):
        continue
    cls, ammo = val('weapon_class'), val('ammo_class')
    p = FIXED.get(name)
    if not p:
        if cls == 'shotgun':
            p = 'shotgun'
        elif cls == 'sniper_rifle':
            p = 'sniper'
        elif cls == 'heavy_weapon':
            p = 'lmg'
        elif cls == 'assault_rifle':
            p = next((v for k, v in CALIBRE if k in ammo), 'smg')
        else:
            p = 'pistol'
    rows.append((name, p, float(val('zoom_cam_dispersion', val('cam_dispersion'))), float(val('cam_dispersion')), float(val('rpm', '600'))))

out = ['; Generated by _ixray_port\\gen_gw_recoil.py: tune the profiles there.', '; weapon = profile, climb factor, drift factor, strength in the "by weapon" mode, most backward kick while aiming (m)', '',
       '[gw_recoil_weapons]']
for name, p, zoom, hip, rpm in sorted(rows, key=lambda r: (r[1], r[0])):
    med = statistics.median(r[3] for r in rows if r[1] == p)
    own = min(1.25, max(0.8, (hip / med) ** 0.25))              # STCoP's own idea of which gun kicks harder
    # a faster gun kicks less per shot, but still climbs faster per second
    rate = min(1.15, max(0.5, (650 / rpm) ** 0.6)) if p.startswith(('rifle', 'smg', 'lmg', 'pistol_auto')) else 1.0
    out.append('%-24s = %s, %.2f, %.2f, %.1f, %.3f' % (name, 'gw_recoil_' + p, own * rate * PISTOL_CLIMB.get(p, CLIMB), rate,
                                                              (PISTOL_HARD if p in PISTOL_CLIMB else HARD) if name[4:] in EAST else SOFT,
                                                              max(0.006, ROOM.get(name, 1.0) * 0.85)))
for p, d in PROFILES.items():
    out += ['', '[gw_recoil_%s]' % p] + ['%-14s = %s' % kv for kv in {**COMMON, **d}.items()]
open(OUT, 'w', encoding='cp1251', newline='').write('\r\n'.join(out) + '\r\n')
assert EAST <= {r[0][4:] for r in rows}, EAST - {r[0][4:] for r in rows}
print('gen_gw_recoil: %d weapons, %d profiles' % (len(rows), len(PROFILES)))
