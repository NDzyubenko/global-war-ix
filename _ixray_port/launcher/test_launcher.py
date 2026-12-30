"""Tests of the launcher on made-up game folders with a server on this computer. usage: test_launcher.py <launcher.exe> [mono]"""
import sys, os, subprocess, tempfile, threading, json, hashlib, shutil, http.server, zipfile, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_update, gzip
EXE = os.path.abspath(sys.argv[1]); RUN = sys.argv[2:]
T = tempfile.mkdtemp(prefix='gwl')
SRV = dict(dir='', cut=0, bad=False, log=[], missing=False)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        p = os.path.join(SRV['dir'], os.path.basename(s.path)); SRV['log'].append((os.path.basename(s.path), s.headers.get('Range')))
        if SRV['missing'] or not os.path.exists(p): s.send_error(404); return
        d = open(p, 'rb').read(); a = 0; r = s.headers.get('Range')
        if p.endswith(('.zip', '.pack')) and SRV['bad']: d = d[:-9] + b'x' * 9
        if r:
            a, z = r[6:].split('-'); a = int(a); d = d[:int(z) + 1] if z else d
        s.send_response(206 if r else 200); s.send_header('Content-Length', str(len(d) - a))
        if r: s.send_header('Content-Range', 'bytes %d-%d/%d' % (a, len(d) - 1, len(d)))
        s.end_headers()
        if p.endswith(('.zip', '.pack')) and SRV['cut']: SRV['cut'] -= 1; s.wfile.write(d[a:a + (len(d) - a) // 2]); s.wfile.flush(); s.connection.close(); return
        s.wfile.write(d[a:])
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://127.0.0.1:%d' % srv.server_port
def put(p, b): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
def tree(d):
    r = {}
    for a, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(a, f); q = os.path.relpath(p, d).replace(os.sep, '/')
            if not q.startswith('launcher/'): r[q] = open(p, 'rb').read()
    return r
def go(root, todo, src=None, env=None):
    p = subprocess.run(RUN + [EXE, '/root:' + root, '/source:' + (src or URL), '/do:' + todo], capture_output=True, text=True, timeout=90, env=dict(os.environ, **(env or {})))
    return p.returncode, p.stdout.strip()
def game(name, one=False):
    r = os.path.join(T, name); L = r + ('/gamedata/' if one else '/ixr_addons/90_gw_update/')
    put(r + '/bin/xrEngine.exe', b'old engine'); put(r + '/bin/xrGame.dll', b'old game'); put(r + '/appdata_ix/savedgames/a.scop', b'save'); put(r + '/appdata_ix/user.ltx', b'my')
    for f in ('scripts/gw_language.script', 'scripts/a.script', 'configs/gone.ltx'): put(L + f, b'old ' + f.encode())
    return r, L
os.makedirs(T + '/n'); json.dump(dict(rus=['раз'], eng=['one']), open(T + '/n/n.json', 'w'))
big = os.urandom(3000000)
f1 = {'layer/scripts/a.script': b'a1', 'layer/meshes/big.ogf': big, 'game/bin/xrGame.dll': b'dll1'}
f2 = {'layer/scripts/a.script': b'a2', 'layer/scripts/new.script': b'n2'}
quiet = lambda f, *a: subprocess.run([sys.executable, '-c', 'import sys;sys.path.insert(0,%r);import make_update;make_update.main(*sys.argv[1:])' % os.path.dirname(os.path.abspath(__file__)), *a], check=True, capture_output=True)
for i, f in ((1, f1), (2, f2)):
    for k, v in f.items(): put('%s/s%d/%s' % (T, i, k), v)
quiet(0, '1.2.4', T + '/s1', T + '/n/n.json', T + '/r1')
quiet(0, '1.2.5', T + '/s2', T + '/n/n.json', T + '/r2', T + '/r1/update.json')
shutil.copy(T + '/r1/gw_update_1.2.4.zip', T + '/r2/')
m = json.load(open(T + '/r2/update.json')); m['remove'] = [dict(root='layer', path='configs/gone.ltx')]; json.dump(m, open(T + '/r2/update.json', 'w'))
def want(root, L, *fs):
    t = tree(root)
    for f in fs:
        for k, v in f.items():
            p = os.path.relpath(L, root).replace(os.sep, '/') + '/' + k[6:] if k.startswith('layer/') else k[5:]
            if t.get(p) != v: return False
    return t['appdata_ix/user.ltx'] == b'my' and t['appdata_ix/savedgames/a.scop'] == b'save'
ok = 0; bad = 0
def check(name, c, more=''):
    global ok, bad
    ok += bool(c); bad += not c; print('ok  ' if c else 'BAD ', name, '' if c else more)
def reset(**k): SRV.update(dict(dir=T + '/r1', cut=0, bad=False, missing=False, log=[]), **k)
both = {**f1, **f2}

for one in (False, True):
    n = 'one-piece ' if one else 'layered '
    r, L = game('g%d' % one, one); before = tree(r); reset()
    check(n + 'finds an update', go(r, 'check')[0] == 1); check(n + 'check changes nothing', tree(r) == before)
    x = go(r, 'update'); check(n + 'installs it', x[0] == 0 and want(r, L, f1), x)
    SRV['log'] = []; x = go(r, 'update'); check(n + 'nothing to do the second time', x[0] == 0 and len(SRV['log']) == 1, x)
    SRV['dir'] = T + '/r2'; SRV['log'] = []; mid = tree(r); x = go(r, 'update')
    check(n + 'next one, only the new archive', x[0] == 0 and want(r, L, both) and [a for a, _ in SRV['log']] == ['update.json', 'gw_update_1.2.5.zip'], (x, SRV['log']))
    check(n + 'removes what is gone', not os.path.exists(L + 'configs/gone.ltx'))
    x = go(r, 'back'); check(n + 'back to the version before', x[0] == 0 and tree(r) == mid, x)
    check(n + 'no backup twice', go(r, 'back')[0] == 0 and tree(r) == mid)
r, L = game('jump'); reset(dir=T + '/r2'); before = tree(r); x = go(r, 'update'); check('two versions at once', x[0] == 0 and want(r, L, both), x)
put(L + 'meshes/big.ogf', b'broken'); x = go(r, 'verify'); check('sees a damaged file', x[0] == 1); x = go(r, 'check'); check('a quick check leaves the changed file alone', x[0] == 0, x); x = go(r, 'repair'); check('mends it', x[0] == 0 and want(r, L, both), x)
go(r, 'back'); check('mending keeps the way back', tree(r) == before)
r, L = game('cut'); reset(cut=2); x = go(r, 'update'); check('goes on after a cut', x[0] == 0 and want(r, L, f1) and any(b for _, b in SRV['log']), (x, SRV['log']))
r, L = game('cut9'); reset(cut=99); before = tree(r); x = go(r, 'update'); check('net dead: game untouched', x[0] == 2 and tree(r) == before, x)
SRV['cut'] = 0; SRV['log'] = []; x = go(r, 'update'); check('later goes on from the same place', x[0] == 0 and want(r, L, f1) and SRV['log'][-1][1], (x, SRV['log']))
r, L = game('bad'); reset(bad=True); before = tree(r); x = go(r, 'update'); check('damaged archive refused', x == (2, 'bad_download') and tree(r) == before, x)
r, L = game('off'); before = tree(r); x = go(r, 'check', 'http://127.0.0.1:9'); check('no internet', x[0] == 2 and tree(r) == before, x)
reset(missing=True); x = go(r, 'check'); check('nothing published (404)', x[0] == 2 and '404' in x[1], x)
r, L = game('power'); reset(dir=T + '/r2'); before = tree(r); x = go(r, 'update', env={'GW_LAUNCHER_TEST_BREAK': '2'})
half = tree(r); check('killed in the middle: files are mixed', half != before, x); x = go(r, 'check'); check('next start puts the old ones back', tree(r) == before and x[0] == 1, x)
x = go(r, 'update'); check('and the update goes in', x[0] == 0 and want(r, L, both), x)
r = T + '/nobase'; put(r + '/bin/xrEngine.exe', b'x'); reset(); x = go(r, 'update'); check('no 1.2: refuses', x == (2, 'no_base'), x)
for p, root in (('../../bin/x.dll', 'layer'), ('bin/../../x', 'game'), ('appdata_ix/user.ltx', 'game'), ('C:/x', 'layer'), ('/etc/x', 'layer'), ('a\\..\\..\\b', 'layer'), ('scripts/a.script.', 'layer')):
    r, L = game('evil'); m = json.load(open(T + '/r1/update.json')); m['files'][0].update(root=root, path=p); os.makedirs(T + '/e', exist_ok=True); json.dump(m, open(T + '/e/update.json', 'w')); reset(dir=T + '/e')
    before = tree(r); x = go(r, 'update'); check('refuses the path ' + p, x[0] == 2 and x[1].startswith('bad_list') and tree(r) == before, x); shutil.rmtree(r)

# the complete game: a clean copy, its list and parts, an update over it
W = T + '/clean'; r, L = game('clean', True); shutil.rmtree(r + '/appdata_ix')
put(L + 'textures/t.dds', bytes(2000000) + os.urandom(1000)); put(L + 'sounds/s.ogg', os.urandom(1500000)); put(L + 'sounds/twin.ogg', open(L + 'sounds/s.ogg', 'rb').read()); put(L + 'configs/empty.ltx', b'')
put(L + 'configs/axr_options.ltx', b'default'); put(r + '/fsgame.ltx', b'fs')
for i in range(300): put(L + 'many/%03d.ltx' % i, b'%d ' % i * (i + 1))
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, here + '/make_base.py', W, '1.2.4', T + '/base'], check=True, capture_output=True)
quiet(0, '1.2.5', T + '/s2', T + '/n/n.json', T + '/w', '--base', T + '/base/base.json', '--at', 'https://example.org/gw/')
for f in os.listdir(T + '/base'): shutil.copy(T + '/base/' + f, T + '/w/')
good = tree(W); good.update({'gamedata/' + k[6:]: v for k, v in f2.items()}); good['gamedata/configs/gw_version.ltx'] = b'[version]\r\nnumber = 1.2.5\r\n'
def fresh(name):
    r = T + '/' + name; shutil.copytree(W, r); put(r + '/appdata_ix/user.ltx', b'my'); return r, r + '/gamedata/'
