# Layer 30_gw_mods: weapon modules (GwWeaponMods.cpp) - item sections, table "gun -> its slots", icons, names, traders.
# Tune the effects here. usage: python gen_gw_mods.py <20_gw_stcop layer> <out layer dir>
import glob, os, re, shutil, sys
from PIL import Image, ImageChops, ImageFilter

STCOP, OUT = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))

# name: (slot, classes, cost, weight, effects, rus, eng)
AR, SMG, DMR, PST, SHG = 'rifle, lmg', 'smg', 'dmr, sniper', 'pistol', 'shotgun'
GRP, BOX = 'rifle, smg, dmr, lmg, shotgun', 'rifle, shotgun'
M = {
 'comp_ar':      ('muzzle', AR, 6500, 0.12, dict(vert=.80, horz=.70), 'Компенсатор (автоматы)', 'Compensator (AR)'),
 'comp_smg':     ('muzzle', SMG, 4000, 0.09, dict(vert=.80, horz=.72), 'Компенсатор (ПП)', 'Compensator (SMG)'),
 'comp_dmr':     ('muzzle', DMR, 9000, 0.16, dict(vert=.75, horz=.70, recover=1.15), 'Компенсатор (снайперские)', 'Compensator (DMR, SR)'),
 'comp_pistol':  ('muzzle', PST, 2500, 0.05, dict(vert=.75, horz=.80), 'Компенсатор (пистолеты)', 'Compensator (pistols)'),
 'flash_ar':     ('muzzle', AR, 4500, 0.09, dict(vert=.88, horz=.88, flash=1), 'Пламегаситель (автоматы)', 'Flash hider (AR)'),
 'flash_smg':    ('muzzle', SMG, 3000, 0.07, dict(vert=.88, horz=.88, flash=1), 'Пламегаситель (ПП)', 'Flash hider (SMG)'),
 'flash_dmr':    ('muzzle', DMR, 6000, 0.12, dict(vert=.88, horz=.88, flash=1), 'Пламегаситель (снайперские)', 'Flash hider (DMR, SR)'),
 'choke':        ('muzzle', SHG, 2500, 0.10, dict(spread=.70), 'Чок (дробовики)', 'Choke (shotguns)'),
 'grip_vert':    ('grip', GRP, 5000, 0.12, dict(vert=.78), 'Вертикальная рукоятка', 'Vertical foregrip'),
 'grip_angled':  ('grip', GRP, 5000, 0.09, dict(horz=.72, aim_time=.90), 'Угловая рукоятка', 'Angled foregrip'),
 'grip_half':    ('grip', GRP, 5500, 0.08, dict(vert=.90, horz=.88, recover=1.25, shake=1.10), 'Полурукоятка', 'Half grip'),
 'grip_light':   ('grip', GRP, 4500, 0.06, dict(shake=.65, recover=1.35), 'Облегчённая рукоятка', 'Light grip'),
 'grip_thumb':   ('grip', GRP, 4500, 0.05, dict(vert=.90, aim_time=.70), 'Рукоятка под большой палец', 'Thumb grip'),
 'mag_ext_ar':   ('magazine', BOX, 6000, 0.25, dict(mag_size=1.34), 'Увеличенный магазин (автоматы, дробовики)', 'Extended mag (AR)'),
 'mag_quick_ar': ('magazine', BOX, 4500, 0.15, dict(reload=1.30), 'Быстросъёмный магазин (автоматы, дробовики)', 'Quickdraw mag (AR)'),
 'mag_eq_ar':    ('magazine', BOX, 14000, 0.28, dict(mag_size=1.34, reload=1.30), 'Быстросъёмный увеличенный магазин (автоматы, дробовики)', 'Extended quickdraw mag (AR)'),
 'mag_ext_smg':  ('magazine', SMG, 4000, 0.18, dict(mag_size=1.34), 'Увеличенный магазин (ПП)', 'Extended mag (SMG)'),
 'mag_eq_smg':   ('magazine', SMG, 9000, 0.20, dict(mag_size=1.34, reload=1.30), 'Быстросъёмный увеличенный магазин (ПП)', 'Extended quickdraw mag (SMG)'),
 'mag_ext_dmr':  ('magazine', DMR, 7500, 0.25, dict(mag_size=1.5), 'Увеличенный магазин (снайперские)', 'Extended mag (DMR, SR)'),
 'mag_eq_dmr':   ('magazine', DMR, 16000, 0.28, dict(mag_size=1.5, reload=1.30), 'Быстросъёмный увеличенный магазин (снайперские)', 'Extended quickdraw mag (DMR, SR)'),
 'mag_ext_pst':  ('magazine', PST, 2000, 0.10, dict(mag_size=1.34), 'Увеличенный магазин (пистолеты)', 'Extended mag (pistols)'),
 'stock_tac':    ('stock', 'rifle, smg', 7000, 0.30, dict(vert=.88, shake=.80, recover=1.20), 'Тактический приклад', 'Tactical stock'),
 'stock_cheek':  ('stock', DMR, 6000, 0.18, dict(vert=.82, shake=.75), 'Подщёчник', 'Cheek pad'),
 'stock_loops':  ('stock', SHG, 2500, 0.12, dict(reload=1.30), 'Патронташ на приклад', 'Bullet loops'),
}
VISUAL = dict(muzzle=r'dynamics\weapons\wpn_upgrade\wpn_silencer.ogf', grip=r'dynamics\weapons\wpn_upgrade\wpn_sil_kedr.ogf',
              magazine=r'dynamics\weapons\wpn_upgrade\wpn_sil_p90.ogf', stock=r'dynamics\weapons\wpn_upgrade\wpn_sil_salvo12.ogf')
