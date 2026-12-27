# IX's alife_storage_manager with the war's safe file writing (war_saves).  gen_storage.py <ix script> <out>
import sys, re
src = open(sys.argv[1], encoding='cp1251', newline='').read().replace('\r\n', '\n')
def sub(a, b):
    global src
    assert src.count(a) == 1, 'gen_storage: %d x %r' % (src.count(a), a[:60])
    src = src.replace(a, b)
def cut(a, b, new):
    global src
    i = src.index(a); j = src.index(b, i)
    src = src[:i] + new + src[j:]
sub('-- m_data.actor_contacts = {}', 'm_data.actor_contacts = {}')
sub('saved_game_extension_ex	= save_extension() .. "_data"', 'saved_game_extension_ex	= ".scoc"')
sub('	--RegisterScriptCallback("on_pstor_load_all",on_pstor_load_all)', '	RegisterScriptCallback("on_pstor_load_all",on_pstor_load_all)')
cut('	local data = marshal.encode(m_data)', '	--printf("CALifeStorageManager_before_save FINISHED")', '	war_saves.encode_and_write(fname, m_data)\n\n')
cut('	local savegame = io.open(path,"rb")', '	--ProcessEventQueueState(m_data,false)', '''	local loaded = war_saves.read_and_decode(fname)
	if not loaded then
		return
	end
	m_data = loaded
	m_data.se_object = m_data.se_object or {}
	m_data.game_object = m_data.game_object or {}
	m_data.actor_contacts = m_data.actor_contacts or {}

''')
# the framework's own per-save file is not used by the war: no extra files beside the player's saves
src = re.sub(r'\n(\s*)(SendScriptCallback\("(?:save_file_created|new_game_created|save_file_loaded)")', r'\n\1--\2', src)
open(sys.argv[2], 'w', encoding='cp1251', newline='\r\n').write(src)
