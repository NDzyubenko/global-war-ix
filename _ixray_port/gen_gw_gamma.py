# Layers 50-52, 58, 62, 63: graphics mods made for Anomaly/GAMMA, adapted to IX-Ray. The mods themselves are other people's
# work and are NOT in the repository: this script takes what is needed from the unpacked mods.
# usage: python gen_gw_gamma.py <dir with the unpacked mods> <ixr_addons dir of the game> [particles.xr of the game]
#   50_gw_anomalies  "Arrival": particles, textures, sounds and lights of the anomalies; damage and timing stay ours
#   51_gw_marsh_fog  "Man I Love Fog": fog patches over the Marsh
#   52_gw_puddles    puddles that reflect the place, after "Glossy Puddles", written anew for IX-Ray; rings of rain drops on open water
#   58_gw_light      cool readable shade, white sun, sharper picture, thin haze; written for IX-Ray, no files of mods
#   62_gw_grass      grass that bends in the wind, tree crowns lit as round bodies; the pictures and tufts are in layer 56
#   63_gw_torch      the head torch without its searchlight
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


FOG = 'semitone\\environmental\\fog\\ground_fog_3'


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
    missing = take_particles([FOG], gd, out, known, 'fog')
    # the mod's shader gives the texture as it is, white even at night: ours is lit by the sky
    effect = os.path.join(out, 'particles', *(FOG + '.pe').split('\\'))
    text = open(effect, encoding='cp1251', newline='').read()
    text, n = re.subn(r'(?m)^(\s*shader\s*=\s*)particles\\blend\b', lambda m: m[1] + 'particles\\gw_fog', text)
    if n != 1:
        die('the fog has another shader')
    open(effect, 'w', encoding='cp1251', newline='').write(text)
    shaders = os.path.join(out, 'shaders', 'd3d11')
    os.makedirs(shaders)
    for f in ('particles_gw_fog.lua', 'particle_gw_fog.ps.hlsl'):
        shutil.copy(os.path.join(HERE, 'gw_gamma', f), shaders)
    return missing


