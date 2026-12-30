"""An update for the launcher: update.json + gw_update_<version>.zip, both go into one GitHub release with the tag v<version>.

usage: make_update.py <version> <folder> <news.json> <out> [previous update.json] [--base base.json] [--at https://where/the/parts/lie/]
folder: layer/... = files of ixr_addons/90_gw_update (gamedata of the one-piece game), game/bin/..., game/docs/..., game/GlobalWarIX_Launcher.exe
--base: the list of the complete game from make_base.py; without it the one of the previous list stays
news.json: {"rus": [...], "eng": [...]}. A file that did not change since the previous list keeps its old archive."""
import sys, os, json, hashlib, zipfile, datetime
HOME = 'https://github.com/NDzyubenko/global-war-ix/releases/download/'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def main(version, folder, news, out, *more):
    more = list(more); base = None
    if '--base' in more: i = more.index('--base'); base = json.load(open(more[i + 1], encoding='utf-8')); del more[i:i + 2]
    at = None
    if '--at' in more: i = more.index('--at'); at = more[i + 1]; del more[i:i + 2]; assert at.startswith('https://'), at
    prev = more[0] if more else None
    old = json.load(open(prev, encoding='utf-8')) if prev else dict(files=[], packs={}, news=[], remove=[])
    files = {(f['root'], f['path']): f for f in old['files']}
    # the number in the corner of the game's menu
    os.makedirs(os.path.join(folder, 'layer', 'configs'), exist_ok=True)
    open(os.path.join(folder, 'layer', 'configs', 'gw_version.ltx'), 'wb').write(b'[version]\r\nnumber = %s\r\n' % version.encode())
    new = []
    gone = os.path.join(folder, 'remove.json')               # by collect.py
    gone = json.load(open(gone)) if os.path.exists(gone) else []
    for r in gone: files.pop((r['root'], r['path']), None)
    for d, _, fs in os.walk(folder):
        for n in sorted(fs):
            p = os.path.join(d, n)
            if d == folder and n == 'remove.json': continue
            root, path = os.path.relpath(p, folder).replace(os.sep, '/').split('/', 1)
            assert root == 'layer' or root == 'game' and (path.startswith(('bin/', 'docs/')) or path == 'GlobalWarIX_Launcher.exe'), p
            assert path.isascii(), p
            h = sha(p)
            if files.get((root, path), {}).get('sha256') == h: continue
            files[root, path] = dict(root=root, path=path, sha256=h, size=os.path.getsize(p), pack=version)
            new.append((p, root + '/' + path))
    assert new, 'nothing new'
    low = [(r + '/' + p).lower() for r, p in files]
    assert len(set(low)) == len(low), 'the same name in another case'
    os.makedirs(out, exist_ok=True)
    name = 'gw_update_%s.zip' % version
    z = os.path.join(out, name)
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as a:
        for p, n in sorted(new, key=lambda x: x[1]): a.write(p, n)
    assert os.path.getsize(z) < 2 << 30, 'GitHub takes files under 2 GiB'
    packs = dict(old['packs'])
    packs[version] = dict(url='%sv%s/%s' % (HOME, version, name), sha256=sha(z), size=os.path.getsize(z))
    used = {f['pack'] for f in files.values()}
    n = json.load(open(news, encoding='utf-8'))
    assert len(n['rus']) == len(n['eng'])
    m = dict(format=1, version=version, needs='1.2', packs={k: v for k, v in packs.items() if k in used},
             files=sorted(files.values(), key=lambda f: (f['root'], f['path'])), remove=[r for r in old['remove'] + [g for g in gone if g not in old['remove']] if (r['root'], r['path']) not in files],
             news=[dict(version=version, date=datetime.date.today().isoformat(), rus=n['rus'], eng=n['eng'])] + old['news'], launcher=dict(version='1.1', url=HOME.replace('download/', '')))
    if base or old.get('whole'): m['whole'] = dict(base or old['whole'])
    if at: m['whole']['at'] = at
    json.dump(m, open(os.path.join(out, 'update.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(version, len(new), 'new files of', len(files), '%.1f MB' % (os.path.getsize(z) / 1e6))
if __name__ == '__main__': main(*sys.argv[1:])
