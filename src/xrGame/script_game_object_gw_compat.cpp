////////////////////////////////////////////////////////////////////////////
//	Module 		: script_game_object_gw_compat.cpp
//	Description : [GW compat] game_object methods used by Global War
//	              (came from its OpenXRay fork). Data-heavy parts are
//	              forwarded to gw_ixray_compat.script.
////////////////////////////////////////////////////////////////////////////

#include "StdAfx.h"
#include "pch_script.h"
#include "script_game_object.h"
#include "ai_space.h"
#include "../xrScripts/script_engine.h"
#include "Creature.h"
#include "memory_manager.h"
#include "danger_manager.h"
#include "danger_object.h"
#include "entity_alive.h"
#include "Actor.h"
#include "actor_defs.h"
#include "InventoryOwner.h"
#include "character_rank.h"
#include "movement_manager.h"
#include "detail_path_manager.h"
#include "WeaponMagazined.h"
#include "UIGameCustom.h"
#include "../xrUI/Widgets/UIDialogWnd.h"
#include "../xrUI/UICursor.h"

using namespace luabind;

namespace
{
	constexpr const char* CompatModule = "gw_ixray_compat";

	template <typename R, typename... Args>
	bool CallCompat(const char* Name, R& Result, Args&&... args)
	{
		string256 FullName;
		xr_sprintf(FullName, "%s.%s", CompatModule, Name);

		luabind::functor<R> Func;
		if (!ai().script_engine().functor(FullName, Func))
		{
			Msg("! [GW compat] %s not found", FullName);
			return false;
		}

		Result = Func(std::forward<Args>(args)...);
		return true;
	}

	template <typename... Args>
	void CallCompatVoid(const char* Name, Args&&... args)
	{
		string256 FullName;
		xr_sprintf(FullName, "%s.%s", CompatModule, Name);

		luabind::functor<void> Func;
		if (!ai().script_engine().functor(FullName, Func))
		{
			Msg("! [GW compat] %s not found", FullName);
			return;
		}

		Func(std::forward<Args>(args)...);
	}
}

// npc:best_danger_snapshot() -> { valid, type, time, position, object_id, dependent_object_id, perceive_type }
luabind::object gw_best_danger_snapshot(CScriptGameObject* self)
{
	lua_State* L = ai().script_engine().lua();
	luabind::object Result = luabind::newtable(L);
	Result["valid"] = false;

	const CCreature* Monster = self->object().cast_creature();
	if (!Monster)
		return Result;

	const CDangerObject* Danger = Monster->memory().danger().selected();
	if (!Danger)
		return Result;

	Result["valid"] = true;
	Result["type"] = u32(Danger->type());
	Result["perceive_type"] = u32(Danger->perceive_type());
	Result["time"] = Danger->time();
	Result["position"] = Danger->position();
	Result["object_id"] = Danger->object() ? Danger->object()->ID() : u16(-1);
	Result["dependent_object_id"] = Danger->dependent_object() ? Danger->dependent_object()->ID() : u16(-1);
	return Result;
}

// npc:is_npc_indoors(threshold) - hemi lighting below threshold means roof above
bool gw_is_npc_indoors(CScriptGameObject* self, float Threshold)
{
	return self->GetLuminocityHemi() < Threshold;
}

bool gw_burer_get_force_anti_aim(CScriptGameObject* self)
{
	return self->get_force_anti_aim();
}

float gw_get_luminocity_hemi(CScriptGameObject* self)
{
	return self->GetLuminocityHemi();
}

void gw_set_money(CScriptGameObject* self, int Money)
{
	const int Current = int(self->Money());
	if (Money != Current)
		self->GiveMoney(Money - Current);
}

void gw_set_outfit_faction(CScriptGameObject* self, const char* Faction)
{
	CallCompatVoid("set_outfit_faction", self, Faction ? Faction : "");
}

const char* gw_get_outfit_faction(CScriptGameObject* self)
{
	static xr_string Buffer;
	const char* Value = "";
	if (CallCompat("get_outfit_faction", Value, self))
		Buffer = Value ? Value : "";
	else
		Buffer.clear();
	return Buffer.c_str();
}

void gw_set_use_callback(CScriptGameObject* self, const luabind::object& Func)
{
	CallCompatVoid("set_use_callback", self, Func);
}

////////////////////////////////////////////////////////////////////////////
// [GW compat] global functions that GW's _g.script expects from the engine
////////////////////////////////////////////////////////////////////////////

const char* gw_get_path_separator() { return "\\"; }
const char* gw_get_platform() { return "windows"; }
bool gw_is_enough_address_space_available() { return true; }

void gw_reload_faction_editor_config()
{
	// GW's engine re-read faction editor data here. IX-Ray keeps nothing
	// engine-side for it, so only the community relation cache is reset.
	luabind::functor<void> Func;
	if (ai().script_engine().functor("gw_ixray_compat.on_reload_faction_editor_config", Func))
		Func();
}