def puddles():
    """IX-Ray has puddles in its rain shader, but only for the PBR light and where a level has a hand-made rain_mask.
    The game runs with the old light and no map has a mask, so the water is ours: gw_gamma\\gw_puddles.hlsli."""
    water = [
        ('Texture2D s_occ;\n', 'Texture2D s_occ;\n' + PUDDLE_SCREEN + PUDDLE_REFLECT),
        ('O.Material, O.Gloss, O.Hemi);\n#endif\n', 'O.Material, O.Gloss * (1.0f - Water), O.Hemi);\n#endif\n'),
        ('#ifndef USE_LEGACY_LIGHT\n\tOcc *= O.AO;\n#endif\n', '#ifndef USE_LEGACY_LIGHT\n\tOcc *= O.AO;\n#else\n\tfloat Water = PuddleWater(O);\n#endif\n'),
        (COMBINED, COMBINED + '#ifdef USE_LEGACY_LIGHT\n\tColor = PuddleReflect(O, Color, Water);\n#endif\n')]
    print('52_gw_puddles')
    out = os.path.join(new_layer('52_gw_puddles'), 'shaders', 'd3d11')
    os.makedirs(out)
    for f in ('gw_puddles.hlsli', 'gw_puddles_screen.hlsli'):
        shutil.copy(os.path.join(HERE, 'gw_gamma', f), out)

    def patch(name, *subs):
        with open(os.path.join(IX, 'gamedata_coc', 'shaders', 'd3d11', name), encoding='cp1251', newline='') as f:
            t = f.read().replace('\r\n', '\n')
        for old, new in subs:
            if t.count(old) != 1:
                die('%s has changed: %r' % (name, old))
            t = t.replace(old, new)
        with open(os.path.join(out, name), 'w', encoding='cp1251', newline='\n') as f:
            f.write(t)

    mask = open(os.path.join(IX, 'gamedata_coc', 'shaders', 'd3d11', 'rain_render.cs.hlsl'), encoding='cp1251', newline='').read().replace('\r\n', '\n')
    old_mask = mask[mask.index('#ifdef USE_RAIN_MASK\n\t[branch]'):mask.index('\tM.Color *= lerp(1.0f, lerp(0.66f, 1.0f, M.Metalness), s);')]
    patch('rain_render.cs.hlsl',
          ('float RainExposure(', PUDDLE_SCREEN + 'float RainExposure('),
          ('#ifdef USE_LEGACY_LIGHT\n    s *= dot(', PUDDLE_LAY + '#ifdef USE_LEGACY_LIGHT\n    s *= dot('),
          ('\tM.Gloss = saturate(0.8f * s + M.Gloss);\n', PUDDLE_OLD_LIGHT),
          (old_mask, PUDDLE_PBR))
    patch('combine_1.ps.hlsl', *water)
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'gw_water_rain.hlsli'), out)
    patch('water.ps.hlsl', ('\tfloat4 base = s_base', '\tO = (IXRayForward)0;\n\tfloat4 base = s_base'),
          ('uniform float3 water_intensity;\n', 'uniform float3 water_intensity;\nuniform float4 rain_params;\n\n#include "gw_water_rain.hlsli"\n'),
          ('Navg).xyz);\n', WATER_DROPS),
          ('uniform float3 water_intensity;', 'uniform float test_exp_to_shaders_3, test_exp_to_shaders_4; // share of clouds, from gw_clouds.script\nuniform float3 water_intensity;'),
          ('	float3 env = lerp(env0, env1, L_ambient.w);\n', WATER_SKY),
          ('\tfloat fog_fade = GammaToLinear(', WATER_CRESTS + '\tfloat fog_fade = GammaToLinear('))
    scripts = os.path.join(os.path.dirname(os.path.dirname(out)), 'scripts')
    os.makedirs(scripts)
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'gw_puddles.script'), scripts)

    # its own copy of the puddles: any of the two layers can be deleted
    print('58_gw_light')
    out = os.path.join(new_layer('58_gw_light'), 'shaders', 'd3d11')
    os.makedirs(out)
    for f in ('gw_puddles.hlsli', 'gw_puddles_screen.hlsli', 'gw_light.hlsli', 'gw_sky.hlsli', 'gw_clouds.hlsli'):
        shutil.copy(os.path.join(HERE, 'gw_gamma', f), out)
    lit = [(old, new.replace(COMBINED, LIGHT_COMBINED)) for old, new in water]
    patch('combine_1.ps.hlsl', *lit, (HAZE_PLACE, LIGHT_HAZE + HAZE_PLACE),
          ('#include "reflections.hlsli"\n', '#include "reflections.hlsli"\n#include "gw_light.hlsli"\n'))
    patch('combine_2.ps.hlsl', ('#include "dof.hlsli"\n', '#include "dof.hlsli"\n#include "gw_light.hlsli"\n'),
          ('float3 Color = max(0.0f, dof(I.texcoord));\n', 'float3 Color = max(0.0f, dof(I.texcoord));\n    Color = GwDetail(s_image, smp_rtlinear, I.texcoord, screen_res.zw, Color);\n'),
          ('    // Apply after exposure so dark', '    Color = GwDither(GwGrade(Color), I.texcoord * screen_res.xy);\n\n    // Apply after exposure so dark'))
    patch('sky.ps.hlsl', ('#include "common.hlsli"\n', '#include "common.hlsli"\n#include "gw_light.hlsli"\n#include "gw_clouds.hlsli"\n'),
          ('	float3 s0 = s_sky0.SampleLevel(smp_rtlinear, TexCoord, 0.0f).xyz;\n'
           '	float3 s1 = s_sky1.SampleLevel(smp_rtlinear, TexCoord, 0.0f).xyz;\n'
           '	float3 sky = lerp(s0, s1, I.factor.w);\n', SKY_PICTURE),
          ('#ifdef USE_LEGACY_SKY_TONEMAP\n', '    sky.xyz = GwSky(sky.xyz) + Stars;\n\n#ifdef USE_LEGACY_SKY_TONEMAP\n'))
    patch('accum_volumetric_sun.ps.hlsl', ('#include "shadow.hlsli"\n\nfloat4 sun', '#include "shadow.hlsli"\n#include "gw_light.hlsli"\n\nfloat4 sun'),
          ('GammaToLinear(res * Ldynamic_color);', 'GammaToLinear(res * Ldynamic_color * float4(GwSunlight() * lerp(1.0f, GW_SHAFTS, GwDay()), 1.0f)); // [GW IX] a thin veil, not yellow milk'))
    # the disc and the glow of the sun and the moon are drawn over the sky
    patch('effects_sun.vs.hlsl', ('#include "common.hlsli"\n', '#include "common.hlsli"\n#include "gw_light.hlsli"\n'),
          ('    return O;\n', '    O.Color *= 1.0f - smoothstep(0.6f, 0.8f, GwCoverAt(-normalize(L_sun_dir_w.xyz))); // [GW IX] not through a closed sky\n\n    return O;\n'))
    scripts = os.path.join(os.path.dirname(os.path.dirname(out)), 'scripts')
    os.makedirs(scripts)
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'gw_clouds.script'), scripts)

    print('62_gw_grass')
    out = os.path.join(new_layer('62_gw_grass'), 'shaders', 'd3d11')
    os.makedirs(out)
    for f in ('gw_grass.hlsli', 'gw_trees.hlsli'):
        shutil.copy(os.path.join(HERE, 'gw_gamma', f), out)
    patch('deffer_detail.vs.hlsl', ('StructuredBuffer<InstanceData>', '#include "gw_grass.hlsli"\n\nStructuredBuffer<InstanceData>'),
          ('''    float dp = calc_cyclic(dot(pos_world, wave.xyz) + wave.w);
    float H = I.pos.y * det.scale;
    float inten = H * dp;
    
    pos.xz += calc_xz_wave(dir2D.xz * inten, I.pos.w);
''', '''    float H = I.pos.y * det.scale;
    pos.xyz += GwGrassWind(det.pos, pos_world, I.pos.w, H, wave, dir2D.xz);
'''), ('''		float dp_old = calc_cyclic(dot(pos_world, wave_old.xyz) + wave_old.w);
		float inten_old = H * dp_old;
		
		pos_old.xz += calc_xz_wave(dir2D_old.xz * inten_old, I.pos.w);
''', '''		pos_old.xyz += GwGrassWind(det.pos, pos_world, I.pos.w, H, wave_old, dir2D_old.xz);
'''), ('    float3 Pe = mul(m_WV, pos);\n', '    float3 Pe = mul(m_WV, pos);\n    hemi *= lerp(GW_GRASS_ROOT, 1.0f, saturate(I.pos.w));\n'))
    patch('deffer_lod.vs.hlsl', ('#include "common.hlsli"\n', '#include "common.hlsli"\n#include "gw_trees.hlsli"\n'),
          ('''	N = mul(ViewTransform, N);
''', '''	#if defined(USE_TREEWAVE) && defined(USE_AREF)
		N = mul((float3x3)m_V, GwLeafNormal(mul((float3x3)Transform, N), pos.xyz, float3(Transform._14, Transform._24, Transform._34)));
	#else
		N = mul(ViewTransform, N);
	#endif
'''), ('''        T.z, B.z, N.z));
''', '''        T.z, B.z, N.z));

	#if defined(USE_TREEWAVE) && defined(USE_AREF)
		N = mul((float3x3)m_V, GwLeafNormal(mul((float3x3)Transform, N), pos.xyz, float3(Transform._14, Transform._24, Transform._34)));
		xform[0].z = N.x;
		xform[1].z = N.y;
		xform[2].z = N.z;
	#endif
'''))
    # only the grass is compiled with FIX_CULL_NORMAL
    patch('deffer_base.ps.hlsl', ('#include "sload.hlsli"\n', '#include "sload.hlsli"\n#ifdef FIX_CULL_NORMAL\n#include "gw_grass.hlsli"\n#elif defined(USE_TREEWAVE)\n#include "gw_trees.hlsli"\n#endif\n'),
          ('    SloadNew(I, M);\n', '    SloadNew(I, M);\n#if defined(USE_TREEWAVE) && defined(USE_AREF) && defined(USE_LEGACY_LIGHT) && !defined(FIX_CULL_NORMAL)\n    M.Gloss *= GW_LEAF_GLOSS;\n#endif\n'),
          ('	float3(I.M1.z, I.M2.z, I.M3.z) *= is_front_face * 2.0f - 1.0f;\n',
           '	float3 GrassN = GwGrassNormal(float3(I.M1.z, I.M2.z, I.M3.z) * (is_front_face * 2.0f - 1.0f));\n'
           '	I.M1.z = GrassN.x;\n	I.M2.z = GrassN.y;\n	I.M3.z = GrassN.z;\n'))
    configs = os.path.join(os.path.dirname(os.path.dirname(out)), 'configs')
    os.makedirs(configs)
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'mod_system_gw_grass.ltx'), configs)

    print('63_gw_torch')
    configs = os.path.join(new_layer('63_gw_torch'), 'configs')
    os.makedirs(os.path.join(configs, 'models', 'objects'))
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'mod_system_gw_torch.ltx'), configs)
    shutil.copy(os.path.join(HERE, 'gw_gamma', 'light_night.ltx'), os.path.join(configs, 'models', 'objects'))


