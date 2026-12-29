# Update for players of release 1.0: everything that differs between it and the present game, as one layer ixr_addons\90_gw_update
# (it covers all layers of the release, nothing of the player is deleted), with the new engine beside it.
# usage: python make_patch.py <old game with layers, once installed from 1.0> <merged game of make_one_game.py> <update dir of it> <out dir> [--write]
#   without --write: the table and out\review.txt (changed files of the release's own layers, files that are gone); read it first
# The release's file names come from unins000.dat, a file changed after RELEASE counts as changed.
import collections, json, os, re, shutil, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

OLD, NEW, UPDATE, OUT = sys.argv[1:5]
WRITE = '--write' in sys.argv
RELEASE = 1798138200 # 2026-12-24 18:50 UTC, just before the installer was packed (its first .bin is of 18:55); STCoP files of 18:02-18:06 are in it
# overwritten after the install with a file of an older date: found by the NTFS change time over all layers of the release
OVERWRITTEN = {('06_war_core', 'scripts/sim_factions.script')}
LAYER = '90_gw_update'
VERSION = '1.2'
# the game writes these itself: options and editor files of the player
PLAYER = re.compile(r'^configs/(axr_options\.ltx|alife\.ltx|faction_editor_(?!default_config\.ltx).*|warfare_presets/.*|.*localization\.ltx)$', re.I)
HERE = os.path.dirname(os.path.abspath(__file__))
long = (lambda p: '\\\\?\\' + os.path.abspath(p)) if os.name == 'nt' else os.path.abspath

# Inno keeps the log in blocks with a check sum before each: without them no name is cut in two
data, raw, at = open(os.path.join(OLD, 'unins000.dat'), 'rb').read(), b'', 448
parts = []
while at + 12 <= len(data):
    size, inverse = struct.unpack_from('<II', data, at)
    if size != inverse ^ 0xffffffff or not size:
        sys.exit('unins000.dat: no block at %d' % at)
    parts.append(data[at + 12:at + 12 + size])
    at += 12 + size
raw = b''.join(parts)
names = set()
# records: type u16, flags u32, size u32, data; 0x82 is an installed file. A string in the data: 0xFE, minus its size in bytes, UTF-16
at = records = 0
while at + 10 <= len(raw):
    kind, _, size = struct.unpack_from('<HII', raw, at)
    body = raw[at + 10:at + 10 + size]
    if len(body) != size:
        sys.exit('unins000.dat: a record is cut at %d' % at)
    at += 10 + size
    records += 1
    if kind != 0x82 or body[:1] != b'\xfe':
        continue
    length = -struct.unpack_from('<i', body, 1)[0]
    if length <= 0 or 5 + length > size:
        sys.exit('unins000.dat: a bad name before %d' % at)
    p = body[5:5 + length].decode('utf-16-le')
    i = p.lower().find('\\global war ix\\')
    if i >= 0:
        names.add(p[i + 15:].replace('\\', '/').lower().rstrip('/'))
if at != len(raw):
    sys.exit('unins000.dat: %d bytes left over' % (len(raw) - at))
print('records of the log: %d' % records)
released = {n for n in names if n.startswith(('gamedata/', 'ixr_addons/'))}
print('names of the release: %d' % len(released))
if len(released) < 50000:
    sys.exit('too few names: this unins000.dat is not read right')
effective = {} # what a player of 1.0 sees: path in gamedata -> layer
for n in sorted(released):
    if n.startswith('gamedata/'):
        effective.setdefault(n[9:], 'gamedata')
for n in sorted(released): # a later layer wins, the names are in the order of layers
    if n.startswith('ixr_addons/') and n.count('/') >= 2:
        _, layer, rel = n.split('/', 2)
        if rel != 'addon.init':
            effective[rel] = layer

table = json.load(open(os.path.join(NEW, 'docs', 'files_from.json')))
MENU = {'configs/ui/ui_mm_opt.xml', 'configs/ui/ui_mm_opt_16.xml', 'configs/text/rus/gw_options.xml', 'configs/text/eng/gw_options.xml',
        'scripts/ui_mm_opt_main.script', 'scripts/ui_mm_opt_video.script', 'scripts/ui_mm_opt_video_adv.script', 'scripts/ui_mm_opt_gw_color.script'}
# spelling of the paths on the disk
spell = {}
base = long(os.path.join(NEW, 'gamedata'))
for d, _, fs in os.walk(base):
    for f in fs:
        r = os.path.relpath(os.path.join(d, f), base).replace('\\', '/')
        spell[r.lower()] = r