def same(r): t = tree(r); return t.pop('appdata_ix/user.ltx') == b'my' and t == good
r, L = fresh('w1'); reset(dir=T + '/w'); x = go(r, 'update'); check('complete game: the update goes in', x[0] == 0 and same(r), x)
SRV['log'] = []; x = go(r, 'verify'); check('complete game: a full check finds nothing', x[0] == 0 and len(SRV['log']) == 1, (x, SRV['log']))
shutil.rmtree(L + 'many'); os.remove(L + 'sounds/s.ogg'); os.remove(r + '/fsgame.ltx'); os.remove(L + 'scripts/a.script'); os.remove(L + 'configs/empty.ltx'); put(L + 'textures/t.dds', b'')
SRV['log'] = []; x = go(r, 'update'); ranges = [b for a, b in SRV['log'] if a.endswith('.pack')]; check('brings back what is missing', x[0] == 0 and same(r), x)
check('in a few requests, only the needed bytes', 0 < len(ranges) < 6 and all(ranges), ranges)
d = bytearray(open(L + 'textures/t.dds', 'rb').read()); d[5000] ^= 1; put(L + 'textures/t.dds', bytes(d)); put(L + 'many/007.ltx', b'short'); put(L + 'configs/axr_options.ltx', b'my options'); put(L + 'configs/my_mod.ltx', b'mod')
x = go(r, 'check'); check('quick check: changed files are left alone', x[0] == 0, x); x = go(r, 'verify'); check('full check sees one flipped bit', x[0] == 1, x)
x = go(r, 'repair'); good2 = dict(good); good.update({'gamedata/configs/axr_options.ltx': b'my options', 'gamedata/configs/my_mod.ltx': b'mod'}); check('mends it, options and added mods stay', x[0] == 0 and same(r), x); good = good2
r, L = fresh('w2'); reset(dir=T + '/w', cut=3); os.remove(L + 'sounds/s.ogg'); os.remove(L + 'textures/t.dds'); shutil.rmtree(L + 'many'); x = go(r, 'update'); check('mending goes on after cuts', x[0] == 0 and same(r), (x, SRV['log']))
r, L = fresh('w3'); reset(dir=T + '/w', bad=True); shutil.rmtree(L + 'textures'); shutil.rmtree(L + 'sounds'); x = go(r, 'update'); t = tree(r); check('damaged part refused, nothing broken is put in', x[0] == 2 and all(t[k] in (good[k], tree(W).get(k)) for k in t if k in good), x)
SRV['bad'] = False; x = go(r, 'update'); check('and later it is mended', x[0] == 0 and same(r), x)
r = T + '/w4'; put(r + '/launcher/full.txt', b'1'); put(r + '/appdata_ix/user.ltx', b'my'); reset(dir=T + '/w'); x = go(r, 'update'); check('the whole game from nothing', x[0] == 0 and same(r), x)
r = T + '/w5'; put(r + '/bin/xrEngine.exe', b'x'); put(r + '/gamedata/scripts/other.script', b'x'); before = tree(r); x = go(r, 'repair'); check('another game is not touched', x == (2, 'no_base') and tree(r) == before, x)
for line in ('F\t../x\t%s\t1\t0\t0\t1\t0', 'F\tappdata_ix/user.ltx\t%s\t1\t0\t0\t1\t0', 'F\tbin/x\t%s\t1\t0\t99999999\t1\t0'):
    r, L = fresh('w6'); os.makedirs(T + '/we', exist_ok=True); b = gzip.compress(gzip.open(T + '/w/base_1.2.4.txt.gz').read() + (line % ('0' * 64)).encode() + b'\n'); m = json.load(open(T + '/w/update.json'))
    m['whole'].update(size=len(b), sha256=hashlib.sha256(b).hexdigest()); json.dump(m, open(T + '/we/update.json', 'w')); open(T + '/we/base_1.2.4.txt.gz', 'wb').write(b); before = tree(r); reset(dir=T + '/we'); x = go(r, 'update')
    check('refuses the list with ' + line.split('\t')[1], x[0] == 2 and x[1].startswith('bad_list') and tree(r) == before, x); shutil.rmtree(r)