WATER_SKY = '''	float3 env = lerp(env0, env1, L_ambient.w);
	// [GW IX] no painted sunset in the water under a closed sky
	float2 Packed = float2(test_exp_to_shaders_3, test_exp_to_shaders_4) - 2.0f, Tens = floor(Packed * 0.1f); // GwCovers in gw_light.hlsli
	float Closed = smoothstep(0.6f, 0.8f, lerp(Tens.x * 0.01f, Packed.x - Tens.x * 10.0f, Tens.y * 0.001f));
	env = lerp(env, dot(env, float3(0.3f, 0.59f, 0.11f)), 0.85f * Closed);
'''
COMBINED = '    float3 Color = Occ * Ambient + Light;\n'
LIGHT_COMBINED = '''	[branch]
	if (GwClosed() > 0.0f)
		Ambient *= GwShadeTint(CompureDiffuseIrradance(O.Normal, 1.0f) + 0.001f);
    float3 Color = Occ * Ambient * GwShade() * GwShadeCool() + Light * GwSunlight();
	if (O.MaterialID == FOLIAGE_ID)
		Color *= GwReeds(O.Color);
'''
HAZE_PLACE = '    float Fog = saturate(O.ViewDist * fog_params.w + fog_params.x);\n'
LIGHT_HAZE = '''	// [GW IX] haze
	if (O.Depth > 0.02f)
	{
		float3 SkyThere = CompureSpecularIrradance(O.View, 1.0f, 0.6f) * GwSkyGain();
		SkyThere *= GwShadeTint(SkyThere);
		Color = lerp(Color, GwHazeColor(SkyThere, Ldynamic_color.xyz, -dot(O.View, Ldynamic_dir.xyz)), GwHaze(O.ViewDist, O.Hemi));
	}

'''
SKY_PICTURE = """	// [GW IX] clouds that are made and drift; without gw_clouds.script the painted sky, made smooth
	float3 Straight = normalize(I.p);
	float Pixel = max(length(ddx(Straight)), length(ddy(Straight)));
	float3 sky, Sight;
	GwCloudLook Clouds = (GwCloudLook)0;
	[branch]
	if (test_exp_to_shaders_3 > 1.9f)
	{
		GwPalette Colors = GwPaletteOf(s_sky0, smp_rtlinear, GwDay());
		[branch]
		if (I.factor.w > 0.002f)
			Colors = GwMix(Colors, GwPaletteOf(s_sky1, smp_rtlinear, GwDay()), I.factor.w);
		float3 Sun = -normalize(L_sun_dir_w.xyz);
		float Cover = GwCoverAt(Straight), Shine = GwDay() * GwClear();
		sky = GwUnderClouds(GwClearSky(Colors, Straight), smoothstep(0.6f, 0.8f, Cover));
		sky += Colors.Bright * pow(saturate(dot(Straight, Sun)), 24.0f) * 0.22f * Shine * (1.0f - Cover);
		Sight = sky;
		float Grain = frac(52.9829189f * frac(dot(floor(I.hpos.xy), float2(0.06711056f, 0.00583715f))));
		Clouds = GwClouds(Colors, Straight, Sun, Cover, GwDarkClouds(), Shine, Grain, Pixel, timers.x);
		sky = sky * (1.0f - Clouds.Cover) + Clouds.Color;
	}
	else
	{
		TexCoord = Straight + GwFray(Straight, Pixel, timers.x);
#ifndef USE_FULL_SKY_SPHERE
		RemapVector(TexCoord);
#endif
		float4 Picture = GwSkyPicture(s_sky0, smp_rtlinear, TexCoord);
		[branch]
		if (I.factor.w > 0.002f)
			Picture = lerp(Picture, GwSkyPicture(s_sky1, smp_rtlinear, TexCoord), I.factor.w);
		sky = Picture.xyz * GwCloudDetail(Straight, Picture.w, Pixel);
		Sight = Picture.xyz;
	}

	float3 Stars = 0.0f;
	float Seen = GwStarsSeen(Sight) * (1.0f - GwDay()) * pow(saturate(1.0f - Clouds.Cover), 4.0f);
	[branch]
	if (Seen > 0.0f)
		Stars = GwStars(Straight, Pixel, timers.x) * Seen;
"""

