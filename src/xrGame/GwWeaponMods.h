#pragma once

// [GW compat] Weapon modules: items [gw_mod_*] put on a gun. A module lives in the gun's m_upgrades under its
// section name, so it is saved with the gun and old saves stay valid; the upgrade manager never sees it.
enum EGwModSlot : u8
{
	eGwModMuzzle = 0,
	eGwModGrip,
	eGwModMagazine,
	eGwModStock,
	eGwModCount
};

struct SGwModEffects
{
	float Vert = 1.f;			// climb of the sight
	float Horz = 1.f;			// drift to the sides
	float Recover = 1.f;		// share of the climb the gun takes back itself
	float Shake = 1.f;			// camera shake and kick of the gun
	float AimTime = 1.f;
	float Spread = 1.f;
	float Reload = 1.f;			// speed
};

namespace gw_mods
{
	bool IsModule(const shared_str& name);			// by name only
	int SlotOf(const char* section);				// EGwModSlot, -1 - not a module
	const char* SlotName(int slot);
	// key of a weapon in a "weapon = ..." table: the section itself, its parent, then without "_<addon>" tails
	bool WeaponKey(const char* table, const char* section, string256& key);
}
