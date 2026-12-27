# GW's text files replace IX's files of the same name, and lose the strings IX has there that
# GW doesn't (UI, CoC tasks, level names...). Writes those strings to text/<lang>/gw_ix_restored.xml
# in the war layer.   restore_ix_strings.py <ix_root> <gw_gamedata> <war_layer>
import os, re, sys
ix_root, gw, war = sys.argv[1:4]
for lang in ('rus', 'eng'):
    gdir = os.path.join(gw, 'configs', 'text', lang)
    if not os.path.isdir(gdir): continue
    gw_ids = set()
    for f in os.listdir(gdir):
        gw_ids |= set(re.findall(r'<string\s+id="([^"]+)"', open(os.path.join(gdir, f), encoding='utf-8', errors='replace').read()))
    ix = {}
    for layer in ('gamedata', 'gamedata_coc'):
        d = os.path.join(ix_root, layer, 'configs', 'text', lang)
        if os.path.isdir(d):
            for f in os.listdir(d): ix[f.lower()] = os.path.join(d, f)
    out = []
    for f, p in sorted(ix.items()):
        if not os.path.exists(os.path.join(gdir, f)) or f.startswith('mod_'): continue
        raw = open(p, 'rb').read()
        enc = 'utf-8' if b'encoding="utf-8"' in raw[:100].lower() else 'cp1251'
        s = raw.decode(enc, errors='replace')
        for m in re.finditer(r'(?s)<string\s+id="([^"]+)".*?</string>', s):
            if m.group(1) not in gw_ids and not m.group(1).startswith('ls_tip_'):  # tips: gen_gw_tips.py
                out.append(m.group(0)); gw_ids.add(m.group(1))
    if out:
        dst = os.path.join(war, 'configs', 'text', lang, 'gw_ix_restored.xml')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'w', encoding='cp1251', errors='replace', newline='\r\n') as fo:
            fo.write('<?xml version="1.0" encoding="windows-1251"?>\n<string_table>\n\t' + '\n\t'.join(out) + '\n</string_table>\n')
    print(f'  restore_ix_strings: {lang} {len(out)}')