WATER_DROPS = '''Navg).xyz);

	// [GW IX] rain; none under a roof, where the sky does not reach
	GwRain Drops = (GwRain)0;
	float2 DropsX = ddx(I.pos.xz), DropsY = ddy(I.pos.xz);
	float OpenSky = rain_params.x * smoothstep(0.05f, 0.2f, I.c0.w);
	[branch]
	if (OpenSky > 0.01f)
	{
		Drops = GwWaterRain(I.pos.xz, I.v2point, DropsX, DropsY, OpenSky);
		Drops.Slope *= 1.0f - base.w;
		Nw = normalize(Nw - float3(Drops.Slope.x, 0.0f, Drops.Slope.y));
	}
'''
WATER_CRESTS = '''	float2 Ripple = GwRippleShade(Drops, I.v2point);
	final = final * Ripple.x + color * Ripple.y;
	// a film of water over sand and boards does not splash
#ifdef USE_SOFT_WATER
	Drops.Spray *= smoothstep(0.01f, 0.06f, waterDepth);
#endif
	final = lerp(final, color, Drops.Spray);
	alpha = max(alpha, Drops.Spray);

'''
PUDDLE_SCREEN = '''
// [GW IX] puddles
#include "gw_puddles_screen.hlsli"

'''
PUDDLE_LAY = '''
	// [GW IX] the water: World is not HUD, not a model, not a leaf
	float Water = 0.0f, Damp = 0.0f;
	float3 PuddleUp = -Ldynamic_dir.xyz;
	[branch]
	if (RainDensity.z > 0.01f && M.Depth > 0.02f && M.MaterialID != OBJECT_ID && M.MaterialID != FOLIAGE_ID && dot(M.Normal, PuddleUp) > 0.3f)
	{
		float Level = GwPuddleLevel(WorldPoint.xz, RainDensity.z);
		[branch]
		if (Level > -0.14f)
		{
			Level -= (1.0f - GwLevelGround(M.Point, WorldX.xyz, PuddleUp, WorldZ.xyz)) * 0.25f + (1.0f - Shadow) * 0.2f + GwRelief(M.Color.xyz);
			Water = GwWater(Level) * fAtten;
			Damp = GwDamp(Level) * fAtten;
			float3 Ripple = mul((float3x3)m_V, waterSplash) * r * 0.012f;
			N = lerp(N, PuddleUp + Ripple, Water);
			s *= 1.0f - Water;
		}
	}

'''
PUDDLE_OLD_LIGHT = '''	M.Color.xyz *= 1.0f - 0.35f * Damp - 0.2f * Water;
	M.Gloss = lerp(saturate(0.8f * s + M.Gloss), 1.0f, Water);
'''
PUDDLE_PBR = '''	M.Roughness = lerp(M.Roughness, 0.03f, Water);
	M.Specular = lerp(M.Specular, 0.5f, Water);
	M.Color.xyz *= 1.0f - 0.35f * Damp - 0.2f * Water;
	M.AO = lerp(M.AO, 1.0f, Water);

'''
PUDDLE_REFLECT = '''
#ifdef USE_LEGACY_LIGHT
uniform float4 rain_params; // y = how wet the ground is

// The old G-buffer has no room for a mark, so water is a glossy level place where the puddles are
float PuddleWater(IXRayGbuffer O)
{
	float3 Up = mul((float3x3)m_V, float3(0.0f, 1.0f, 0.0f));
	[branch]
	if (rain_params.y < 0.01f || O.Depth < 0.02f || O.MaterialID == OBJECT_ID || O.MaterialID == FOLIAGE_ID || dot(O.Normal, Up) < 0.97f)
		return 0.0f;
	float3 World = mul(m_invV, float4(O.Point.xyz, 1.0f)).xyz;
	return smoothstep(0.5f, 0.95f, O.Gloss) * smoothstep(0.97f, 0.99f, dot(O.Normal, Up)) * GwWater(GwPuddleLevel(World.xz, rain_params.y));
}

float3 PuddleReflect(IXRayGbuffer O, float3 Color, float Water)
{
	[branch]
	if (Water < 0.01f)
		return Color;
	float3 Ray = reflect(O.View, O.Normal);
	float3 Mirror = CompureSpecularIrradance(Ray, saturate(O.Hemi * 1.5f + 0.2f), 0.0f);
	float3 Hit = GwTraceReflection(O.Point.xyz, Ray);
	[branch]
	if (Hit.z > 0.0f)
	{
		IXRayGbuffer H = (IXRayGbuffer)NULL;
		GbufferUnpack(uint2(Hit.xy * pos_decompression_params2.xy), H);
		float3 Seen = H.Color * (CompureDiffuseIrradance(H.Normal, H.Hemi) + L_ambient.xyz);
		Seen += s_accumulator.Load(int3(Hit.xy * pos_decompression_params2.xy, 0)).xyz;
		Mirror = lerp(Mirror, Seen, Hit.z);
	}
	float Fresnel = 0.08f + 0.92f * pow(1.0f - saturate(-dot(O.View, O.Normal)), 5.0f);
	return lerp(Color, Mirror, Fresnel * Water);
}
#endif
'''

known = xr_names(PARTICLES_XR) if PARTICLES_XR else None
missing = anomalies(known) | marsh_fog(known)
puddles()
for m in sorted(missing):
    print('! not in the mod%s: %s' % ('' if m.startswith('texture') else ' nor in the game', m))
