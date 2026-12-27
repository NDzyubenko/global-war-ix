# pictures of autotest_optics with the painted glass -> gw_scope_glass.json (radius of the glass at hud fov 20 / screen height)
# usage: python scope_glass.py <models.json from gen_gw_scopes.py> <json> <gun,gun,...|all> <pictures in the order of the guns...>
import json, math, sys
from PIL import Image, ImageChops
models, J, guns = json.load(open(sys.argv[1])), sys.argv[2], sys.argv[3]
inv = {v: k for k, v in models.items()}
out = json.load(open(J)) if guns != 'all' else {}
for g, f in zip(list(models.values()) if guns == 'all' else guns.split(','), sys.argv[4:] if len(sys.argv) > 5 else open(sys.argv[4], encoding='utf-8').read().split('\n')):
    r, gg, b = Image.open(f).convert('RGB').split()
    n = ImageChops.subtract(ImageChops.darker(r, b), gg).point(lambda v: 255 if v > 225 else 0).histogram()[255]  # not the glow around
    R = round(math.sqrt(n / math.pi) / r.size[1], 4)
    if n > 2000:
        out[inv[g]] = R
    else:
        print(g, 'no glass')
json.dump(out, open(J, 'w'), indent=0, sort_keys=True)
v = sorted(out.values())
print(len(out), 'measured', v[0], v[len(v) // 2], v[-1])