EFFECT = dict(vert=('Подъём прицела', 'Vertical recoil'), horz=('Увод в сторону', 'Horizontal recoil'), recover=('Возврат прицела', 'Recoil recovery'),
              shake=('Тряска', 'Shake'), aim_time=('Время прицеливания', 'Aiming time'), spread=('Разброс', 'Spread'),
              reload=('Скорость перезарядки', 'Reload speed'), mag_size=('Ёмкость магазина', 'Magazine size'))
WHERE = dict(muzzle=('Ставится на ствол вместо глушителя.', 'Goes on the muzzle instead of a silencer.'),
             grip=('Ставится на цевьё вместо подствольника.', 'Goes under the barrel instead of a grenade launcher.'),
             magazine=('Ставится вместо штатного магазина.', 'Replaces the standard magazine.'),
             stock=('Ставится на приклад.', 'Goes on the stock.'))

# ---------------------------------------------------------------- guns
NO_MUZZLE = set('m134 val vintorez dvl10 vssk'.split())
NO_GRIP = set('p90 pp2000 kedr bizon m134 protecta toz34 bm16'.split())      # no room under the barrel or a foregrip of their own
NO_STOCK = set('famas famas_f1 aug_a3 fn2000 l85 groza svu p90 bm16 protecta'.split())
MAG_LMG = {'rpk', 'rpk74', 'rpk203'}
MAG_SHG = {'saiga', 'vepr'}
NO_MAG = {'mosin', 'type63', 'sks', 'm4_tac'}
text = open(os.path.join(STCOP, 'configs', 'weapons', 'weapons.ltx'), encoding='cp1251', errors='replace').read()
body = dict(re.findall(r'^\[(wpn_\w+)\][^\r\n]*(.*?)(?=^\[|\Z)', text, re.S | re.M))
guns = {}
for l in open(os.path.join(HERE, 'gw_ixray_compat', 'configs', 'gw_recoil.ltx'), encoding='cp1251'):
    m = re.match(r'wpn_(\w+)\s*=\s*gw_recoil_([a-z]+)', l)
    if not m:
        continue
    n, c = m.groups()
    val = lambda k: (re.search(r'^%s[ \t]*=[ \t]*(\w+)' % k, body['wpn_' + n], re.M) or [0, '0'])[1]
    if n in MAG_LMG:
        c = 'rifle'
    s = []
    if n not in NO_MUZZLE:
        s.append('muzzle')
    if c in ('rifle', 'smg', 'dmr', 'lmg', 'shotgun') and n not in NO_GRIP and val('grenade_launcher_status') != '1':
        s.append('grip')
    if c in ('rifle', 'smg', 'dmr', 'sniper', 'pistol') and n not in NO_MAG or n in MAG_SHG:
        s.append('magazine')
    if c in ('rifle', 'smg', 'dmr', 'sniper', 'shotgun') and n not in NO_STOCK:
        s.append('stock')
    if s:
        guns[n] = [c] + s