take, review, count = {}, [], collections.defaultdict(lambda: [0, 0])
for rel, layer in table.items():
    if rel in MENU or rel not in spell:
        if rel not in MENU:
            review.append('missing in the merged game\t%s\t%s' % (layer, rel))
        continue
    src = os.path.join(UPDATE, 'ixr_addons', layer, *rel.split('/'))
    fresh = os.path.exists(src)
    if not fresh:
        src = os.path.join(OLD, *(['gamedata'] if layer == 'gamedata' else ['ixr_addons', layer]), *spell[rel].split('/'))
    new_layer = layer != 'gamedata' and int(layer[:2]) >= 45
    if not new_layer:
        changed = fresh or (layer, rel) in OVERWRITTEN or os.path.getmtime(long(src)) > RELEASE
        same_place = effective.get(rel) == layer.lower()
        if not changed and same_place:
            continue
        if PLAYER.match(rel):
            review.append('left out, belongs to the player\t%s\t%s' % (layer, rel))
            continue
        review.append('%s\t%s\t%s' % ('changed' if changed else 'other layer wins (1.0: %s)' % effective.get(rel), layer, rel))
    take[spell[rel]] = src
    count[layer][0] += 1
    count[layer][1] += os.path.getsize(long(src))
for rel, layer in sorted(effective.items()):
    if rel not in table and not re.search(r'(thumbs\.db|build\.prj|\.md)$', rel) and not rel.startswith('shaders/'):
        review.append('gone\t%s\t%s' % (layer, rel))
# work done in the merged game itself after it was put together: a later date than its table of files
MERGED = os.path.getmtime(os.path.join(NEW, 'docs', 'files_from.json')) + 600
menu_later = []
for rel, name in sorted(spell.items()):
    src = os.path.join(NEW, 'gamedata', *name.split('/'))
    if os.path.getmtime(long(src)) <= MERGED:
        continue
    if PLAYER.match(rel) or re.search(r'(\.write\.ltx|\.bak|\.tmp|~)$', rel):
        review.append('left out, later in the merged game\t-\t' + rel)
        continue
    if rel in MENU:
        if not rel.startswith('configs/text/'):
            sys.exit('changed by hand after the merge, put it into gen_gw_options.py: ' + rel)
        menu_later.append((src, name))
    else:
        take[name] = src
        count['merged game, later'][0] += 1
        count['merged game, later'][1] += os.path.getsize(long(src))
    review.append('%s\t-\t%s' % ('later in the merged game' if rel in table else 'new in the merged game', rel))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'review.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(review) + '\n')
for k, (n, s) in sorted(count.items()):
    print('%-22s %7d files %8.1f MB' % (k, n, s / 2**20))
print('all: %d files, %.2f GB; review.txt: %s' % (len(take), sum(c[1] for c in count.values()) / 2**30,
      dict(collections.Counter(r.split('\t')[0].split(' (')[0] for r in review))))
if not WRITE:
    sys.exit()

stage = os.path.join(OUT, 'stage')
if os.path.exists(stage):
    sys.exit(stage + ' exists already')
top = os.path.join(stage, 'ixr_addons', LAYER)
jobs = [(long(s), long(os.path.join(top, *r.split('/')))) for r, s in take.items()]
for d in {os.path.dirname(d) for _, d in jobs} | {long(os.path.join(stage, 'docs')), long(os.path.join(stage, 'bin'))}:
    os.makedirs(d, exist_ok=True)


def copy(j):
    shutil.copy2(*j)
    if os.path.getsize(j[0]) != os.path.getsize(j[1]):
        raise SystemExit('copied badly: ' + j[1])


with ThreadPoolExecutor(8) as pool:
    list(pool.map(copy, jobs, chunksize=32))
# the menu: IX's files as the release has them, patched
for r in ('configs/ui/ui_mm_opt.xml', 'configs/ui/ui_mm_opt_16.xml', 'scripts/ui_mm_opt_main.script', 'scripts/ui_mm_opt_video.script', 'scripts/ui_mm_opt_video_adv.script'):
    d = os.path.join(top, *r.split('/'))
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copyfile(os.path.join(OLD, 'ixr_addons', '12_ix_ui', *r.split('/')), d)
subprocess.run([sys.executable, '-B', os.path.join(HERE, 'gen_gw_options.py'), top], check=True)
for src, name in menu_later:
    shutil.copy2(long(src), long(os.path.join(top, *name.split('/'))))
deps = [re.findall(r'^\s*name\s*:\s*(\S+)', open(os.path.join(OLD, 'ixr_addons', l, 'addon.init'), encoding='utf-8-sig').read(), re.M)[0]
        for l in sorted(os.listdir(os.path.join(OLD, 'ixr_addons'))) if l[:2].isdigit() and int(l[:2]) <= 40]
with open(os.path.join(top, 'addon.init'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('name: gw_update\ndepends:\n' + ''.join('  - %s\n' % d for d in deps))
for f in os.listdir(os.path.join(NEW, 'bin')):
    if f.lower().endswith(('.exe', '.dll')):
        a, b = os.path.join(NEW, 'bin', f), os.path.join(OLD, 'bin', f)
        if not os.path.exists(b) or os.path.getmtime(b) > RELEASE or open(a, 'rb').read() != open(b, 'rb').read():
            shutil.copy2(a, os.path.join(stage, 'bin', f))
shutil.copy2(os.path.join(NEW, 'engine_external.ltx'), stage)
with open(os.path.join(stage, 'docs', 'update_version.txt'), 'w') as f:
    f.write(VERSION)
print('stage ready; layers under it: ' + ', '.join(deps))
