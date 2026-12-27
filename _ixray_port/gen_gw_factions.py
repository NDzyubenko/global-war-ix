# Factions that are not from S.T.A.L.K.E.R. leave the war, "Varyagi" become the Ward (Varta), "IRG" become the Spark (Iskra).
# Works on the built layers in place; run again it changes nothing. The configs that only describe the removed factions
# (looks, squads, voices) stay: nobody asks for them, the scripts' lists (gw_war_core) don't have these factions.
# usage: gen_gw_factions.py <ixr_addons folder>
import os, re, sys

ADDONS = sys.argv[1]
WAR, STCOP = (os.path.join(ADDONS, d, 'configs') for d in ('05_gw_war', '20_gw_stcop'))
GONE = 'slizni velhan posleduden angel dead kontrol deathsquadron apocalypse alfa veter vgr fantom mirotvorec'.split()
ANY = '(?:%s)' % '|'.join(GONE)

# who holds the points of the removed factions at the start
NEW = {
    'army': 'agr_army_hq agr_armybase agr_east_enter_armyabse agr_peace_atom agr_u_bandits pri_laundry pri_laundry_backpart pri_laundry_land '
            'pri_laundry_main jup_vertol pre_baza1 pre_baza2 pre_stat pre_unbase pre_master_roman jup_yard_yanov',
    'stalker': 'agr_fabric agr_camp_v_fabric agr_east_enter_fabric agr_perron agr_west_enter_fabric jup_yanov jup_yanov_main_enter jup_yanov_rels trc_main_camp',
    'monolith': 'bun_main_pult rad2_prip_teleport rad_antenna_monolith rad_antenna_patrol rad_entrance rad_new_base rad_vhod hos_down_enter hos_enter_above '
                'hos_main hos_up_enter pri_kino pri_kino_build pri_riverport pri_riverpost pas_central_hall pas_main_hall lim_electro lim_north_base',
    'zombied': 'cit_school cit_school_fortrees',
    'csky': 'mar_boat_station jup_south_bunker',
    'bandit': 'dar_angar val_bar_arbuz val_vhod_zavod val_zavod lim_construction lim_construction_fortrees',
    'killer': 'jup_alternate_enter_factory jup_cross_factory jup_factory jup_factory_enter jup_factory_hellicopter jup_factory_main_enter jup_factory_main_yard',
}
OWNER = {p: f for f, points in NEW.items() for p in points.split()}
TWO = 'agr_army_hq agr_fabric jup_factory hos_main lim_construction val_zavod jup_yanov jup_south_bunker cit_school pri_laundry_main'.split()  # former capitals


def read(p):
    b = open(p, 'rb').read()
    for enc in ('utf-8', 'cp1251'):
        try:
            return b.decode(enc), enc, b
        except UnicodeDecodeError:
            pass
    return b.decode('cp1251', 'replace'), None, b


def change(p, f):
    s, enc, old = read(p)
    if not enc:
        raise SystemExit('unknown encoding: ' + p)
    new = f(s).encode(enc)
    if new != old:
        open(p, 'wb').write(new)
    return new != old


def files(*roots):
    for r in roots:
        for d, _, names in os.walk(r):
            for n in names:
                yield os.path.join(d, n)


# ---- the points
def points(s):
    nl = '\r\n' if '\r\n' in s else '\n'
    out, name, lines = [], None, []

    def close():
        kept = [l for l in lines if not re.search(r',\s*%s\s*(;.*)?$' % ANY, l)]
        if len(kept) < len(lines) and not any('=' in l.split(';')[0] for l in kept):
            f = OWNER.get(name)
            if not f:
                raise SystemExit('gen_gw_factions: nobody for ' + name)
            kept.insert(0, '        %s_sim_squad_advanced = %d, %s' % (f, 2 if name in TWO else 1, f))
        out.extend(kept)
    for l in s.split(nl):
        m = re.match(r'\s*\[([^\]]+)\]', l)
        if m:
            close()
            out.append(l)
            name, lines = m[1], []
        else:
            lines.append(l)
    close()
    return nl.join(out)


sims = os.path.join(WAR, 'misc', 'simulations')
for n in ('default.ltx', 'default_custom.ltx'):
    if os.path.exists(os.path.join(sims, n)):
        change(os.path.join(sims, n), points)
