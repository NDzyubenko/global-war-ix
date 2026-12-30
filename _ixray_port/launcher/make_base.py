"""The whole game for the launcher's repair: every file with its sum, all of them packed into parts for a GitHub release.
usage: make_base.py <game folder> <version> <out> [--list] [--add <folder>] [--url https://github.com/NDzyubenko/global-war-ix-files/releases/download/base-<version>/]
  --add    files that go over those of the game or are missing there (runtime of VC++, default options)
  --list   only count and sum, writes <out>/list.json, packs nothing
Out: base_<version>_NN.pack (each file packed by itself, so that the launcher can take one file out of the middle),
     base_<version>.txt.gz (the list), base.json (goes into update.json by make_update.py --base).
The game folder is only read. Run it on a clean game: what lies there is what players will be given."""
import sys, os, re, json, zlib, gzip, hashlib, collections, argparse, time
from concurrent.futures import ProcessPoolExecutor

PART = 1900 * 10**6                                         # GitHub: a file must be under 2 GiB
TOP = ('bin/', 'docs/', 'gamedata/')
ALONE = ('fsgame.ltx', 'engine_external.ltx', '.xrignore')                    # the launcher itself comes with the updates
# files that the player or the game changes: brought back when lost, never "mended"
SOFT = re.compile(r'^(fsgame\.ltx|engine_external\.ltx|\.xrignore|bin/alsoft\.ini|gamedata/configs/('
                  r'axr_options\.ltx|alife\.ltx|localization\.ltx|faction_editor_(?!default_config\.ltx)[^/]*\.ltx|warfare_presets/.*|'
                  r'misc/simulations/default_custom\.ltx|misc/simulation_objects_props_custom\.ltx|creatures/game_relations_custom\.ltx|misc/(armament|squad_descr)/custom/.*))$')
SKIP = re.compile(r'(\.pdb|\.gwnew|\.gwold|\.bak|\.orig|\.log|\.mdmp|\.py|/thumbs\.db|/desktop\.ini|/build\.prj|/level_stat\.tga|\.write\.ltx)$|^docs/files_from\.json$')
PACKED = ('.ogg', '.ogm', '.jpg', '.png', '.zip')
long = (lambda p: '\\\\?\\' + os.path.abspath(p)) if os.name == 'nt' else os.path.abspath


def files(game):
    for d, dirs, names in os.walk(long(game)):
        dirs.sort()
        for n in sorted(names):
            full = os.path.join(d, n); rel = os.path.relpath(full, long(game)).replace('\\', '/'); low = rel.lower()
            if (low.startswith(TOP) or low in ALONE) and not SKIP.search(low):
                yield rel, full


def look(job):
    rel, full = job; h = hashlib.sha256(); n = 0
    with open(full, 'rb') as f:
        while True:
            b = f.read(1 << 20)
            if not b: break
            h.update(b); n += len(b)
    return rel, h.hexdigest(), n


def press(job):
    """packed bytes of one file and 1, or the file as it is and 0"""
    rel, full, sha, size = job
    with open(full, 'rb') as f: b = f.read()
    if len(b) != size or hashlib.sha256(b).hexdigest() != sha: raise SystemExit('changed while packing: ' + rel)
    if rel.lower().endswith(PACKED): return b, 0
    c = zlib.compressobj(6, zlib.DEFLATED, -15); z = c.compress(b) + c.flush()
    return (z, 1) if len(z) < len(b) * 0.97 else (b, 0)


def main():
    a = argparse.ArgumentParser(); a.add_argument('game'); a.add_argument('version'); a.add_argument('out'); a.add_argument('--list', action='store_true'); a.add_argument('--add'); a.add_argument('--url')
    a = a.parse_args(); t = time.time()
    if not re.fullmatch(r'\d+(\.\d+)+', a.version): sys.exit('version: ' + a.version)
    url = a.url or 'https://github.com/NDzyubenko/global-war-ix-files/releases/download/base-%s/' % a.version
    os.makedirs(a.out, exist_ok=True)
    if any(n.endswith('.pack') for n in os.listdir(a.out)): sys.exit('packs are already in ' + a.out)
    game = {rel.lower(): (rel, full) for rel, full in files(a.game)}
    if len(game) != sum(1 for _ in files(a.game)): sys.exit('two names that differ only in case')
    for rel, full in files(a.add) if a.add else (): game[rel.lower()] = (game.get(rel.lower(), (rel,))[0], full); print('added: ' + rel)
    todo = sorted(game.values(), key=lambda x: x[0].lower()); path = dict(todo)
    bad = [r for r in path if re.search(r'[\t\r\n]', r)]
    if bad: sys.exit('strange names: %r' % bad[:5])
    with ProcessPoolExecutor() as pool:
        seen = list(pool.map(look, todo, chunksize=32))
        kinds = collections.Counter()
        for r, _, n in seen: kinds[os.path.splitext(r)[1].lower()] += n
        print('%d files, %.2f GB, %d different, %.0f s' % (len(seen), sum(n for _, _, n in seen) / 1e9, len({h for _, h, _ in seen}), time.time() - t), flush=True)
        print(', '.join('%s %.2f' % (k or '-', v / 1e9) for k, v in kinds.most_common(12)), 'GB'); print('player\'s own:', [r for r in path if SOFT.search(r.lower())])
        if a.list:
            json.dump([[r, h, n] for r, h, n in seen], open(os.path.join(a.out, 'list.json'), 'w'), separators=(',', ':')); return
        first = {}
        for r, h, n in seen: first.setdefault(h, (r, path[r], h, n))
        jobs = list(first.values()); at = {}; parts = []; f = None; pos = 0; raw = 0; wait = collections.deque(); i = 0; load = 0
        while i < len(jobs) or wait:
            while i < len(jobs) and (not wait or (load < 600 * 10**6 and len(wait) < 400)): wait.append((jobs[i], pool.submit(press, jobs[i]))); load += jobs[i][3]; i += 1
            j, r = wait.popleft(); b, kind = r.result(); load -= j[3]
            if f is None or pos + len(b) > PART and pos:
                if f: f.close(); parts[-1][1] = pos
                parts.append(['base_%s_%02d.pack' % (a.version, len(parts) + 1), 0]); f = open(os.path.join(a.out, parts[-1][0]), 'wb'); pos = 0
                print('%s, %.1f GB read, %.0f s' % (parts[-1][0], raw / 1e9, time.time() - t), flush=True)
            f.write(b); at[j[2]] = (len(parts) - 1, pos, len(b), kind); pos += len(b); raw += j[3]
        f.close(); parts[-1][1] = pos
    lines = ['gwbase 1'] + ['P\t%s%s\t%d' % (url, n, s) for n, s in parts]
    for r, h, n in seen: k, o, c, kind = at[h]; lines.append('F\t%s\t%s\t%d\t%d\t%d\t%d\t%d' % (r, h, n, k, o, c, kind + 2 * bool(SOFT.search(r.lower()))))
    name = 'base_%s.txt.gz' % a.version; b = gzip.compress(('\n'.join(lines) + '\n').encode(), 9, mtime=0)
    open(os.path.join(a.out, name), 'wb').write(b)
    json.dump(dict(version=a.version, url=url + name, size=len(b), sha256=hashlib.sha256(b).hexdigest()), open(os.path.join(a.out, 'base.json'), 'w'), indent=1)
    print('%d parts, %.2f GB, %.0f s' % (len(parts), sum(s for _, s in parts) / 1e9, time.time() - t))


if __name__ == '__main__':
    main()
