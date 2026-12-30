"""What changed in the game since the last release: the folder for make_update.py.
usage: collect.py <game folder> <base_<version>.txt.gz> <last update.json> <out folder>
Compares every file with the list of the complete game and the updates after it. Out: layer/..., game/... and remove.json.
Files that the player or the game changes (options, faction editor) are left out."""
import sys, os, json, gzip, shutil
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_base


def main(game, base, last, out):
    if os.path.exists(out): sys.exit(out + ' is there already')
    m = json.load(open(last, encoding='utf-8')); known = {}
    for l in gzip.open(base, 'rt', encoding='utf-8'):
        if l.startswith('F\t'): _, path, sha, size, *_ = l.rstrip('\n').split('\t'); known[path.lower()] = (path, sha)
    place = lambda f: ('gamedata/' if f['root'] == 'layer' else '') + f['path']
    for f in m['files']: known[place(f).lower()] = (place(f), f['sha256'])
    for f in m.get('remove') or []: known.pop(place(f).lower(), None)
    todo = [(r, p) for r, p in make_base.files(game) if not make_base.SOFT.search(r.lower())]; path = dict(todo); there = set(); new = []; total = 0
    with ProcessPoolExecutor() as pool:
        for r, sha, size in pool.map(make_base.look, todo, chunksize=32):
            there.add(r.lower())
            if known.get(r.lower(), (0, 0))[1] != sha: new.append(r); total += size
    new = [r for r in new if r.lower() not in ('gamedata/configs/gw_version.ltx', 'docs/full_version.txt')]   # written by make_update.py, by the installer
    gone = [v[0] for k, v in sorted(known.items()) if k not in there and not make_base.SOFT.search(k) and k.startswith(('gamedata/', 'bin/', 'docs/')) and k not in ('gamedata/configs/gw_version.ltx', 'docs/full_version.txt')]
    if len(gone) > 200: sys.exit('%d files of the game are missing, is it the right folder? For example %s' % (len(gone), gone[:3]))
    cut = lambda r: ('layer', r[9:]) if r.lower().startswith('gamedata/') else ('game', r)
    os.makedirs(out)
    for r in new:
        to = os.path.join(out, *cut(r)[0:1], *cut(r)[1].split('/')); os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copyfile(path[r], to); print('+', r)
    for r in gone: print('-', r)
    json.dump([dict(root=cut(r)[0], path=cut(r)[1]) for r in gone], open(os.path.join(out, 'remove.json'), 'w'))
    print('%d changed or new, %.1f MB; %d gone' % (len(new), total / 1e6, len(gone)))


if __name__ == '__main__': main(*sys.argv[1:])
