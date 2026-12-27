# Layers 50-52: graphics mods made for Anomaly/GAMMA, adapted to IX-Ray. The mods themselves are other people's
# work and are NOT in the repository: this script takes what is needed from the unpacked mods.
# usage: python gen_gw_gamma.py <dir with the unpacked mods> <ixr_addons dir of the game> [particles.xr of the game]
#   50_gw_anomalies  "Arrival": particles, textures, sounds and lights of the anomalies; damage and timing stay ours
#   51_gw_marsh_fog  "Man I Love Fog": fog patches over the Marsh
#   52_gw_puddles    dark glossy puddles as in "Glossy Puddles", written anew for IX-Ray's rain shader
import glob, os, re, shutil, struct, sys

MODS, ADDONS = sys.argv[1:3]
PARTICLES_XR = sys.argv[3] if len(sys.argv) > 3 else None
HERE = os.path.dirname(os.path.abspath(__file__))
IX = os.path.dirname(HERE)

# our section: the section of the mod it takes the looks from
ZONES = {s: s for s in (
    'zone_mine_acidic', 'zone_mine_electric', 'zone_mine_static', 'zone_witches_galantine', 'zone_mine_thermal',
    'zone_mine_gravitational_weak', 'zone_mine_gravitational_average', 'zone_mine_gravitational_strong',
    'zone_monolith')}
ZONES.update({
    'zone_mine_chemical': 'zone_mine_acidic',
    'zone_zhar': 'zone_mine_thermal',
    'zone_mosquito_bald': 'zone_mine_gravitational_weak',
})
LOOKS = re.compile(r'^(\w+_particles(_small|_big)?|(idle|blowout|hit|entrance)_sound|(idle|blowout)_light|idle_light_\w+)$')


def die(text):
    sys.exit('gen_gw_gamma: ' + text)


def find_gamedata(marker):
    """the gamedata folder that holds the file `marker`"""
    for root, dirs, files in os.walk(MODS):
        if os.path.basename(root).lower() == 'gamedata' and os.path.exists(os.path.join(root, *marker.split('\\'))):
            return root
    die('%s not found in %s: unpack the mod there' % (marker, MODS))


def index(root):
    """relative path in lower case with backslashes: real path"""
    r = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            r[os.path.relpath(p, root).replace('/', '\\').lower()] = p
    return r


def new_layer(name, depends=('ixray_core',)):
    out = os.path.join(ADDONS, name)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    with open(os.path.join(out, 'addon.init'), 'w', newline='\n') as f:
        f.write('name: %s\ndepends:\n%s' % (name[3:], ''.join('  - %s\n' % d for d in depends)))
    return out


