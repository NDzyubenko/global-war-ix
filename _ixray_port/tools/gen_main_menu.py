# IX's ui_main_menu with the war's buttons, keys and saving rules (war_menu).  gen_main_menu.py <ix script> <out>
import sys, re
src = open(sys.argv[1], encoding='cp1251', newline='').read().replace('\r\n', '\n')
def sub(a, b, n=1):
    global src
    assert src.count(a) == n, 'gen_main_menu: %d x %r' % (src.count(a), a[:60])
    src = src.replace(a, b)
def body(name, new):  # the whole body of a method
    global src
    src, n = re.subn(r'(\nfunction main_menu:%s\(\)[^\n]*\n).*?\nend' % name, lambda m: m.group(1) + new + '\nend', src, count=1, flags=re.S)
    assert n == 1, 'gen_main_menu: no ' + name
def head(name, new):
    sub('\nfunction main_menu:%s()\n' % name, '\nfunction main_menu:%s()\n%s\n' % (name, new))
sub('SendScriptCallback("main_menu_on_init_controlls", self)', 'war_menu.controls(self)')
sub('SendScriptCallback("main_menu_on_init_callbacks", self)', 'war_menu.callbacks(self)')
sub('SendScriptCallback("main_menu_update", self)', 'war_menu.update(self)')
sub('"Call of Chernobyl ver. " .. (_G.GAME_VERSION)', 'war_menu.version()')
src = src.replace('GetModule("ixr_options")', 'war_menu.ix_options()')
body('OnButton_credits_clicked', '\twar_menu.new_game(self) -- the button of the war\'s xml')
body('ShowFactionUI', '\twar_menu.show_factions(self)')
head('OnButton_last_save', '\tif war_menu.load_newest() then return end')
head('OnButton_save_clicked', '\tif not war_menu.can_save() then return end')
sub('\tself.opt_dlg:ShowDialog(true)\n', '\tself.opt_dlg:ShowDialog(true)\n\tself.opt_dlg:OnShowDialog()\n')
sub('\t\tif dik == DIK_keys.DIK_Q then\n', '\t\tif war_menu.key(self, dik, bind) then return true end\n\t\tif dik == DIK_keys.DIK_Q then\n')
for l in ('eng', 'rus'): sub('console:execute("language %s")' % l, 'console:execute("language %s")\n\tconsole:execute("cfg_save")' % l)
open(sys.argv[2], 'w', encoding='cp1251', newline='\r\n').write(src)
