# Layer 70_gw_detail: close-up sharpness of the walls, wood and ground.
# The game lays a small "detail" picture over each surface: grain of wood, pores of concrete. The texture packs of
# layers 53, 54 and 61 came with descriptions (.thm) that have no such picture, so near the camera their surfaces are
# smeared. This layer holds only descriptions: those of the packs, with the detail of the game's own ones put back.
# No picture of IXRTR or of the packs is replaced, except OWN: there the game's old one is sharper.
# With --gamma it also takes what GAMMA itself has: ground textures (never over layers 53, 55 and 61) and gun textures
# that some models ask for and nobody has. They are other people's work and are NOT in the repository.
# usage: python gen_gw_gamma_details.py <game dir> [--gamma <GAMMA RC3>] [--packs <dir>]... [--report <file>]
import argparse, os, re, struct, sys
import gen_gw_gamma_textures as g

OWN = ['wood\\wood_stolb'] # IXRTR's is 512 wide, the game's 1024
NAME, PACKS = '70_gw_detail', ('53', '54', '61')
PARAM, DETAIL, DIFFUSE_DETAIL, BUMP_DETAIL = 0x0812, 0x0815, 1 << 23, 1 << 26
GUNS = '''wpn_handguard_ak_molot_vepr_km_vpo_209 wpn_mag_ak74_izhmash_6l23_545x39_30 wpn_mount_pp-19-01_izhmash_izh-9x19_sb9
wpn_muzzle_ak74_izhmash_ak102_std_556x45 wpn_pistolgrip_ak_izhmash_ak74_plastic wpn_reciever_ak74_izhmash_ak74m
wpn_sight_rear_ak_izhmash_ak105 wpn_silencer_tgpa wpn_stock_ak74m_izhmash_ak74m wpn_weapon_ak74_kolodka_diff
wpn_weapon_ak74n_bolt_diff wpn_weapon_izhmash_ak105_545x39'''.split()


def chunks(path):
    with open(path, 'rb') as f:
        return list(g.thm_chunks(f.read()))


def detail_of(path):
    """(name, flags, chunk) of the detail that a description switches on, or None"""
    c = dict(chunks(path))
    if PARAM not in c or DETAIL not in c or len(c[PARAM]) < 8:
        return None
    name, flags = c[DETAIL].split(b'\0')[0].decode('cp1251').lower(), struct.unpack_from('<I', c[PARAM], 4)[0]
    return (name, flags & (DIFFUSE_DETAIL | BUMP_DETAIL), c[DETAIL]) if name and flags & (DIFFUSE_DETAIL | BUMP_DETAIL) else None


def with_detail(path, flags, chunk):
    out = b''
    for i, c in chunks(path):
        if i == PARAM:
            old = struct.unpack_from('<I', c, 4)[0] & ~(DIFFUSE_DETAIL | BUMP_DETAIL)
            c = c[:4] + struct.pack('<I', old | flags) + c[8:]
        elif i == DETAIL:
            c = chunk
        out += struct.pack('<II', i, len(c)) + c
    return out


def used(levels):
    """how many maps ask for each texture"""
    count = {}
    for d in sorted(os.listdir(levels)):
        p = os.path.join(levels, d, 'level')
        if not os.path.isfile(p):
            continue
        with open(p, 'rb') as f:
            while True:
                h = f.read(8)
                if len(h) < 8:
                    break
                i, s = struct.unpack('<II', h)
                if i == 2:
                    names = {n.split(b'/')[-1].split(b',')[0].decode('cp1251').lower() for n in f.read(s)[4:].split(b'\0') if b'/' in n}
                    for n in names:
                        count[n] = count.get(n, 0) + 1
                    break
                f.seek(s, 1)
    return count


def size(path):
    with open(path, 'rb') as f:
        h, w = struct.unpack_from('<2I', f.read(20), 12)
    return w, h


