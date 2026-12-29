# Settings of the picture in the IX options menu:
#   tab Video: Low Latency under the resolution, the button of the colour window
#   "Advanced": height of the grass, made sky, haze over water, puddles
#   colour window: sliders over the running game, every move is seen at once
# usage: python gen_gw_options.py <dir with configs\ and scripts\ of the menu, after gen_ix_options.py>
# The console commands are in src\Layers\xrRender\xrRender_console.cpp (r4_color_*, r4_grass_height...)
import os, re, sys

ROOT = sys.argv[1]


def rd(*p):
    with open(os.path.join(ROOT, *p), encoding='cp1251', errors='replace') as f:
        return f.read()


def wr(s, *p):
    p = os.path.join(ROOT, *p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='cp1251', newline='\n') as f:
        f.write(s)


def put(s, old, new):
    if s.count(old) != 1:
        raise SystemExit('gen_gw_options: found %d times, not once: %s' % (s.count(old), old))
    return s.replace(old, new)


# command, text, default
COLOURS = [('r4_color_exposure', 'gw_opt_exposure', 1), ('rs_c_brightness', 'ui_mm_brightness', 1),
           ('rs_c_contrast', 'ui_mm_contrast', 1), ('rs_c_gamma', 'ui_mm_gamma', 1),
           ('r4_color_saturation', 'gw_opt_saturation', 1), ('r4_color_red', 'gw_opt_red', 1),
           ('r4_color_green', 'gw_opt_green', 1), ('r4_color_blue', 'gw_opt_blue', 1),
           ('r4_color_grade', 'gw_opt_grade', 1), ('r4_color_sharpness', 'gw_opt_sharpness', 1)]

TEXTS = {
    'gw_opt_color': ('Цветокоррекция', 'Colour correction'),
    'gw_opt_color_live': ('Картинка меняется сразу. 100 = как задумано.', 'You see every change at once. 100 = as intended.'),
    'gw_opt_color_no_game': ('Загрузи сейв и открой это окно в игре: тогда видно, что крутишь. 100 = как задумано.',
                             'Load a save and open this window in the game to see what you change. 100 = as intended.'),
    'gw_opt_color_reset': ('Сбросить', 'Reset'),
    'gw_opt_color_close': ('Готово', 'Done'),
    'gw_opt_exposure': ('Экспозиция', 'Exposure'),
    'gw_opt_saturation': ('Насыщенность', 'Saturation'),
    'gw_opt_red': ('Красный', 'Red'),
    'gw_opt_green': ('Зелёный', 'Green'),
    'gw_opt_blue': ('Синий', 'Blue'),
    'gw_opt_grade': ('Палитра Зоны', 'Palette of the Zone'),
    'gw_opt_sharpness': ('Резкость', 'Sharpness'),
    'gw_opt_active': ('Работа в фоне', 'Run in background'),
    'gw_opt_low_latency': ('Low Latency', 'Low Latency'),
    'gw_opt_look': ('Зона', 'The Zone'),
    'gw_opt_grass_height': ('Высота травы', 'Height of grass'),
    'gw_opt_sky': ('Генерация неба', 'Generated sky'),
    'gw_opt_haze': ('Дымка у воды (ночь)', 'Haze at water (night)'),
    'gw_opt_puddles': ('Размер луж', 'Size of puddles'),
}

XML = '''
	<gw_color x="600" y="150" width="400" height="446">
		<back x="0" y="0" width="400" height="446" stretch="1">
			<texture>ui_inGame2_screen_4</texture>
		</back>
		<cap x="20" y="14" width="360" height="24">
			<text r="210" g="210" b="210" font="letterica18" align="c" vert_align="c">gw_opt_color</text>
		</cap>
		<scroll_v x="20" y="44" width="364" height="302"
			right_ident="0" left_ident="0" top_indent="0" bottom_indent="0"
			vert_interval="0" always_show_scroll="0"/>
		<hint x="24" y="352" width="352" height="40">
			<text r="150" g="150" b="150" font="letterica16" align="c" vert_align="c" complex_mode="1"/>
		</hint>
		<btn_reset x="92" y="404" width="104" height="24" stretch="1">
			<text align="c" font="letterica16">gw_opt_color_reset</text>
			<texture>ui_inGame2_button</texture>
			<text_color>
				<e r="210" g="210" b="210"/>
			</text_color>
		</btn_reset>
		<btn_close x="204" y="404" width="104" height="24" stretch="1">
			<text align="c" font="letterica16">gw_opt_color_close</text>
			<texture>ui_inGame2_button</texture>
			<text_color>
				<e r="210" g="210" b="210"/>
			</text_color>
		</btn_close>
	</gw_color>
	<gw_btn_color x="294" y="268" width="130" height="24" stretch="1">
		<text align="c" font="letterica16">gw_opt_color</text>
		<texture>ui_inGame2_button</texture>
		<text_color>
			<e r="210" g="210" b="210"/>
		</text_color>
	</gw_btn_color>
'''

