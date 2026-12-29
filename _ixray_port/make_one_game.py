# One game instead of a base with addon layers: everything of ixr_addons goes into gamedata as the engine would mount it
# (a file of a later layer replaces the earlier one), the menu gets the settings of the picture, bin gets the new engine.
# The source game is only read. Files are copied, not linked: a change in one game never reaches the other.
# usage: python make_one_game.py <game with ixr_addons> <new empty dir> [--update DIR] [--engine DIR] [--profile] [--check]
#   --update   DIR\ixr_addons\<layer>\...: newer files of layers; DIR\drop.txt: files of layers that are gone ("layer/path")
#   --engine   exe and dll to put over bin
#   --profile  take settings and saves of the player along (never for a game that goes to others)
#   --check    count and compare only, copy nothing
import argparse, collections, json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

SKIP_LAYERS = {'59_gw_weather_test'}
a = argparse.ArgumentParser()
a.add_argument('src'); a.add_argument('out'); a.add_argument('--update'); a.add_argument('--engine')
a.add_argument('--profile', action='store_true'); a.add_argument('--check', action='store_true')
a = a.parse_args()
long = (lambda p: '\\\\?\\' + os.path.abspath(p)) if os.name == 'nt' else os.path.abspath


def walk(top):
    top = long(top)
    for d, dirs, files in os.walk(top):
        for f in files:
            p = os.path.join(d, f)
            yield os.path.relpath(p, top).replace('\\', '/'), p


# the engine does not see files whose path has one of these in it
ignore = [l.strip() for l in open(os.path.join(a.src, '.xrignore'), encoding='utf-8-sig') if l.strip() and not l.startswith('#')]


def seen(path):
    return not any(i in path for i in ignore)


game = {}      # path in lower case: (path, file, where from)
stats = collections.OrderedDict()


def take(rel, file, layer):
    old = game.get(rel.lower())
    # one spelling of the folders: the first one
    game[rel.lower()] = (old[0] if old else rel, file, layer)
    s = stats.setdefault(layer, [0, 0])
    s[0] += 1
    s[1] += old is not None and old[2] != layer


for rel, p in walk(os.path.join(a.src, 'gamedata')):
    if seen('/gamedata/' + rel):
        take(rel, p, 'gamedata')

drop = set()
if a.update and os.path.exists(os.path.join(a.update, 'drop.txt')):
    drop = {l.strip().lower() for l in open(os.path.join(a.update, 'drop.txt'), encoding='utf-8-sig') if l.strip()}
unused = set(drop)
addons = os.path.join(a.src, 'ixr_addons')
layers = sorted((d for d in os.listdir(addons) if os.path.isfile(os.path.join(addons, d, 'addon.init'))), key=str.lower)
names = {}
for d in layers:
    init = open(os.path.join(addons, d, 'addon.init'), encoding='utf-8-sig', errors='replace').read()
    if re.search(r'^\s*(script|platform)s?\s*:', init, re.M) or os.path.isdir(os.path.join(addons, d, 'platforms')):
        sys.exit('%s has a start script or files for one platform: this merge does not know them' % d)
    names[(re.findall(r'^\s*name\s*:\s*["\']?([^"\'\r\n#]+)', init, re.M) or [d])[0].strip().lower()] = d
    for dep in re.findall(r'^\s*-\s*["\']?([^"\'\r\n]+)', init, re.M) + re.findall(r'^\s*depends\s*:[ \t]*\[?([^\r\n\]]+)', init, re.M):
        for one in dep.split(','):
            one = one.strip(' "\'').lower()
            if one and one not in names:
                sys.exit('%s waits for %s, which comes later: the order of layers is not the order of names' % (d, one))
    if d in SKIP_LAYERS:
        continue
    files = {r.lower(): (r, p) for r, p in walk(os.path.join(addons, d)) if seen('/ixr_addons/%s/%s' % (d, r))}
    newer = os.path.join(a.update or '', 'ixr_addons', d)
    if a.update and os.path.isdir(newer):
        files.update({r.lower(): (r, p) for r, p in walk(newer)})
    for k, (r, p) in sorted(files.items()):
        if '%s/%s' % (d.lower(), k) in drop:
            unused.discard('%s/%s' % (d.lower(), k))
        elif k != 'addon.init':
            take(r, p, d)
if unused:
    sys.exit('not found, so not dropped: %s' % ', '.join(sorted(unused)))

print('%-22s %8s %9s %8s' % ('layer', 'files', 'replaced', 'left'))
left = collections.Counter(v[2] for v in game.values())
for k, (n, r) in stats.items():
    print('%-22s %8d %9d %8d' % (k, n, r, left[k]))
size = sum(os.path.getsize(v[1]) for v in game.values())
print('one gamedata: %d files, %.2f GB' % (len(game), size / 2**30))
if a.check:
    sys.exit()
if os.path.exists(a.out) and os.listdir(a.out):
    sys.exit('%s is not empty' % a.out)

jobs = [(v[1], os.path.join(a.out, 'gamedata', *v[0].split('/'))) for v in game.values()]
for top in ('bin', 'docs'):
    jobs += [(p, os.path.join(a.out, top, *r.split('/'))) for r, p in walk(os.path.join(a.src, top)) if not r.lower().endswith('.pdb')]
jobs += [(long(os.path.join(a.src, f)), os.path.join(a.out, f)) for f in ('fsgame.ltx', 'engine_external.ltx')]
if a.profile:
    jobs += [(p, os.path.join(a.out, 'appdata_ix', *r.split('/'))) for r, p in walk(os.path.join(a.src, 'appdata_ix'))
             if r.lower() == 'user.ltx' or r.lower().startswith('savedgames/')]
jobs = [(s, long(d)) for s, d in jobs]
for d in {os.path.dirname(d) for s, d in jobs}:
    os.makedirs(d, exist_ok=True)


def copy(job):
    shutil.copy2(*job)
    if os.path.getsize(job[0]) != os.path.getsize(job[1]):
        raise SystemExit('copied badly: ' + job[1])


with ThreadPoolExecutor(8) as pool:
    for n, _ in enumerate(pool.map(copy, jobs, chunksize=64), 1):
        if n % 10000 == 0:
            print('  %d of %d' % (n, len(jobs)), flush=True)

if a.engine:
    for f in os.listdir(a.engine):
        if f.lower().endswith(('.exe', '.dll')):
            shutil.copy2(os.path.join(a.engine, f), long(os.path.join(a.out, 'bin', f)))
            print('  engine: ' + f)

# our shaders are in gamedata\shaders now, the old rule would hide them
with open(os.path.join(a.src, '.xrignore'), encoding='utf-8-sig') as f:
    rules = [l for l in f.read().splitlines() if '/gamedata/shaders/' not in l and not l.startswith('# GW shaders')]
with open(os.path.join(a.out, '.xrignore'), 'w', encoding='utf-8', newline='\r\n') as f:
    f.write('\n'.join(rules) + '\n')
os.makedirs(os.path.join(a.out, 'ixr_addons'), exist_ok=True) # empty: for mods of the player
os.makedirs(os.path.join(a.out, 'appdata_ix'), exist_ok=True)

menu = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen_gw_options.py')
subprocess.run([sys.executable, '-B', menu, os.path.join(a.out, 'gamedata')], check=True)
with open(os.path.join(a.out, 'docs', 'files_from.json') if os.path.isdir(os.path.join(a.out, 'docs')) else os.path.join(a.out, 'files_from.json'), 'w') as f:
    json.dump({k: v[2] for k, v in sorted(game.items())}, f, indent=0)
print('done: ' + a.out)