starts = os.path.join(WAR, 'plugins', 'new_game_start_locations')
for d in (sims, starts):
    for f in GONE:
        p = os.path.join(d, 'vs_%s.ltx' % f)
        if os.path.exists(p):
            os.remove(p)
for p in files(starts):
    change(p, lambda s: re.sub(r'(?ms)^\[%s\].*?(?=^\[|\Z)' % ANY, '', s))

# ---- mutants took the zombied for one of theirs (species "zombie"); as "human" they fight each other
for c in (WAR, STCOP):
    p = os.path.join(c, 'creatures', 'm_stalker_zombied.ltx')
    if os.path.exists(p):
        change(p, lambda s: re.sub(r'(?m)^([ \t]*species[ \t]*=[ \t]*)zombie\b', r'\1human', s))

# ---- goods: no gear of the removed factions and no bolts in trade, stashes, loot and at the start
GEAR = re.compile(r'(?m)^[ \t]*(?:leader_(?:azazel_)?)?%s_\w*(?:outfit|helm|patch)\w*[ \t]*(?:=[^\r\n]*)?\r?\n' % ANY)
BOLT = re.compile(r'(?m)^[ \t]*(?:bolt|bolt_bag|bolt_bag_one)[ \t]*(?:=[^\r\n]*)?\r?\n')
for c in (WAR, STCOP):
    goods = [p for p in files(os.path.join(c, 'misc', 'trade')) if p.endswith('.ltx')]
    goods += [os.path.join(c, 'plugins', n + '.ltx') for n in ('coc_treasure_manager', 'faction_loadouts', 'new_game_loadouts', 'itms_manager')]
    goods += [os.path.join(c, 'misc', 'death_generic.ltx')]
    for p in goods:
        if os.path.exists(p):
            change(p, lambda s: BOLT.sub('', GEAR.sub('', s)))
    p = os.path.join(c, 'plugins', 'new_game_loadouts.ltx')
    if os.path.exists(p):                        # five bolts of a crossbow nobody has
        change(p, lambda s: re.sub(r'(?m)^ammo_bolt[ \t]*=[^\r\n]*\r?\n', '', s))

# ---- names
RUS = [
    (r'Бронекостюм «Varyag-(\d)»', r'Бронекостюм «Варта-\1»'), (r'Varyag-(\d)', r'«Варта-\1»'),
    (r'Был взят Варяг УП-1', 'За основу взят УП-1 «Варты»'), (r'только лучшие из Варяг', 'только лучшие бойцы «Варты»'), (r'непобедимый варяг', 'непобедимый боец «Варты»'),
    (r'Варяги 2', 'Варта 2'), (r'против варягов', 'против «Варты»'), (r'варягов дофига', 'вартовых дофига'),
    (r'Здорово, Варяг', 'Здорово, вартовой'),
    (r'«Варяг»', '«Варта»'), (r'«?Варягов»?', '«Варты»'), (r'«Варяги»', '«Варта»'), (r'Варяги', '«Варта»'),
    (r'\bваряга\b', 'вартового'), (r'\bваряги\b', 'вартовые'), (r'\bварягов\b', 'вартовых'), (r'\bваряг\b', 'вартовой'),
    (r'((?:группировк|организаци)\w* )«?ИИГ»?', r'\1«Искра»'), (r'«ИИГ»:', '«Искра»:'), (r'((?:против|[Кк]уртка|[Кк]омбинезон|[Бб]ронекостюм|[Ээ]кзоскелет|подразделений|отря\w+) )«?ИИГ»?', r'\1«Искры»'),
    (r'«?ИИГ»?', '«Искра»'),
]
ENG = [
    (r'Varyag-(\d)', r'Ward-\1'), (r'the Varangians|Varangians|Varangian|Varyags?', 'Ward'), (r'\b(?:ISG|IRG)\b', 'Spark'),
]
VARTA = {
    'rus': '«Варта» — силовая структура, которая взялась навести в Зоне порядок: блокпосты, патрули, проверки и охрана научных объектов. Дисциплина, единая форма '
           'и хорошее снабжение делают её бойцов серьёзной силой, а договариваться с теми, кто живёт не по её правилам, «Варта» не любит. Вольные сталкеры видят в ней '
           'оккупантов, учёные — единственную защиту. Девиз группировки: «Порядок там, где мы».',
    'eng': '«Ward» is an armed force that has come to bring order to the Zone: checkpoints, patrols, searches and the protection of scientific sites. Discipline, uniform '
           'gear and good supplies make its fighters a serious power, and those who live by other rules get no bargains. Free stalkers see invaders in it, scientists see '
           'their only shield. Motto: «Order is where we are».'}
