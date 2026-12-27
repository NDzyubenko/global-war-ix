# Every script function named in dialog xml (precondition/action/script_text) must exist in the build:
# the engine crashes in CPhraseDialog::load_shared when one is missing.
import os, re, sys, glob
root = sys.argv[1]
layers = sorted(glob.glob(os.path.join(root, 'ixr_addons', '*')))
scripts = {}
for L in layers:
    for p in glob.glob(os.path.join(L, 'scripts', '**', '*.script'), recursive=True):
        scripts[os.path.basename(p)[:-7].lower()] = p   # later layers win
defs = {}
def has(mod, fn):
    p = scripts.get(mod.lower())
    if not p: return False
    if mod not in defs:
        t = open(p, encoding='latin-1').read()
        defs[mod] = set(re.findall(r'(?m)^\s*function\s+(\w+)\s*\(', t)) | set(re.findall(r'(?m)^\s*(\w+)\s*=\s*function', t))
    return fn in defs[mod]
eff = {}
for L in layers:
    for p in glob.glob(os.path.join(L, 'configs', 'gameplay', '**', '*.xml'), recursive=True):
        eff[os.path.relpath(p, L).lower()] = p
bad = {}
for p in eff.values():
    if True:
        t = open(p, encoding='latin-1').read()
        for tag in ('precondition', 'action', 'script_text', 'dont_has_info_func', 'has_info_func', 'init_func'):
            for m in re.finditer(r'<%s>\s*([\w]+)\.([\w]+)\s*</%s>' % (tag, tag), t):
                if not has(m.group(1), m.group(2)):
                    bad.setdefault(m.group(1) + '.' + m.group(2), os.path.relpath(p, root))
for k, v in sorted(bad.items()):
    print(k, '<-', v)
print('missing:', len(bad))