def put(src, out, rel):
    dst = os.path.join(out, *rel.split('\\'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def read_ltx(paths):
    r, name = {}, None
    for p in paths:
        for line in open(p, encoding='cp1251', errors='replace'):
            line = line.split(';')[0].strip()
            m = re.match(r'\[([^\]]+)\]', line)
            if m:
                name = m[1].strip().lower()
                r[name] = {}
            elif name and '=' in line:
                k, v = line.split('=', 1)
                r[name][k.strip()] = v.strip()
    return r


def xr_names(path):
    """effects and groups the game has already"""
    def chunks(b):
        o = 0
        while o + 8 <= len(b):
            i, s = struct.unpack_from('<II', b, o)
            yield i, b[o + 8:o + 8 + s]
            o += 8 + s
    names = set()
    for i, c in chunks(open(path, 'rb').read()):
        if i in (3, 4):
            for _, item in chunks(c):
                for k, v in chunks(item):
                    if k == 2:
                        names.add(v.split(b'\0')[0].decode('cp1251').lower())
    return names


def flat(name):
    """some names in the mods have ", " inside; the ini reader is not to be trusted with those"""
    return re.sub(r',\s*', '', name.strip()).lower()


def put_particles(src, out, rel):
    t = open(src, encoding='cp1251', newline='').read()
    t = re.sub(r'(?m)^(\s*(?:effect_name|on_\w+_child)\s*=\s*)([^\r\n]*\S)', lambda m: m[1] + flat(m[2]), t)
    t = re.sub(r'(?m)^(\s*texture\s*=\s*)([^\r\n]*\S)', lambda m: m[1] + re.sub(r',\s*', ',', m[2]), t)
    dst = os.path.join(out, *rel.split('\\'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'w', encoding='cp1251', newline='').write(t)


def take_particles(names, gamedata, out, known, needed_by='zones'):
    """copies effects and groups with everything they use; returns what was not found"""
    files, missing, todo, done = {flat(k): v for k, v in index(gamedata).items()}, set(), [(n, needed_by) for n in names], set()
    count = {'particles': 0, 'textures': 0}
    while todo:
        name, user = todo.pop()
        name = flat(name)
        if not name or name in done:
            continue
        done.add(name)
        found = False
        for ext in ('.pg', '.pe'):
            rel = 'particles\\' + name + ext
            if rel not in files:
                continue
            found = True
            put_particles(files[rel], out, rel)
            count['particles'] += 1
            ini = read_ltx([files[rel]])
            for sect, keys in ini.items():
                if sect.startswith('effect_'):
                    todo += [(keys[k], name) for k in ('effect_name', 'on_play_child', 'on_birth_child', 'on_death_child') if keys.get(k)]
            for t in filter(None, ini.get('sprite', {}).get('texture', '').split(',')):
                t = 'textures\\' + t.strip().lower()
                if t + '.dds' not in files:
                    missing.add('texture %s (%s)' % (t, name))
                    continue
                for e in ('.dds', '.thm'):
                    if t + e in files and t + e not in done:
                        done.add(t + e)
                        put(files[t + e], out, t + e)
                        count['textures'] += e == '.dds'
        if not found and known is not None and name not in known:
            missing.add('particles %s (%s)' % (name, user))
    print('  %(particles)d particle files, %(textures)d textures' % count)
    return missing


def anomalies(known):
    print('50_gw_anomalies')
    gd = find_gamedata('particles\\semitone\\anomalies\\electra\\electra_idle.pg')
    theirs = read_ltx(sorted(glob.glob(os.path.join(gd, 'configs', 'zones', '*.ltx'))))
    out, files = new_layer('50_gw_anomalies'), index(gd)
    wanted, lines, missing = set(), [], set()
    for ours, src in ZONES.items():
        if src not in theirs:
            die('no section %s in the mod' % src)
        lines.append('\n![%s]' % ours)
        for k, v in theirs[src].items():
            if not LOOKS.match(k) or not v:
                continue
            v = v.lower()
            if k.endswith('_sound'):
                rel = 'sounds\\' + v.split(',')[0].strip()
                if rel + '.ogg' in files:
                    put(files[rel + '.ogg'], out, rel + '.ogg')
            elif '_particles' in k and '\\' in v:
                wanted.add(v)
            lines.append('%-26s = %s' % (k, v))
    os.makedirs(os.path.join(out, 'configs'))
    with open(os.path.join(out, 'configs', 'mod_system_gw_anomalies.ltx'), 'w', encoding='cp1251', newline='\r\n') as f:
        f.write('; made by gen_gw_gamma.py from "Arrival" by S.e.m.i.t.o.n.e.: looks and sounds only\n' + '\n'.join(lines) + '\n')
    return take_particles(wanted, gd, out, known)


def marsh_fog(known):
    print('51_gw_marsh_fog')
    gd = find_gamedata('scripts\\swamp_fog_coords.script')
    out = new_layer('51_gw_marsh_fog')
    text = open(os.path.join(gd, 'scripts', 'swamp_fog_coords.script')).read()
    points = re.findall(r'\{\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)\s*\}', text)
    if not points:
        die('no fog points')
    os.makedirs(os.path.join(out, 'scripts'))
    with open(os.path.join(out, 'scripts', 'gw_marsh_fog_points.script'), 'w', newline='\n') as f:
        f.write('-- made by gen_gw_gamma.py from "Man I Love Fog" by Sickhowl: x, z, y\npoints = {\n')
        f.writelines('\t{%s, %s, %s},\n' % p for p in points)
        f.write('}\n')
    shutil.copyfile(os.path.join(HERE, 'gw_gamma', 'gw_marsh_fog.script'), os.path.join(out, 'scripts', 'gw_marsh_fog.script'))
    print('  %d points' % len(points))
    return take_particles(['semitone\\environmental\\fog\\ground_fog_3'], gd, out, known, 'fog')


def puddles():
    """IX-Ray has puddles in its rain shader, but only where a level has a hand-made rain_mask texture. No map here
    has one, so the places come from noise, and the water gets the dark glossy look."""
    print('52_gw_puddles')
    rel = os.path.join('shaders', 'd3d11', 'rain_render.cs.hlsl')
    t = open(os.path.join(IX, 'gamedata_coc', rel), encoding='cp1251', newline='').read().replace('\r\n', '\n')

    def sub(old, new):
        nonlocal t
        if t.count(old) != 1:
            die('rain_render.cs.hlsl has changed: %r' % old)
        t = t.replace(old, new)

    sub('float RainExposure(', '''// [GW IX] 0 = the deepest place of a puddle, 1 = never wet; about a third of flat ground at full wetness
float PuddleNoise(float2 P)
{
	float N = ValueNoise(P * 0.22f) * 0.6f + ValueNoise(P * 0.71f + 17.3f) * 0.28f + ValueNoise(P * 2.9f + 5.1f) * 0.12f;
	return saturate((N - 0.2f) * 4.0f);
}

float RainExposure(''')
    sub('#ifdef USE_RAIN_MASK\n\t[branch]', '\t[branch]')
    sub('\t\tfloat2 tc = WorldP.xz * m_level_scale.zw - m_level_scale.xy;\n', '')
    sub('\t\tfloat mask = s_mask.SampleLevel(smp_linear, tc + Jitter.xy * 0.01f, 0).x;\n', '\t\tfloat mask = PuddleNoise(WorldP.xz);\n')
    sub('mask *= smoothstep(0.6f, 0.8f, fIsUp) * Shadow;', 'mask *= smoothstep(0.94f, 0.985f, fIsUp) * Shadow * fAtten;')
    sub('lerp(1.0f, 0.3f * M.AO, mask)', 'lerp(1.0f, 0.15f * M.AO, mask)')
    sub('\t\ts *= 1.0f - mask;\n\t}\n#endif\n', '\t\ts *= 1.0f - mask;\n\t}\n')
    out = os.path.join(new_layer('52_gw_puddles'), rel)
    os.makedirs(os.path.dirname(out))
    open(out, 'w', encoding='cp1251', newline='\n').write(t)


known = xr_names(PARTICLES_XR) if PARTICLES_XR else None
missing = anomalies(known) | marsh_fog(known)
puddles()
for m in sorted(missing):
    print('! not in the mod%s: %s' % ('' if m.startswith('texture') else ' nor in the game', m))