ISKRA = {
    'rus': '«Искра» — группировка идейных сталкеров, которые верят, что Зона не катастрофа, а ключ к будущему человечества. Они изучают аномалии, собирают запрещённые данные '
           'и не позволят никому запереть Зону за забором или уничтожить её. Бойцов у «Искры» немного, зато они хорошо снаряжены и знают, ради чего рискуют. '
           'С «Вартой» отношения напряжённые: одни хотят Зону охранять, другие — раскрыть.',
    'eng': '«Spark» is a faction of stalkers with an idea: the Zone is not a disaster but a key to the future of mankind. They study anomalies, collect forbidden data and will '
           'let nobody lock the Zone behind a fence or destroy it. The Spark has few fighters, but they are well equipped and know what they risk their lives for. '
           'Relations with the Ward are tense: one wants to guard the Zone, the other wants to unlock it.'}
STORY = {                                        # what the leader tells, the old one was about the UN
    'leader_isg_story_21': 'Мы называем себя «Искрой». Начинали как горстка сталкеров и учёных, которым надоело смотреть, как Зону растаскивают на трофеи.',
    'leader_isg_story_23': 'Первые вылазки закончились плохо: проводников у нас не было, а верить местным мы не умели. Уцелела половина отряда, зато данные, что мы вынесли, стоили того.',
    'leader_isg_story_25': 'Потом за нами стали охотиться все, кому выгоден забор вокруг Зоны. Пришлось научиться воевать. Теперь у нас есть база, снаряжение и люди, которые знают, за что стоят.',
    'leader_isg_story_201': 'Мы собираем всё, что Зона о себе рассказывает: образцы, замеры, записи старых лабораторий.',
    'leader_isg_story_203': 'Зона — не болезнь, которую надо вылечить. Это дверь. И мы хотим знать, что за ней, раньше, чем её заварят наглухо.',
    'leader_isg_story_205': 'Где-то в Зоне остались документы, которые объяснят, с чего всё началось. Найдём их, и никто уже не скажет, что мы гонялись за сказкой.',
    'leader_isg_story_2001': 'Раньше я сидел в кабинете, подписывал бумаги и решал, кому можно знать про Зону, а кому нельзя.',
    'leader_isg_story_2003': 'Однажды мне на стол легла папка, которую велели сжечь. Я прочитал её, собрал вещи и через неделю был здесь.',
}
# messages of the network that talk about the removed factions: another message of the same author is shown instead
TALK = ('custom_string_', 'st_bandit_dialog_', 'st_cs_pda_msg_', 'st_military_dialog_', 'st_svoboda_msg_', 'st_dolg_msg_', 'st_yantar_science_', 'st_mercenary_dialog_',
        'st_monolith_msg_', 'st_dark_stalkers_', 'st_renegade_dialog_', 'st_varyagi_msg_', 'st_osoznanie_msg_', 'st_hunters_', 'st_yuriy_semetskiy_death_')
OLD = re.compile(r'[Сс]лизн[яиеюё]\w*|\bХан[ыо]\w*|Ханам|Последн\w+ [Дд]н|Падши\w+ [Аа]нг|«Мертвец|[Кк]онтрол[ья]»|ЧВК|Эскадрон|Апокалипсис|Альфа|«Вет(?:ер|ра)»|В\.\s?Г\.\s?Р|Фантомы|«Фантом|[Мм]иротвор')
STRING = re.compile(r'(<string id="([^"]+)">\s*<text>)(.*?)(</text>)', re.S)


def names(s, table):
    for a, b in table:
        s = re.sub(a, b, s)
    return s


