# Crash "xr_logic:368 attempt to call a nil value": trade configs ask for conditions no script has. Adds them, and a missing condition or effect is logged once instead of a crash.
import sys;S,O=sys.argv[1]+"/",sys.argv[2]+"/"   # scripts folder of the game, folder for the two files
def rep(o,a,b):
    a=a.replace(b'\n',b'\r\n');b=b.replace(b'\n',b'\r\n');assert o.count(a)==1,(o.count(a),a);return o.replace(a,b)
o=open(S+'xr_logic.script','rb').read()
o=rep(o,b"""				if not xr_conditions[infop.func] then
					printf("pick_section_from_condlist: function '%s' is not defined in xr_conditions.script",infop.func)
				end
				if xr_conditions[infop.func](actor, npc, infop.params) then
""",b"""				if not xr_conditions[infop.func] then
					-- a config asks for a condition that no script has: it counts as not met, the game goes on
					missing_function("xr_conditions", infop.func)
					infop_conditions_met = false
					break
				end
				if xr_conditions[infop.func](actor, npc, infop.params) then
""")
o=rep(o,b"""					if not xr_effects[infop.func] then
						printf("object '%s': pick_section_from_condlist: function '%s' is not defined in xr_effects.script",npc and npc:name(),infop.func)
					end
					if infop.params then
""",b"""					if not xr_effects[infop.func] then
						missing_function("xr_effects", infop.func)
					elseif infop.params then
""")
o=rep(o,b"""function pick_section_from_condlist(actor, npc, condlist, p)
""",b"""local missing_told = {}
function missing_function(where, name)
	local key = where .. "." .. tostring(name)
	if not missing_told[key] then
		missing_told[key] = true
		printf("! pick_section_from_condlist: function '%s' is not defined", key)
	end
end

function pick_section_from_condlist(actor, npc, condlist, p)
""")
open(O+'xr_logic.script','wb').write(o)
c=open(S+'xr_conditions.script','rb').read()
c=rep(c,b"""	return has_alife_info("achieved_heavy_pockets")
end
""",b"""	return has_alife_info("achieved_heavy_pockets")
end

-- These are asked for by the trade configs (CoP's own achievements and the later steps of the rich one)
function heavy_pockets_functor_2(actor,npc,p)
	return has_alife_info("achieved_heavy_pockets_2")
end

function heavy_pockets_functor_3(actor,npc,p)
	return has_alife_info("achieved_heavy_pockets_3")
end

function heavy_pockets_functor_4(actor,npc,p)
	return has_alife_info("achieved_heavy_pockets_4")
end

function heavy_pockets_functor_5(actor,npc,p)
	return has_alife_info("achieved_heavy_pockets_5")
end

function wealthy_functor(actor,npc,p)
	return has_alife_info("achieved_heavy_pockets")
end

function information_dealer_functor(actor,npc,p)
	return has_alife_info("achieved_infopreneur")
end

function friend_of_stalkers_functor(actor,npc,p)
	return is_faction_friend_to_actor(actor, npc, {"stalker"})
end
""")
open(O+'xr_conditions.script','wb').write(c)