for name in ('ui_mm_opt.xml', 'ui_mm_opt_16.xml'):
    x = rd('configs', 'ui', name)
    end = x.rindex('</w>')
    wr(x[:end].rstrip() + '\n' + XML + x[end:], 'configs', 'ui', name)

for n, lang in enumerate(('rus', 'eng')):
    wr('<?xml version="1.0" encoding="windows-1251"?>\n<string_table>\n' + ''.join(
        '\t<string id="%s">\n\t\t<text>%s</text>\n\t</string>\n' % (k, v[n]) for k, v in TEXTS.items())
       + '</string_table>\n', 'configs', 'text', lang, 'gw_options.xml')

# ---- tab Video
s = rd('scripts', 'ui_mm_opt_video.script')
s, n = re.subn(r'\n\thandler:addTrack\(self, true, "ui_mm_(?:brightness|contrast|gamma)"[^\n]*', '', s)
if n != 3:
    raise SystemExit('gen_gw_options: %d colour tracks in ui_mm_opt_video, not 3' % n)
line = '\thandler:addComboBox(self, true, "ui_mm_resolution", "vid_mode", 7, false, system_depends.sdVidRestart)\n'
s = put(s, line, line + '\thandler:addCheck(self, true, "gw_opt_low_latency", "r4_low_latency", system_depends.sdNothing)\n')
s = put(s, '"ui_rs_device_active"', '"gw_opt_active"') # it had no Russian text
line = '\thandler:Register(self.btn_advanced, "btn_advanced_graphic")\n'
s = put(s, line, line + '''
	self.btn_gw_color = xml:Init3tButton("gw_btn_color", self)
	handler:Register(self.btn_gw_color, "btn_gw_color")
''')
wr(s, 'scripts', 'ui_mm_opt_video.script')

# ---- Advanced
s = rd('scripts', 'ui_mm_opt_video_adv.script')
line = '\thandler:lineFrame(self, all_modes, "st_surface_options")\n'
s = put(s, line, '''	-- [GW] our own picture
	handler:lineFrame(self, mode_4, "gw_opt_look")

	handler:addTrack(self, mode_4, "gw_opt_grass_height", "r4_grass_height", 0.05, false, "float", true, system_depends.sdNothing, nil, 100)
	handler:addCheck(self, mode_4, "gw_opt_sky", "r4_sky_clouds", system_depends.sdNothing)
	handler:addTrack(self, mode_4, "gw_opt_haze", "r4_water_haze", 0.05, false, "float", true, system_depends.sdNothing, nil, 100)
	handler:addCheck(self, mode_4, "ui_mm_puddles", "r4_puddles", system_depends.sdNothing)
	handler:addTrack(self, mode_4, "gw_opt_puddles", "r4_puddles_amount", 0.05, false, "float", true, system_depends.sdNothing, nil, 100)

''' + line)
old = '\thandler:addCheck(self, mode_4, "ui_mm_puddles", "r4_puddles", system_depends.sdNothing)\n'
at = s.rindex(old)
s = s[:at] + s[at + len(old):]
if s.count('"r4_puddles"') != 1:
    raise SystemExit('gen_gw_options: r4_puddles must be in the menu once')
wr(s, 'scripts', 'ui_mm_opt_video_adv.script')

# ---- the colour window
wr('''-- [GW] Colour correction: sliders beside the running game. Made by gen_gw_options.py
class "opt_gw_color" (CUIWindow)

function opt_gw_color:__init() super()
end

function opt_gw_color:__finalize()
end

function opt_gw_color:InitControls(xml, handler)
	self:SetAutoDelete(true)
	xml:InitWindow("gw_color", 0, self)
	xml:InitStatic("gw_color:back", self)
	xml:InitTextWnd("gw_color:cap", self)
	self.hint = xml:InitTextWnd("gw_color:hint", self)

	self.focusList = {}
	self.scroll_v = xml:InitScrollView("gw_color:scroll_v", self)
%s
	handler:Register(xml:Init3tButton("gw_color:btn_reset", self), "btn_gw_color_reset")
	handler:Register(xml:Init3tButton("gw_color:btn_close", self), "btn_gw_color_close")
end

function opt_gw_color:Reset()
	local console = get_console()
%s
	COptionsManager():SetCurrentValues("mm_opt_gw_color")
end
''' % (''.join('\thandler:addTrack(self, true, "%s", "%s", 0.01, false, "float", true, system_depends.sdApplyOnChange, nil, 100)\n'
               % (t, c) for c, t, d in COLOURS),
       '\n'.join('\tconsole:execute("%s %g")' % (c, d) for c, t, d in COLOURS)), 'scripts', 'ui_mm_opt_gw_color.script')