def texts(p, table, lang):
    def f(s):
        s = names(s, table)
        found = {m[2]: m[3] for m in STRING.finditer(s)}
        clean = {t: [k for k in found if k.startswith(t) and not OLD.search(found[k])] for t in TALK}

        def one(m):
            i, body = m[2], m[3]
            if lang == 'rus' and i in STORY:
                body = STORY[i]
            elif i in ('st_faction_varyag_desc', 'st_faction_isg_desc'):
                d = (VARTA if 'varyag' in i else ISKRA)[lang]
                k = re.search(r'\\n\s*\\n%c.*$|\s*\\n[^\\]*\\n%c.*$', body, re.S)
                head = re.match(r'%c\[[^\]]*\]', body)
                body = (head[0] if head else '') + d + (k[0] if k else '')
            elif lang == 'rus' and i == 'actor' and 'Контроль' in body:
                body = 'Вы'
            elif lang == 'rus' and i.startswith(TALK) and OLD.search(body):
                t = next(t for t in TALK if i.startswith(t))
                if clean[t]:
                    body = found[clean[t][sum(map(ord, i)) % len(clean[t])]]
            return m[1] + body + m[4]
        return STRING.sub(one, s)
    change(p, f)


n = 0
for lang, table in (('rus', RUS), ('eng', RUS + ENG)):
    for layer in sorted(os.listdir(ADDONS)):
        # 00 is IX itself, 15 holds links to the original weapon pack
        if layer.startswith(('00_', '15_')):
            continue
        d = os.path.join(ADDONS, layer, 'configs', 'text', lang)
        for p in files(d) if os.path.isdir(d) else ():
            if p.endswith('.xml') and 'snames' not in p:
                texts(p, table, lang)
                n += 1
change(os.path.join(WAR, 'gameplay', 'dialogs_varyag.xml'), lambda s: names(s, RUS))


def editor(s):                                   # names and descriptions of the faction editor; spaces are written as _
    for f, rus, eng, d in (('varyag', '«Варта»', '«Ward»', VARTA), ('isg', '«Искра»', '«Spark»', ISKRA)):
        def section(m):
            t = m[0]
            for key, v in (('name_rus', rus), ('name_eng', eng), ('descr_rus', d['rus']), ('descr_eng', d['eng'])):
                old = re.search(r'(?m)^([ \t]*%s[ \t]*=[ \t]*)([^\r\n]*)' % key, t)
                # a name the player has given stays
                if old and re.search('ИИГ|Варяг|IRG|ISG|Varangian|Международн', old[2]):
                    t = t[:old.start(2)] + v.replace(', ', ',_').replace(' ', '_').replace(',_', ', _') + t[old.end(2):]
            return t
        s = re.sub(r'(?ms)^\[%s\].*?(?=^\[|\Z)' % f, section, s, count=1)
    return s


for f in ('faction_editor_config.ltx', 'faction_editor_config.write.ltx', 'faction_editor_default_config.ltx'):
    if os.path.exists(os.path.join(WAR, f)):
        change(os.path.join(WAR, f), editor)
left = [p for p in files(os.path.join(WAR, 'text')) if re.search('ИИГ|[Вв]аряг', read(p)[0])]
if left:
    raise SystemExit('gen_gw_factions: old names left in ' + ', '.join(left))

# ---- patches: the player's pictures under the old names
from PIL import Image
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'faction_patches')
for name, big, small in (('iskra', 'Classic/isg', 'isg_patch'), ('varta', 'GWD/varyag', 'varyag_patch')):
    im = Image.open(os.path.join(here, name + '.png')).convert('RGBA')
    im = im.crop(im.getchannel('A').getbbox())
    for size, path in ((512, 'ui/icons/patches/' + big), (64, 'ui/ui_icon_equipment/items/patches/' + small)):
        k = (size - 4) / max(im.size)
        pic = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        out = Image.new('RGBA', (size, size), pic.getpixel((pic.width // 2, 2))[:3] + (0,))
        out.paste(pic, ((size - pic.width) // 2, (size - pic.height) // 2))
        p = os.path.join(ADDONS, '12_ix_ui', 'textures', *path.split('/')) + '.dds'
        os.makedirs(os.path.dirname(p), exist_ok=True)
        out.save(p)
print('gen_gw_factions: %d factions removed, %d text files' % (len(GONE), n))
