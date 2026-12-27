# IX options menu + "Global War" button that opens gw_war_options (gw_war_core).
# usage: python gen_ix_options.py <12_ix_ui layer dir>
# The IX ui_mm_opt_* scripts/xml are already copied into the layer by assemble.ps1 (ix_ui_files.txt).
import os, re, sys

LAYER = sys.argv[1]

def rd(p, enc='cp1251'):
    with open(p, encoding=enc, errors='replace') as f:
        return f.read()


def wr(p, s, enc='cp1251'):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding=enc, errors='replace', newline='') as f:
        f.write(s)


def must_sub(pat, rep, s, flags=0, count=0):
    s2, n = re.subn(pat, rep, s, count=count, flags=flags)
    if not n:
        raise SystemExit('gen_ix_options: pattern not found: ' + pat)
    return s2


# ---- IX options: "Global War" button next to Apply/Cancel
for name in ('ui_mm_opt.xml', 'ui_mm_opt_16.xml'):
    p = os.path.join(LAYER, r'configs\ui', name)
    x = rd(p)
    m = re.search(r'([ \t]*)<btn_accept x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"([^>]*)>(.*?)</btn_accept>', x, re.S)
    if not m:
        raise SystemExit('gen_ix_options: no btn_accept in ' + p)
    ind, bx, by, bw, bh, rest, inner = m.groups()
    inner = re.sub(r'>ui_mm_apply<', '>ui_mm_gw_war_options<', inner)
    btn = '%s<btn_gw_war x="%d" y="%s" width="%d" height="%s"%s>%s</btn_gw_war>\n' % (
        ind, int(bx) - int(bw) * 3 // 2 - 4, by, int(bw) * 3 // 2, bh, rest, inner)
    x = x[:m.start()] + btn + x[m.start():]
    wr(p, x)

p = os.path.join(LAYER, r'scripts\ui_mm_opt_main.script')
s = rd(p)
s = must_sub(r'(\tself:Register\s*\(self\.btn_cancel, "btn_cancel"\)\n)',
             r'\1\n\t-- [GW] war settings of Global War\n'
             r'\tself.btn_gw_war = self.xml:Init3tButton("main_dialog:btn_gw_war", self.dialog)\n'
             r'\tself:Register(self.btn_gw_war, "btn_gw_war")\n', s)
s = must_sub(r'(\tself:AddCallback\("btn_cancel",[^\n]*\n)',
             r'\1\tself:AddCallback("btn_gw_war",\t\t\tui_events.BUTTON_CLICKED,\tself.OnBtnGwWar,\t\t\tself)\n', s)
# axr_main_options handles opt_menu_* of gw_war_options (menu.options): keep it out of IX's window
s = must_sub(r'SendScriptCallback\("opt_menu_on_', 'SendScriptCallback("ix_opt_menu_on_', s)
if 'function options_dialog:OnShowDialog' not in s:
    s += '\n-- [GW] GW\'s main menu calls OnShowDialog after ShowDialog\nfunction options_dialog:OnShowDialog()\nend\n'
s += '''
-- [GW] Global War's own settings (war, capturing, A-Life...)
function options_dialog:OnBtnGwWar()
	if not self.gw_war_dlg then
		self.gw_war_dlg = gw_war_options.options_dialog()
		self.gw_war_dlg.owner = self
	end
	self.gw_war_dlg:SetCurrentValues()
	self.gw_war_dlg:ShowDialog(true)
	self.gw_war_dlg:OnShowDialog()
	self:HideDialog()
	self:Show(false)
end
'''
wr(p, s)
print('gen_ix_options: IX options button generated')