s = rd('scripts', 'ui_mm_opt_main.script')
s = put(s, '\tself.xml:InitStatic			("background", self)\n', '\tself.gw_background = self.xml:InitStatic("background", self)\n')
s = put(s, '\tself.dlg_controller_layout:SetWindowName("dlg_controller_layout")\n',
        '''	self.dlg_controller_layout:SetWindowName("dlg_controller_layout")

	-- [GW] colour correction
	self.dlg_gw_color = ui_mm_opt_gw_color.opt_gw_color()
	self.dlg_gw_color:SetWindowName("dlg_gw_color")
	self.dlg_gw_color:InitControls(self.xml, self)
	self.dlg_gw_color:Show(false)
	self:AttachChild(self.dlg_gw_color)
''')
s = put(s, '\topt:SaveBackupValues("mm_opt_video_adv")\n', '''	opt:SaveBackupValues("mm_opt_video_adv")

	opt:SetCurrentValues("mm_opt_gw_color")
	opt:SaveBackupValues("mm_opt_gw_color")
''')
s = put(s, '\topt:SaveValues("mm_opt_video_adv")\n', '\topt:SaveValues("mm_opt_video_adv")\n\topt:SaveValues("mm_opt_gw_color")\n')
s = put(s, '\topt:UndoGroup			("mm_opt_video_adv")\n',
        '\topt:UndoGroup			("mm_opt_video_adv")\n\topt:UndoGroup			("mm_opt_gw_color")\n')
s = put(s, '\telseif wnd:WindowName() == "dlg_sound" then\n\t\treturn "mm_opt_sound"\n',
        '\telseif wnd:WindowName() == "dlg_gw_color" then\n\t\treturn "mm_opt_gw_color"\n'
        '\telseif wnd:WindowName() == "dlg_sound" then\n\t\treturn "mm_opt_sound"\n')
line = '\tself:AddCallback("btn_simply_graphic",	ui_events.BUTTON_CLICKED,	self.OnSimplyGraphic,		self)\n'
s = put(s, line, line + '''	self:AddCallback("btn_gw_color",		ui_events.BUTTON_CLICKED,	self.OnGwColorOpen,			self)
	self:AddCallback("btn_gw_color_close",	ui_events.BUTTON_CLICKED,	self.OnGwColorClose,		self)
	self:AddCallback("btn_gw_color_reset",	ui_events.BUTTON_CLICKED,	self.OnGwColorReset,		self)
''')
s = put(s, '\t\t\tif dik == DIK_keys.DIK_ESCAPE then\n\t\t\t\tif self.dlg_video_adv:IsShown() then\n',
        '\t\t\tif dik == DIK_keys.DIK_ESCAPE then\n\t\t\t\tif self.dlg_gw_color:IsShown() then\n\t\t\t\t\tself:OnGwColorClose()\n'
        '\t\t\t\telseif self.dlg_video_adv:IsShown() then\n')
s = put(s, '\tif res==false and not self.dlg_controller_layout:IsShown() then\n',
        '''	if res==false and self.dlg_gw_color:IsShown() then
		if gamepad_action == ui_events.WINDOW_KEY_PRESSED and dik_to_bind(dik, action_groups.agUIGeneral) == key_bindings.kUI_BACK then
			self:OnGwColorClose()
		end
		return true
	end

	if res==false and not self.dlg_controller_layout:IsShown() then
''')
s = s.rstrip() + '''

-- [GW] The colour window: the options and the picture behind them go away, the game is seen while the sliders move
function options_dialog:OnGwColorOpen()
	local in_game = level.present() and db.actor ~= nil
	self.dlg_gw_color.hint:SetTextST(in_game and "gw_opt_color_live" or "gw_opt_color_no_game")
	self.dialog:Show(false)
	self.gw_background:Show(not in_game)
	self.dlg_gw_color:Show(true)
	main_menu.get_main_menu():gw_show_world(in_game)
end

function options_dialog:OnGwColorClose()
	main_menu.get_main_menu():gw_show_world(false)
	self.dlg_gw_color:Show(false)
	self.gw_background:Show(true)
	self.dialog:Show(true)
end

function options_dialog:OnGwColorReset()
	self.dlg_gw_color:Reset()
end
'''
wr(s, 'scripts', 'ui_mm_opt_main.script')
print('gen_gw_options: done')