def main():
    a = argparse.ArgumentParser()
    a.add_argument('game')
    a.add_argument('--gamma')
    a.add_argument('--packs', action='append', default=[])
    a.add_argument('--report')
    args = a.parse_args()
    addons = os.path.join(args.game, 'ixr_addons')
    base = {k: v for k, v in g.index(os.path.join(args.game, 'gamedata')).items() if k.startswith('textures\\')}
    # who has the file in the end, and the best description with a detail below the packs
    last, whose, plain = dict(base), {}, dict(base)
    for d in sorted(os.listdir(addons)):
        if os.path.isdir(os.path.join(addons, d)) and d != NAME:
            files = {k: v for k, v in g.index(os.path.join(addons, d)).items() if k.startswith('textures\\')}
            last.update(files)
            whose.update((k, d) for k in files)
            if d[:2] < '50':
                plain.update(files)
    g.OUT, g.ARGS, g.GAME = addons, argparse.Namespace(max=2048), last
    layer, log = g.Layer(NAME), []

    means, done, had = {}, 0, 0
    for k in sorted(last):
        if not k.endswith('.thm') or whose.get(k, '')[:2] not in PACKS or k not in plain:
            continue
        if detail_of(last[k]):
            had += 1
            continue
        found = detail_of(plain[k])
        if not found:
            log.append('no detail in the game either: ' + k)
            continue
        name, flags, chunk = found
        d = 'textures\\' + name
        if d + '.dds' not in last:
            log.append('detail not found: %s for %s' % (name, k))
            continue
        if d + '_bump.dds' not in last or d + '_bump#.dds' not in last:
            flags &= ~BUMP_DETAIL
        if name not in means:
            try:
                means[name] = g.Dds(last[d + '.dds']).mean()
            except ValueError as e:
                means[name] = e
        if flags:
            layer.put(k, with_detail(last[k], flags, chunk))
            done += 1
    for n in OWN:
        n = 'textures\\' + n
        for tail in ('.dds', '.thm'):
            with open(base[n + tail], 'rb') as f:
                layer.put(n + tail, f.read())
    print('details put back: %d, had one already: %d' % (done, had))
    for n, m in sorted(means.items()):
        log.append('detail %s mean %s' % (n, m))

    if args.gamma:
        for root, dirs, _ in os.walk(args.gamma):
            dirs.sort()
            if os.path.basename(root).lower() != 'gamedata':
                continue
            dirs[:] = []
            if not os.path.isdir(os.path.join(root, 'textures')):
                continue
            files = g.index(root)
            for n in GUNS:
                n = 'textures\\wpn\\' + n
                if n + '.dds' in files and n + '.dds' not in last and n + '.dds' not in layer.done:
                    g.take(layer, files, n)
                    log.append('gun %s from %s' % (n, root))
            if 'bleak fall' in root.lower():
                for n in list(g.mains(files, ['grnd'])):
                    if n + '.dds' in last:
                        who = whose.get(n + '.dds', 'game')
                        log.append('ground %s %s, ours %s from %s' % (n, size(files[n + '.dds']), size(last[n + '.dds']), who))
                        if who[:2] not in ('53', '55', '61'):
                            g.take(layer, files, n, match='colour')
    layer.report()

    if args.report:
        count, packs = used(os.path.join(args.game, 'gamedata', 'levels')), []
        for p in args.packs:
            for root, dirs, _ in os.walk(p):
                if os.path.basename(root).lower() == 'gamedata':
                    dirs[:] = []
                    packs.append((root, g.index(root)))
        with open(args.report, 'w', encoding='utf-8') as f:
            f.write('\n'.join(log) + '\n\nSMALL: maps, texture, size, layer | what the packs have\n')
            for n, c in sorted(count.items(), key=lambda x: -x[1]):
                k = 'textures\\' + n + '.dds'
                if k not in last or n.startswith(('terrain', 'detail', 'glow', 'fx', 'pfx')):
                    continue
                w, h = size(last[k])
                if w * h < 1024 * 1024:
                    more = ['%s %dx%d' % ((os.path.relpath(r, os.path.commonpath(args.packs)),) + size(x[k])) for r, x in packs if k in x and size(x[k])[0] * size(x[k])[1] > w * h]
                    f.write('%d %s %dx%d %s | %s\n' % (c, n, w, h, whose.get(k, 'game')[:2], '; '.join(more)))


main()
