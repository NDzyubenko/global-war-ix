# Which GW scripts with real edits can go back to IX: none of GW's changed or added functions
# touch the war (war words, GW-only scripts), and no other GW script calls a function GW added.
import re, os, sys
sys.argv = ['x']
src = open('tools/script_funcdiff.py').read().split('out = []')[0]
exec(src)
WAR_SCRIPTS = set('''_g utils ui_mm_faction_select sim_squad_scripted xr_effects xr_conditions game_relations gulag_general
dialogs smart_terrain dynamic_news_manager xr_gulag xr_statistic axr_main axr_main_options bind_stalker pda sim_board
simulation_objects sim_objects se_stalker se_item safe_release_manager release_body_manager azazel_mode ui_pda_contacts_tab
ui_pda_relations_tab task_functor task_status_functor task_manager axr_task_manager death_manager itms_manager ui_itm_repair
ui_itm_backpack ui_mutant_loot actor_menu actor_menu_inventory ui_main_menu ui_load_dialog ui_save_dialog alife_storage_manager
db xr_logic news_manager dynamic_news_helper bind_trader mob_trade trade_manager axr_trade_manager coc_treasure_manager
axr_companions dialogs_axr_companion fast_travel ui_sr_teleport class_registrator se_actor stpk_utils ui_mm_opt_main
ui_mm_opt_video ui_mm_opt_controls ui_mm_opt_gameplay ui_mm_opt_sound inventory_upgrades level_weathers'''.split())
WAR_WORDS = re.compile(r'sim_board|sim_squad|smart_terrain|owning_faction|game_relations|xr_statistic|faction|leader|capture|territor|\bwar\b|gw_|azazel|ironman|squad_|community', re.I)
GW = 'D:/Games/Global War/gamedata/scripts'
gw_only = [f[:-7] for f in os.listdir(GW) if f.endswith('.script') and not os.path.exists(os.path.join(IX, f)) and not os.path.exists(os.path.join(IXB, f))]
gw_only_re = re.compile(r'\b(' + '|'.join(map(re.escape, gw_only)) + r')\s*\.')
alltext = {f: open(os.path.join(GW, f), encoding='cp1251', errors='replace').read() for f in os.listdir(GW) if f.endswith('.script')}
def raw(p):
    s = open(p, encoding='cp1251', errors='replace').read()
    return {m.group(1): m.group(0) for m in re.finditer(r'(?ms)^(?:local\s+)?function\s+([\w.:]+)\s*\(.*?^end\b', s)}
LIT = re.compile(r'"([A-Za-z_][\w.]{3,})"')
ix_text = ''
for d in (IX, IXB):
    for f in os.listdir(d):
        if f.endswith('.script'): ix_text += open(os.path.join(d, f), encoding='latin-1').read()
ix_lits = set(LIT.findall(ix_text))
gw_lits = {}
for f, t in alltext.items():
    for l in set(LIT.findall(t)): gw_lits.setdefault(l, set()).add(f)
def defined_in(path):
    t = open(path, encoding='latin-1').read()
    return set(re.findall(r'(?m)^\s*function\s+(?:[\w]+\.)?(\w+)\s*\(', t)) | set(re.findall(r'(?m)^\s*(\w+)\s*=', t))
_defs = {}
def missing_calls(text):
    # IX code calling mod.fn where GW's mod (which wins in the build) has no fn
    for mod, fn in set(re.findall(r'\b(\w+)\.(\w+)\s*\(', text)):
        gp = os.path.join(GW, mod + '.script')
        if not os.path.exists(gp): continue
        if mod not in _defs: _defs[mod] = defined_in(gp)
        if fn not in _defs[mod]: return mod + '.' + fn
    return ''
def new_literals(gw_body, ix_body):
    # a string GW added that IX never uses and another GW script also uses: a callback, an option, a key
    have = set(LIT.findall(ix_body))
    for l in LIT.findall(gw_body):
        if l not in have and l not in ix_lits and len(gw_lits.get(l, ())) > 1: return l
    return ''
res = {'ix': [], 'gw_war_list': [], 'gw_mixed': []}
for line in open('out/script_funcdiff.tsv'):
    p = line.rstrip('\n').split('\t'); f = p[0]; mod = f[:-7]
    if p[1] == '+0' and p[3] == '~0': continue
    if mod in WAR_SCRIPTS: res['gw_war_list'].append(f); continue
    o = os.path.join(IX, f) if os.path.exists(os.path.join(IX, f)) else os.path.join(IXB, f)
    g, i = funcs(os.path.join(GW, f)), funcs(o); rg = raw(os.path.join(GW, f)); ri = raw(o)
    why = []
    for k in g:
        if k == '<top>': continue
        if k not in i or g[k] != i[k]:
            body = rg.get(k, '')
            if WAR_WORDS.search(body) or gw_only_re.search(body): why.append('war:' + k)
            lit = new_literals(body, ri.get(k, ''))
            if lit: why.append('lit:' + k + ':' + lit)
            if k not in i:
                short = k.split('.')[-1].split(':')[-1]
                users = [x for x, t in alltext.items() if x != f and re.search(r'\b' + re.escape(mod) + r'\s*\.\s*' + re.escape(short) + r'\b', t)]
                if users: why.append('used:' + k + '<-' + users[0])
    missing = missing_calls(open(o, encoding='latin-1').read())
    if missing: why.append('ixcalls:' + missing)
    if why: res['gw_mixed'].append(f + ' ' + ' '.join(why[:4]))
    else: res['ix'].append(f)
for k, v in res.items():
    print(f'== {k} {len(v)}')
    print('\n'.join(v) if k == 'gw_mixed' else ' '.join(v))
