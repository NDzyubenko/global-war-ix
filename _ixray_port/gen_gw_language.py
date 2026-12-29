#!/usr/bin/env python3
"""English of the war: merges a player's translation (another author's, not in this repository) into the game's texts.
python3 gen_gw_language.py <game gamedata copy> <translation gamedata> <output gamedata>
What it does: takes the translation's text for a string unless ours carries a renamed faction or is newer, repairs broken letters,
adds the strings that existed only in Russian (gw_language/own_eng.txt) and a table for texts written right in the gameplay files."""
import os, re, sys
from xml.sax.saxutils import escape, quoteattr, unescape
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gw_language")
game, tr, out = sys.argv[1:4]
CY = re.compile("[А-Яа-яЁё]")
OURS = re.compile(r"\bWard|\bSpark|@")                          # factions renamed by the mod, name tokens
THEIRS = re.compile(r"\bISG|\bIRG|\bVar(yag|ang)", re.I)
KEEP = re.compile(r"ui_mm_(list_speed_spawn_item|releaser|leaders)_|st_dialog_explorer_choose_smart_cost_sms$|(y04_pole|sr_to_pol_lc)$")
KEEP_FILES = ("stcop_", "st_items_weapons_attachments", "st_smart_names", "ui_st_", "no use", "gw_", "ixr_", "openxray")

def read(p):
    b = open(p, "rb").read()
    head = b[:200].decode("latin1").lower()
    try:
        return b.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return b.decode("cp1251", "surrogateescape"), "cp1251"

STR = re.compile(r'(<string\s+id\s*=\s*")([^"]*)("[^>]*>)(.*?)(</string>)', re.S)
TXT = re.compile(r"(<text[^>]*>)(.*?)(</text>)", re.S)
COM = re.compile(r"<!--.*?-->", re.S)

def files(d):
    return sorted((f for f in os.listdir(d) if f.endswith(".xml") and not f.startswith("mod_")), key=str.lower)

def table(d):
    t = {}
    for f in files(d):
        for m in STR.finditer(COM.sub("", read(os.path.join(d, f))[0])):
            x = TXT.search(m[4])
            t[m[2]] = (f, x[2] if x else "")
    return t