# the launcher replaces itself
r, L = fresh('self'); shutil.copy(EXE, r + '/GlobalWarIX_Launcher.exe'); put(T + '/s3/game/GlobalWarIX_Launcher.exe', open(EXE, 'rb').read() + b'new'); quiet(0, '1.2.6', T + '/s3', T + '/n/n.json', T + '/w3', T + '/w/update.json')
for f in os.listdir(T + '/w'): f == 'update.json' or shutil.copy(T + '/w/' + f, T + '/w3/')
reset(dir=T + '/w3'); keep, EXE = EXE, r + '/GlobalWarIX_Launcher.exe'; x = go(r, 'update'); y = go(r, 'check'); check('replaces itself and works after that', x[0] == 0 and y[0] == 0 and open(EXE, 'rb').read().endswith(b'new') and not os.path.exists(EXE + '.gwold'), (x, y)); EXE = keep

# from a changed game to the next update
subprocess.run([sys.executable, here + '/collect.py', W, T + '/w/base_1.2.4.txt.gz', T + '/w/update.json', T + '/c0'], check=True, capture_output=True)   # the clean copy is older than the update: its two files count as changed
r, L = fresh('dev'); reset(dir=T + '/w'); go(r, 'update'); put(L + 'textures/new.dds', b'new one'); put(L + 'many/005.ltx', b'changed'); os.remove(L + 'many/006.ltx'); put(L + 'configs/axr_options.ltx', b'dev options')
p = subprocess.run([sys.executable, here + '/collect.py', r, T + '/w/base_1.2.4.txt.gz', T + '/w/update.json', T + '/c1'], capture_output=True, text=True); got = sorted(tree(T + '/c1'))
check('collects what the developer changed', got == ['layer/many/005.ltx', 'layer/textures/new.dds', 'remove.json'], (got, p.stdout, p.stderr))
quiet(0, '1.2.7', T + '/c1', T + '/n/n.json', T + '/w7', T + '/w/update.json')
for f in os.listdir(T + '/w'): f == 'update.json' or shutil.copy(T + '/w/' + f, T + '/w7/')
p, Lp = fresh('player'); reset(dir=T + '/w7'); x = go(p, 'update'); y = go(p, 'verify'); a = tree(p); b = tree(r)
for t in (a, b): t.pop('gamedata/configs/axr_options.ltx'); t.pop('gamedata/configs/gw_version.ltx')
check('and the player gets the same game', x[0] == 0 and y[0] == 0 and a == b, (x, y, sorted(set(a) ^ set(b))))