// autotests: put the UI cursor there as a mouse move would, with the left button held or not
extern bool g_gw_test_lmb;
void gw_ui_mouse(float x, float y, bool held)
{
	g_gw_test_lmb = held;
	CUIDialogWnd* wnd = CurrentGameUI() ? CurrentGameUI()->TopInputReceiver() : nullptr;
	UI().GetUICursor().SetUICursorPosition(Fvector2().set(x, y));
	if (wnd)
		wnd->OnMouseAction(x, y, WINDOW_MOUSE_MOVE);
}

bool gw_is_move_state(const char* StateName)
{
	CActor* A = Actor();
	if (!A || !StateName)
		return false;

	struct Entry { const char* Name; u32 Mask; };
	static const Entry Table[] =
	{
		{"mcFwd", mcFwd}, {"mcBack", mcBack}, {"mcLStrafe", mcLStrafe}, {"mcRStrafe", mcRStrafe},
		{"mcCrouch", mcCrouch}, {"mcProne", mcProne}, {"mcAccel", mcAccel}, {"mcTurn", mcTurn}, {"mcJump", mcJump},
		{"mcFall", mcFall}, {"mcLanding", mcLanding}, {"mcLanding2", mcLanding2}, {"mcClimb", mcClimb},
		{"mcSprint", mcSprint}, {"mcLLookout", mcLLookout}, {"mcRLookout", mcRLookout},
		{"mcAnyMove", mcAnyMove}, {"mcAnyAction", mcAnyAction}, {"mcAnyState", mcAnyState},
		{"mcLookout", mcLookout}, {"mcJumpSeq", mcJumpSeq},
	};

	for (const Entry& E : Table)
		if (!xr_strcmp(E.Name, StateName))
			return (A->mstate_real & E.Mask) != 0;

	return false;
}

// actor:set_character_name(name) - name shown in PDA/dialogs (faction select "character name")
void gw_set_character_name(CScriptGameObject* self, const char* Name)
{
	if (CInventoryOwner* Owner = smart_cast<CInventoryOwner*>(&self->object()))
		Owner->SetName(Name ? Name : "");
}

// npc:rank_as_text() -> rank id from game_relations ("novice", "experienced", ...)
const char* gw_rank_as_text(CScriptGameObject* self)
{
	static shared_str Result;
	CInventoryOwner* Owner = smart_cast<CInventoryOwner*>(&self->object());
	if (!Owner)
		return "";

	CHARACTER_RANK Rank;
	Rank.set(Owner->Rank());
	Result = Rank.id();
	return Result.c_str() ? Result.c_str() : "";
}

// weapon:gw_mod_attach(item): module, sight, silencer or grenade launcher; the item is used up
bool gw_mod_attach(CScriptGameObject* self, CScriptGameObject* item)
{
	CInventoryItem* Gun = smart_cast<CInventoryItem*>(&self->object());
	CInventoryItem* Addon = item ? smart_cast<CInventoryItem*>(&item->object()) : nullptr;
	return Gun && Addon && Gun->CanAttach(Addon) && Gun->Attach(Addon, true);
}

// weapon:gw_mod_detach(section): the part goes back to the owner's bag
bool gw_mod_detach(CScriptGameObject* self, const char* Section)
{
	CInventoryItem* Gun = smart_cast<CInventoryItem*>(&self->object());
	return Gun && Section && Gun->CanDetach(Section) && Gun->Detach(Section, true);
}

// weapon:gw_zoomed()
bool gw_zoomed(CScriptGameObject* self)
{
	CWeapon* Gun = smart_cast<CWeapon*>(&self->object());
	return Gun && Gun->IsZoomed();
}

// weapon:gw_mod_state() -> text for logs: modules, magazine, sight/launcher/silencer flags, multipliers
const char* gw_mod_state(CScriptGameObject* self)
{
	static string512 Result;
	CWeaponMagazined* Gun = smart_cast<CWeaponMagazined*>(&self->object());
	if (!Gun)
		return "";
	xr_sprintf(Result, "mag %d/%d addons %u vert %.2f horz %.2f aim %.2f reload %.2f spread %.2f :", Gun->GetAmmoElapsed(), Gun->GetAmmoMagSize(),
		u32(Gun->GetAddonsState()), Gun->m_gw_mods.Vert, Gun->m_gw_mods.Horz, Gun->m_gw_mods.AimTime, Gun->m_gw_mods.Reload, Gun->m_gw_mods.Spread);
	for (int i = 0; i < eGwModCount; ++i)
	{
		if (Gun->GwModule(i).size())
		{
			xr_strcat(Result, " ");
			xr_strcat(Result, Gun->GwModule(i).c_str());
		}
	}
	return Result;
}

// npc:is_builded_path_failed() -> the detail path builder couldn't reach the destination
bool gw_is_builded_path_failed(CScriptGameObject* self)
{
	CCreature* Monster = smart_cast<CCreature*>(&self->object());
	return Monster && Monster->movement().detail().failed();
}