def pairs(name):
    r = {}
    for l in open(os.path.join(HERE, name), encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            k, v = l.rstrip("\n").split(" = ", 1)
            r[k] = v
    return r

def repair(s):
    s = s.replace("В«", "«").replace("В»", "»").replace("вЂ”", "—")
    s = re.sub(r"(?<=[A-Za-z])Й", "…", s)                       # an ellipsis read in a wrong code page
    s = re.sub(r"(?<=[A-Za-z0-9])Ё", "®", s)
    return s.replace("12,7х55", "12.7x55").replace("Again-таки", "Then again")

eng_dir, rus_dir, tr_dir = (os.path.join(*p) for p in ((game, "configs/text/eng"), (game, "configs/text/rus"), (tr, "configs/text/eng")))
eng, rus, new = table(eng_dir), table(rus_dir), table(tr_dir)
own = pairs("own_eng.txt")
stat = {"translation": 0, "own": 0, "repaired": 0, "added": 0}
os.makedirs(os.path.join(out, "configs/text/eng"), exist_ok=True)
os.makedirs(os.path.join(out, "configs/text/rus"), exist_ok=True)

def better(f, i, old):
    if i in own and (not old.strip() or CY.search(old)):
        stat["own"] += 1
        return escape(own[i])
    n = new.get(i, ("", ""))[1]
    if n.strip() and not CY.search(n) and not THEIRS.search(n) and n != old:
        broken = not old.strip() or bool(CY.search(old))
        if broken or not (OURS.search(old) or KEEP.match(i) or f.lower().startswith(KEEP_FILES)):
            stat["translation"] += 1
            return n
    r = repair(old)
    if r != old: stat["repaired"] += 1
    return r

for f in files(eng_dir):
    s, enc = read(os.path.join(eng_dir, f))
    def one(m):
        if eng.get(m[2], ("",))[0] != f or COM.search(m[4]): return m[0]
        x = TXT.search(m[4])
        if not x: return m[0]
        t = better(f, m[2], x[2])
        return m[0] if t == x[2] else m[1] + m[2] + m[3] + m[4][:x.start(2)] + t + m[4][x.end(2):] + m[5]
    r = STR.sub(one, s)
    r = re.sub(r"<(/?)td>", r"<\1text>", r)                         # texts in a wrong tag are not seen by the engine
    # a bare & and bytes outside of the code page are not XML
    r = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", r)
    if f.startswith("stcop_") and enc == "cp1251": r = "".join(c if not 0xDC80 <= ord(c) <= 0xDCFF else " " for c in r)
    if r != s:
        if enc == "cp1251":
            for a, b in (("“", '"'), ("”", '"'), ("−", "-"), ("×", "x"), ("é", "e"), ("ö", "o"), ("ü", "u")): r = r.replace(a, b) if a in "−×éöü" else r
        open(os.path.join(out, "configs/text/eng", f), "wb").write(r.encode(enc, "xmlcharrefreplace" if enc == "cp1251" else "strict"))

# strings with no English at all
names = open(os.path.join(HERE, "names_eng.txt"), encoding="utf-8").read().split()
names = dict(zip(names[::2], names[1::2]))
extra, left = {}, []
for i, (f, t) in rus.items():
    if i in eng: continue
    v = own.get(i) or names.get(t.strip())
    if v: extra[i] = v
    else: left.append(i)
stat["added"] = len(extra)

# texts written right in the gameplay files: the engine looks them up as ids, so the text itself is the id.
# The Russian table needs them too, or the engine would take the English fallback
hard = pairs("hard_eng.txt")
# Russian texts spoiled by a wrong code page: both languages get a readable one
spoiled = {}
def mend(t):
    if "Cсутству" in t or "сутствуе" in t and "отсутству" not in t: r = "Опытный сталкер. Детальная информация отсутствует."
    else: r = {"•арон": "Харон", "Њахон": "Махон"}.get(t.strip()) or ("Лидер группировки." if re.match("‹идер", t) else None)
    if r:
        spoiled[t] = r
        hard[t] = hard.get(r, "Leader of the faction.")
    return r
def phrases(p):
    r = {}
    for d in re.finditer(r'<dialog\b[^>]*?id\s*=\s*"([^"]*)"[^>]*>(.*?)</dialog>', COM.sub("", read(p)[0]), re.S):
        for h in re.finditer(r'<phrase\b[^>]*?id\s*=\s*"([^"]*)"[^>]*>(.*?)</phrase>', d[2], re.S):
            x = TXT.search(h[2])
            if x: r[d[1], h[1]] = x[2]
    return r
gp = os.path.join(game, "configs/gameplay")
for f in files(gp):
    if f.startswith("dialogs"):
        q = os.path.join(tr, "configs/gameplay", f)
        b = phrases(q) if os.path.exists(q) else {}
        for k, t in phrases(os.path.join(gp, f)).items():
            e = b.get(k, "")
            if CY.search(t) and unescape(t) not in hard:
                if e.strip() and not CY.search(e) and not THEIRS.search(e): hard[unescape(t)] = unescape(e.strip())
                else: left.append("%s %s: %s" % (f, k, t))
    elif f.startswith("character_desc") and "debug" not in f:
        for t in re.findall(r"<(?:name|bio)>([^<]*)</", COM.sub("", read(os.path.join(gp, f))[0])):
            t = unescape(t)
            m = re.fullmatch(r"Лидер (.+)", t.strip())
            if m and t not in hard: hard[t] = "Leader of the faction."
            elif CY.search(t) and t not in hard and not mend(t): left.append("%s: %s" % (f, t[:60]))

def write(lang, name, rows):
    with open(os.path.join(out, "configs/text", lang, name), "w", encoding="utf-8", newline="\r\n") as w:
        w.write('<?xml version="1.0" encoding="utf-8"?>\n<string_table>\n')
        for k, v in rows: w.write("\t<string id=%s>\n\t\t<text>%s</text>\n\t</string>\n" % (quoteattr(k, {'"': "&quot;"}), escape(v)))
        w.write("</string_table>\n")
write("eng", "gw_lang_added.xml", extra.items())
write("eng", "gw_lang_phrases.xml", hard.items())
write("rus", "gw_lang_phrases.xml", ((k, spoiled.get(k, k)) for k in hard))

# names of the leaders for the faction editor
SEC = re.compile(r"^\[(\w+)\]")
for name in ("faction_editor_config.ltx", "faction_editor_default_config.ltx"):
    s, enc = read(os.path.join(game, "configs", name))
    nl = "\r\n" if "\r\n" in s else "\n"
    rows, n = [], 0
    for l in s.split(nl):
        rows.append(l)
        m = re.match(r"(\s*)name_leader(\s*)=\s*(.*?)\s*$", l)
        if m:
            v = hard.get(m[3].replace("_", " "))
            if v is None: left.append("leader " + m[3]); continue
            rows.append("%sname_leader_eng%s= %s" % (m[1], m[2][4:] or " ", v.replace(" ", "_")))
            n += 1
    open(os.path.join(out, "configs", name), "wb").write(nl.join(rows).encode(enc))
    print(name, "leaders:", n)
print(stat, "phrases:", len(hard)); print("without English:", len(left), *left[:40], sep="\n  ")

# two buttons in the corner of the main menu (their code is in ui_main_menu and gw_language)
# the language in use cannot be pressed and wears the amber (hovered) look, the other one the plain look
BUTTON = """
	<%s x="%s" y="%s" width="87" height="30" stretch="1">
		<texture_e>ui_inGame2_button_e</texture_e>
		<texture_t>ui_inGame2_button_t</texture_t>
		<texture_h>ui_inGame2_button_h</texture_h>
		<texture_d>ui_inGame2_button_h</texture_d>
		<text font="letterica18" align="c" vert_align="c" complex_mode="0">%s</text>
		<text_color>
			<e r="200" g="206" b="202" a="255"/>
			<t r="150" g="156" b="152" a="255"/>
			<h r="255" g="240" b="205" a="255"/>
			<d r="255" g="225" b="160" a="255"/>
		</text_color>
	</%s>
"""
# under the menu: x of the left one, y (4:3 has no panel, its list is at 691..871)
PLACE = {"ui_mm_main.xml": (692, 672), "ui_mm_main_16.xml": (743.5, 522)}
os.makedirs(os.path.join(out, "configs/ui"), exist_ok=True)
os.makedirs(os.path.join(out, "scripts"), exist_ok=True)
for name, (left, top) in PLACE.items():
    s, enc = read(os.path.join(game, "configs/ui", name))
    s = re.sub(r"\s*<(russian_lang|english_lang)\b.*?</\1>", "", s, flags=re.S)
    add = "".join(BUTTON % (t, x, top, c, t) for t, x, c in (("russian_lang", left, "\u0420\u0443\u0441\u0441\u043a\u0438\u0439"), ("english_lang", round(left + 92.2, 1), "English")))
    at = s.rindex("</w>")
    s = s[:at] + (add.replace("\n", "\r\n") if "\r\n" in s else add) + s[at:]
    open(os.path.join(out, "configs/ui", name), "wb").write(s.encode(enc))
s, enc = read(os.path.join(game, "scripts/ui_pda_encyclopedia_tab.script"))
if "gw_language" not in s:
    s = s.replace("SINGLETON = SINGLETON or", 'SINGLETON = gw_language.fresh("pda_encyclopedia", SINGLETON) or')
    assert "gw_language" in s
open(os.path.join(out, "scripts/ui_pda_encyclopedia_tab.script"), "wb").write(s.encode(enc))
