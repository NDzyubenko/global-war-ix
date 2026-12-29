"""Tests of the launcher on made-up game folders with a server on this computer. usage: test_launcher.py <launcher.exe> [mono]"""
import sys, os, subprocess, tempfile, threading, json, hashlib, shutil, http.server, zipfile, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_update
EXE = os.path.abspath(sys.argv[1]); RUN = sys.argv[2:]
T = tempfile.mkdtemp(prefix='gwl')
SRV = dict(dir='', cut=0, bad=False, log=[], missing=False)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        p = os.path.join(SRV['dir'], os.path.basename(s.path)); SRV['log'].append((os.path.basename(s.path), s.headers.get('Range')))
        if SRV['missing'] or not os.path.exists(p): s.send_error(404); return
        d = open(p, 'rb').read(); a = 0; r = s.headers.get('Range')
        if p.endswith('.zip') and SRV['bad']: d = d[:-9] + b'x' * 9
        if r: a = int(r[6:].split('-')[0])
        s.send_response(206 if r else 200); s.send_header('Content-Length', str(len(d) - a))
        if r: s.send_header('Content-Range', 'bytes %d-%d/%d' % (a, len(d) - 1, len(d)))
        s.end_headers()
        if p.endswith('.zip') and SRV['cut']: SRV['cut'] -= 1; s.wfile.write(d[a:a + (len(d) - a) // 2]); s.wfile.flush(); s.connection.close(); return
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
put(L + 'meshes/big.ogf', b'broken'); x = go(r, 'verify'); check('sees a damaged file', x[0] == 1); x = go(r, 'update'); check('mends it', x[0] == 0 and want(r, L, both), x)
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
if RUN:                                                    # the lock of a file is told only by Windows
    pass
elif os.name == 'nt':
    r, L = game('lock'); reset(dir=T + '/r2'); before = tree(r); h = open(r + '/bin/xrGame.dll', 'rb'); x = go(r, 'update'); h.close(); check('a busy file: all old files are back', x[0] == 2 and tree(r) == before, x)
print(ok, 'ok,', bad, 'bad'); shutil.rmtree(T); sys.exit(bool(bad))