# what the game is started with (needs a compiler: mcs, or csc of Windows)
csc = shutil.which('mcs') or os.path.join(os.environ.get('WINDIR', ''), 'Microsoft.NET', 'Framework64', 'v4.0.30319', 'csc.exe')
if os.path.exists(csc):
    import time
    open(T + '/p.cs', 'w').write('class P { static void Main(string[] a) { System.IO.File.WriteAllText("args.txt", string.Join("|", a)); } }')
    r, L = game('play'); subprocess.run([csc, '-out:' + r + '/bin/xrEngine.exe', T + '/p.cs'], check=True, capture_output=True)
    for conf, want_ in (({}, ''), (dict(dbg=True), '-dbg'), (dict(dbg=True, args='-dbg  -x'), '-dbg|-x'), (dict(args=' -a\t-b "c d" '), '-a|-b|c d'), (dict(lang='rus', args=None), '')):
        put(r + '/launcher/settings.json', json.dumps(conf).encode())
        if os.path.exists(r + '/args.txt'): os.remove(r + '/args.txt')
        x = go(r, 'play'); n = 0
        while n < 50 and not os.path.exists(r + '/args.txt'): time.sleep(0.1); n += 1
        time.sleep(0.1); got = open(r + '/args.txt').read() if n < 50 else None; check('started with %r' % (conf,), x[0] == 0 and got == want_, (x, got))

if RUN:                                                    # the lock of a file is told only by Windows
    pass
elif os.name == 'nt':
    r, L = game('lock'); reset(dir=T + '/r2'); before = tree(r); h = open(r + '/bin/xrGame.dll', 'rb'); x = go(r, 'update'); h.close(); check('a busy file: all old files are back', x[0] == 2 and tree(r) == before, x)
print(ok, 'ok,', bad, 'bad'); shutil.rmtree(T); sys.exit(bool(bad))