# ---------------------------------------------------------------- icons, 100 px a cell
# gw_mod_icons.jpg: 6 x 4 pictures on magenta, in the order of M
def cut(sheet, n):
    w, h = sheet.size[0] / 6, sheet.size[1] / 4
    x, y = n % 6 * w, n // 6 * h
    im = sheet.crop((round(x), round(y), round(x + w), round(y + h))).convert('RGBA')
    tone = lambda v: min(255, round((max(0, v) / 255) ** 0.72 * 1.12 * 255))   # dark metal has to stay readable on a dark cell
    px = im.load()
    for j in range(im.size[1]):
        for i in range(im.size[0]):
            r, g, b, _ = px[i, j]
            key = (min(r, b) - g) / 255                              # how magenta a pixel is
            a = 1 - min(1, max(0, (key - 0.10) / 0.72))
            if a < 0.12:
                px[i, j] = (0, 0, 0, 0)
                continue
            r, g, b = (r - (1 - a) * 255) / a, g / a, (b - (1 - a) * 255) / a
            spill = max(0, min(r, b) - g)
            px[i, j] = (tone(r - spill), tone(g), tone(b - spill), round(a * 255))
    im = im.crop(im.getchannel('A').point(lambda v: 255 * (v > 60)).getbbox())
    k = min(92 / im.size[0], 88 / im.size[1])
    im = im.convert('RGBa').resize((round(im.size[0] * k), round(im.size[1] * k)), Image.LANCZOS).convert('RGBA')
    im = im.filter(ImageFilter.UnsharpMask(0.8, 60, 0))
    out = Image.new('RGBA', (100, 100))
    out.paste(im, ((100 - im.size[0]) // 2, (100 - im.size[1]) // 2))
    shadow = Image.new('RGBA', out.size, (0, 0, 0, 0))
    shadow.putalpha(ImageChops.offset(out.getchannel('A'), 2, 3).filter(ImageFilter.GaussianBlur(2)).point(lambda v: v * 0.6))
    return Image.alpha_composite(shadow, out)


# ---------------------------------------------------------------- files
shutil.rmtree(OUT, ignore_errors=True)


def write(path, lines):
    p = os.path.join(OUT, *path.split('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='cp1251', newline='').write('\r\n'.join(lines) + '\r\n')


os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'addon.init'), 'w', newline='').write('name: gw_mods\ndepends:\n  - ixray_core\n')
SHEET = os.path.join(HERE, 'gw_mod_icons.jpg')
sheet = Image.open(SHEET).convert('RGB') if os.path.exists(SHEET) else None    # lost: the finished atlas is in generated/
atlas = Image.new('RGBA', (1024, 512))
where = {}
for i, n in enumerate(M):
    where[n] = (i % 10, i // 10)
    if sheet:
        atlas.paste(cut(sheet, i), (i % 10 * 100, i // 10 * 100))
p = os.path.join(OUT, 'textures', 'ui', 'ui_icon_gw_mods.dds')
os.makedirs(os.path.dirname(p), exist_ok=True)
if sheet:
    atlas.save(p, pixel_format='DXT5')
else:
    shutil.copy(os.path.join(HERE, 'generated', 'ui_icon_gw_mods.dds'), p)

ltx = ['; Generated by _ixray_port\\gen_gw_mods.py: tune the modules there.', '', '; gun = class, module slots', '[gw_mod_weapons]']
ltx += ['%-24s = %s' % ('wpn_' + n, ', '.join(v)) for n, v in sorted(guns.items())]
ltx += ['', '#include "gw_mod_places.ltx"', '#include "gw_grip_hold.ltx"']
# models on the gun (from GW's own wpn_addon_world_models): module = model, scale
DTK, GRIP = 'atch_ak_dtk_%d', 'atch_tac_grip_%s'
HOLD = dict(grip_angled=2)      # the left hand: 1 - round the grip, 2 - from below
SHOW = dict(comp_ar=(DTK % 2, 1), comp_smg=(DTK % 4, 1), comp_dmr=('atch_saiga12_dtk_2', .85), comp_pistol=(DTK % 4, .8),
            flash_ar=(DTK % 1, 1), flash_smg=(DTK % 1, .8), flash_dmr=(DTK % 5, 1), choke=('atch_saiga12_dtk_1', 1.15),
            grip_vert=(GRIP % '2_5', 1), grip_angled=(GRIP % '1', 1), grip_half=(GRIP % '2_2', 1), grip_light=(GRIP % '2_4', .8), grip_thumb=(GRIP % '2_2', .62))
GW = os.path.join(HERE, '..', 'gamedata')
os.makedirs(os.path.join(OUT, 'configs'), exist_ok=True)
shutil.copy(os.path.join(HERE, 'generated', 'gw_mod_places.ltx'), os.path.join(OUT, 'configs', 'gw_mod_places.ltx'))
shutil.copy(os.path.join(HERE, 'generated', 'gw_grip_hold.ltx'), os.path.join(OUT, 'configs', 'gw_grip_hold.ltx'))


def take(tex, seen):
    if tex in seen:
        return
    seen.add(tex)
    for ext in ('.dds', '.thm'):
        s, d = (os.path.join(b, 'textures', *tex.split('\\')) + ext for b in (GW, OUT))
        if os.path.exists(s):
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy(s, d)
            if ext == '.thm':
                for t in re.findall(rb'wpn\\[\w\\#\-.]+', open(s, 'rb').read()):
                    take(t.decode(), seen)
                    take(t.decode() + '#', seen)


seen = set()
for mesh in {a for a, _ in SHOW.values()}:
    s, d = (os.path.join(b, 'meshes', 'dynamics', 'weapons', 'wpn_addon_world_models', mesh + '.ogf') for b in (GW, OUT))
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copy(s, d)
    for t in re.findall(rb'wpn\\[\w\\\-.]+(?=\0models)', open(s, 'rb').read()):
        take(t.decode(), seen)
print('gen_gw_mods: textures', sorted(seen))
rus, eng = [], []
for n, (slot_, cls, cost, weight, eff, r, e) in M.items():
    sec = 'gw_mod_' + n
    x, y = where[n]
    ltx += ['', '[%s]:identity_immunities' % sec, 'GroupControlSection = spawn_group', 'discovery_dependency =',
            '$spawn = "weapons\\addons\\%s"' % sec, 'class = II_ATTCH', 'cform = skeleton', 'visual = ' + (r'dynamics\weapons\wpn_addon_world_models\%s.ogf' % SHOW[n][0] if n in SHOW else VISUAL[slot_]),
            'inv_name = st_' + sec, 'inv_name_short = st_' + sec, 'description = st_%s_descr' % sec, 'slot = -1', 'cost = %d' % cost,
            'inv_weight = %g' % weight, 'inv_grid_width = 1', 'inv_grid_height = 1', 'inv_grid_x = %d' % x, 'inv_grid_y = %d' % y,
            'icons_texture = ui\\ui_icon_gw_mods', 'inv_scale = 2', 'kind = w_misc',
            'gw_mod_slot = ' + slot_, 'gw_mod_for = ' + cls]
    if n in SHOW:
        ltx += [r'gw_mod_visual = dynamics\weapons\wpn_addon_world_models\%s' % SHOW[n][0], 'gw_mod_visual_scale = %g' % SHOW[n][1]]
        if slot_ == 'grip': ltx.append('gw_mod_hold = %d' % HOLD.get(n, 1))
    for k, v in eff.items():
        ltx.append('gw_mod_%s = %s' % ('hide_flash' if k == 'flash' else k, 'true' if k == 'flash' else '%g' % v))
    for lang, name, out in ((0, r, rus), (1, e, eng)):
        d = WHERE[slot_][lang]
        for k, v in eff.items():
            if k == 'flash':
                d += '\\n%c[255,120,200,120] ' + ('Скрывает вспышку выстрела' if not lang else 'Hides the muzzle flash')
            else:
                good = (v < 1) == (k in ('vert', 'horz', 'shake', 'aim_time', 'spread'))
                d += '\\n%%c[255,%s] %s: %+d%%' % ('120,200,120' if good else '210,110,90', EFFECT[k][lang], round((v - 1) * 100))
        out += ['\t<string id="st_%s">' % sec, '\t\t<text>%s</text>' % name, '\t</string>',
                '\t<string id="st_%s_descr">' % sec, '\t\t<text>%s</text>' % d, '\t</string>']
UI = {'gw_inv_bag': ('Рюкзак', 'Backpack'), 'gw_inv_belt': ('Артефакты', 'Artefacts'),
      'gw_inv_cell_scope': ('Прицел', 'Sight'), 'gw_inv_cell_muzzle': ('Дуло', 'Muzzle'), 'gw_inv_cell_grip': ('Рукоятка', 'Grip'),
      'gw_inv_cell_magazine': ('Магазин', 'Magazine'), 'gw_inv_cell_stock': ('Приклад', 'Stock'),
      'gw_inv_detach_hint': ('%c[255,150,150,150]Правая кнопка мыши: снять', '%c[255,150,150,150]Right click: detach'),
      'gw_inv_attach_hint': ('%c[255,150,150,150]Пусто. Перетащите сюда подходящий модуль', '%c[255,150,150,150]Empty. Drag a fitting part here'),
      'gw_mod_attach_to': ('Поставить на', 'Attach to'), 'gw_mod_detach': ('Снять:', 'Detach:'),
      'gw_mod_installed': ('\\n \\n%c[255,220,190,120] Модули:%c[default]', '\\n \\n%c[255,220,190,120] Modules:%c[default]')}
for k, (r, e) in UI.items():
    rus += ['\t<string id="%s">' % k, '\t\t<text>%s</text>' % r, '\t</string>']
    eng += ['\t<string id="%s">' % k, '\t\t<text>%s</text>' % e, '\t</string>']
write('configs/gw_weapon_mods.ltx', ltx)
write('configs/mod_system_gw_weapon_mods.ltx', ['#include "gw_weapon_mods.ltx"'])
for lang, lines in (('rus', rus), ('eng', eng)):
    write('configs/text/%s/gw_weapon_mods.xml' % lang, ['<?xml version="1.0" encoding="windows-1251"?>', '<string_table>'] + lines + ['</string_table>'])

# every trader of the war buys and sells them; those who stock sights also carry a few
names = ['gw_mod_' + n for n in M]
write('configs/misc/trade/profiles/modded/weapon_addons_modded.ltx',
      ['; Weapon modules (gen_gw_mods.py)', '[buy_weapon_addons_modded]'] + ['%-24s = 0.2, 0.2' % n for n in names] +
      ['', '[sell_weapon_addons_modded]'] + ['%-24s = 2, 3' % n for n in names])
traders = 0
for f in sorted(glob.glob(os.path.join(STCOP, 'configs', 'misc', 'trade', 'trade_*.ltx'))):
    t = open(f, encoding='cp1251', errors='replace').read()
    if not re.search(r'^(sil_|kobra|eotech|ekp)', t, re.M):
        continue
    assert '[supplies_generic]' in t, f
    traders += 1
    base = os.path.splitext(os.path.basename(f))[0]
    write('configs/misc/trade/mod_%s_gw_mods.ltx' % base,
          ['![supplies_generic]'] + ['%-24s = 1, %s' % (n, '0.35' if '_eq_' in n else '0.6') for n in names])
print('gen_gw_mods: %d modules, %d guns, %d traders' % (len(M), len(guns), traders))
atlas.save(os.path.join(HERE, 'out', 'gw_mods_preview.png'))
