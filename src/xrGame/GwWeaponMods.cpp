#include "StdAfx.h"
#include "GwWeaponMods.h"
#include "WeaponMagazined.h"
#include "WeaponMagazinedWGrenade.h"
#include "ai_space.h"
#include "alife_simulator.h"
#include "alife_object_registry.h"
#include "../xrServerEntities/xrServer_Objects_ALife_Items.h"

static const char* const GW_MOD_SLOTS[eGwModCount] = { "muzzle", "grip", "magazine", "stock" };
static const char* const GW_MOD_TABLE = "gw_mod_weapons";

bool gw_mods::IsModule(const shared_str& name)
{
	return name.size() > 7 && !strncmp(name.c_str(), "gw_mod_", 7);
}

int gw_mods::SlotOf(const char* section)
{
	if (strncmp(section, "gw_mod_", 7) || !pSettings->section_exist(section) || !pSettings->line_exist(section, "gw_mod_slot"))
		return -1;
	const char* name = pSettings->r_string(section, "gw_mod_slot");
	for (int i = 0; i < eGwModCount; ++i)
	{
		if (!xr_strcmp(name, GW_MOD_SLOTS[i]))
			return i;
	}
	return -1;
}

const char* gw_mods::SlotName(int slot)
{
	return GW_MOD_SLOTS[slot];
}

bool gw_mods::WeaponKey(const char* table, const char* section, string256& key)
{
	xr_strcpy(key, section);
	if (!pSettings->line_exist(table, key) && pSettings->line_exist(section, "parent_section"))
		xr_strcpy(key, pSettings->r_string(section, "parent_section"));
	while (!pSettings->line_exist(table, key))
	{
		char* tail = strrchr(key, '_');
		if (!tail || tail == key)
			return false;
		*tail = 0;
	}
	return true;
}

static bool HasWord(const char* list, const char* word)
{
	string128 item;
	for (int i = 0, n = _GetItemCount(list); i < n; ++i)
	{
		if (!xr_strcmp(_GetItem(list, i, item), word))
			return true;
	}
	return false;
}

// "class, slot, slot, ..." of this gun, empty - it takes no modules
const char* CWeapon::GwModLine()
{
	if (!m_gw_mod_line_ready)
	{
		m_gw_mod_line_ready = true;
		string256 key;
		if (pSettings->section_exist(GW_MOD_TABLE) && gw_mods::WeaponKey(GW_MOD_TABLE, m_section_id.c_str(), key))
			m_gw_mod_line = pSettings->r_string(GW_MOD_TABLE, key);
	}
	return m_gw_mod_line.size() ? m_gw_mod_line.c_str() : "";
}

bool CWeapon::GwModSlotExists(int slot)
{
	return HasWord(GwModLine(), GW_MOD_SLOTS[slot]);
}

shared_str CWeapon::GwModule(int slot) const
{
	for (const shared_str& it : m_upgrades)
	{
		if (gw_mods::IsModule(it) && gw_mods::SlotOf(it.c_str()) == slot)
			return it;
	}
	return {};
}

bool CWeapon::GwModFits(const char* section)
{
	const int slot = gw_mods::SlotOf(section);
	if (slot < 0 || !GwModSlotExists(slot))
		return false;
	string128 cls;
	_GetItem(GwModLine(), 0, cls);
	return HasWord(pSettings->r_string(section, "gw_mod_for"), cls);
}

void CWeapon::GwModsRefresh()
{
	m_gw_mods = SGwModEffects();
	GwModShowClear();
	m_gw_hide_flash = false;
	for (const shared_str& it : m_upgrades)
	{
		if (!gw_mods::IsModule(it) || !pSettings->section_exist(it))
			continue;
		auto mul = [&](const char* name, float& value) { value *= READ_IF_EXISTS(pSettings, r_float, it, name, 1.f); };
		mul("gw_mod_vert", m_gw_mods.Vert);
		mul("gw_mod_horz", m_gw_mods.Horz);
		mul("gw_mod_recover", m_gw_mods.Recover);
		mul("gw_mod_shake", m_gw_mods.Shake);
		mul("gw_mod_aim_time", m_gw_mods.AimTime);
		mul("gw_mod_spread", m_gw_mods.Spread);
		mul("gw_mod_reload", m_gw_mods.Reload);
		m_gw_hide_flash = m_gw_hide_flash || READ_IF_EXISTS(pSettings, r_bool, it, "gw_mod_hide_flash", false);
	}
}

void CWeapon::GwModShowClear()
{
	for (SGwModShow& show : m_gw_mod_show)
	{
		for (auto& part : show.Parts)
			::Render->model_Delete(part.Visual);
		show = SGwModShow();
	}
}

// bones of one group hang on the first one
static void GwCollectKin(IKinematics* gun, u16 bone, xr_vector<u16>& kin)
{
	for (u16 i = 0; i < gun->LL_BoneCount(); ++i)
	{
		for (u16 b = i; b != BI_NONE; b = gun->LL_GetData(b).GetParentID())
		{
			if (b == bone)
			{
				kin.push_back(i);
				break;
			}
		}
	}
}

// generated/gw_mod_places.ltx (tools/gen_mod_places.py): places are in the model's own space
void CWeapon::GwModShowBuild(SGwModShow& show, const shared_str& model, IKinematics* gun)
{
	for (auto& part : show.Parts)
		::Render->model_Delete(part.Visual);
	show = SGwModShow();
	show.Model = model;
	show.Ready = true;

	string_path key;
	xr_strcpy(key, model.c_str());
	xr_strlwr(key);
	if (char* ext = strext(key))
		*ext = 0;

	string128 item;
	auto num = [&](const char* line, int i) { return float(atof(_GetItem(line, i, item))); };

	if (pSettings->section_exist("gw_mod_places") && pSettings->line_exist("gw_mod_places", key))
	{
		const char* line = pSettings->r_string("gw_mod_places", key);
		const bool grip_place = _GetItemCount(line) >= 9;
		string128 last;
		_GetItem(line, _GetItemCount(line) - 1, last);
		const bool back = !xr_strcmp(last, "back");
		show.Bone = gun->LL_BoneID(_GetItem(line, 0, item));
		show.Back = back;
		show.GripBone = _GetItemCount(line) >= (back ? 11 : 10) ? gun->LL_BoneID(_GetItem(line, 9, item)) : BI_NONE;
		if (show.GripBone == BI_NONE)
			show.GripBone = show.Bone;

		for (int slot = eGwModMuzzle; slot <= eGwModGrip && show.Bone != BI_NONE; ++slot)
		{
			const shared_str module = GwModule(slot);
			if (!module.size() || !pSettings->line_exist(module, "gw_mod_visual") || (slot == eGwModGrip && !grip_place))
				continue;
			SGwModShow::SPart part;
			part.Bone = slot == eGwModGrip ? show.GripBone : show.Bone;
			part.Visual = ::Render->model_Create(pSettings->r_string(module, "gw_mod_visual"));
			if (!part.Visual)
				continue;
			const float scale = READ_IF_EXISTS(pSettings, r_float, module, "gw_mod_visual_scale", 1.f);
			const Fbox& box = part.Visual->getVisData().box;
			Fvector size = { scale, scale, scale }, pos;
			if (slot == eGwModMuzzle)
			{
				const float start = num(line, 3), tip = num(line, 4), radius = num(line, 5);
				size.x = size.y = std::max(scale, (radius + 0.0015f) / std::max(0.005f, box.max.x));	// covers what the gun has there
				const float length = box.max.z * scale;
				pos.set(num(line, 1), num(line, 2), std::max(start, tip - length + 0.012f));
				show.Muzzle.set(pos.x, pos.y, pos.z + length);
				show.HasMuzzle = true;
			}
			else
			{
				pos.set(num(line, 6), num(line, 7), num(line, 8));
				show.Grip = pos;
				show.Hold = READ_IF_EXISTS(pSettings, r_s32, module, "gw_mod_hold", 0);
			}

			part.Place.scale(size.x, size.y, size.z);
			part.Place.translate_over(pos);
			if (back)
			{
				Fmatrix turn;
				turn.rotateY(PI);
				part.Place.mulA_43(turn);
				if (slot == eGwModMuzzle)
					turn.transform_tiny(show.Muzzle);
			}
			show.Parts.push_back(part);
		}
	}

	// a bigger magazine is the gun's own one made longer
	const shared_str module = GwModule(eGwModMagazine);
	const float size = module.size() ? READ_IF_EXISTS(pSettings, r_float, module, "gw_mod_mag_size", 1.f) : 1.f;
	if (size > 1.f && pSettings->section_exist("gw_mod_mags") && pSettings->line_exist("gw_mod_mags", key))
	{
		const char* line = pSettings->r_string("gw_mod_mags", key);
		for (int i = 0; i + 6 < _GetItemCount(line); i += 7)
		{
			SGwModShow::SMag mag;
			mag.Bone = gun->LL_BoneID(_GetItem(line, i, item));
			if (mag.Bone == BI_NONE)
				continue;
			const Fvector top = { num(line, i + 1), num(line, i + 2), num(line, i + 3) }, d = { num(line, i + 4), num(line, i + 5), num(line, i + 6) };
			const float k = std::min(size, 1.3f) - 1.f, dot = d.dotproduct(top);
			mag.Stretch.identity();
			mag.Stretch.i.mad(d, k * d.x);
			mag.Stretch.j.mad(d, k * d.y);
			mag.Stretch.k.mad(d, k * d.z);
			mag.Stretch.c.mul(d, -k * dot);
			mag.Done.identity();
			GwCollectKin(gun, mag.Bone, mag.Kin);
			show.Mags.push_back(std::move(mag));
		}
	}
	gun->CalculateBones_Invalidate();
}

void CWeapon::GwModShowMags(bool hud, const shared_str& model, IKinematics* gun)
{
	SGwModShow& show = m_gw_mod_show[hud];
	if (!gun)
		return;
	if (!show.Ready || show.Model != model)
		GwModShowBuild(show, model, gun);
	if (show.Mags.empty())
		return;
	gun->CalculateBones();
	for (auto& mag : show.Mags)
	{
		Fmatrix& bone = gun->LL_GetBoneInstance(mag.Bone).mRenderTransform;
		if (!memcmp(&bone, &mag.Done, sizeof(Fmatrix)))
			continue;		// the bones have not been calculated anew since
		for (u16 id : mag.Kin)
			gun->LL_GetBoneInstance(id).mRenderTransform.mulB_43(mag.Stretch);
		mag.Done = bone;
	}
}

void CWeapon::GwModShowRender(bool hud, IKinematics* gun, const Fmatrix& xform)
{
	SGwModShow& show = m_gw_mod_show[hud];
	if (!gun || show.Bone == BI_NONE)
		return;
	for (auto& part : show.Parts)
	{
		part.Final.mul_43(gun->LL_GetBoneInstance(part.Bone).mRenderTransform, part.Place);
		part.Final.mulA_43(xform);
		::Render->set_Transform(&part.Final);
		::Render->add_Visual(part.Visual, hud);
	}
}

int CWeapon::GwGripFrame(IKinematics* gun, const Fmatrix& xform, Fmatrix& grip) const
{
	const SGwModShow& show = m_gw_mod_show[1];
	if (!gun || show.Bone == BI_NONE)
		return -1;
	grip.translate(show.Grip);
	if (show.Back)
	{
		Fmatrix turn;
		turn.rotateY(PI);
		grip.mulA_43(turn);
	}
	grip.mulA_43(gun->LL_GetBoneInstance(show.GripBone).mRenderTransform);
	grip.mulA_43(xform);
	return show.Hold;
}

void CWeapon::on_renderable_Render()
{
	IKinematics* gun = Visual() ? Visual()->dcast_PKinematics() : nullptr;
	GwModShowMags(false, cNameVisual(), gun);
	inherited::on_renderable_Render();
	GwModShowRender(false, gun, XFORM());
}

// extra rounds of a magazine module, from the size the gun is made with
static int GwMagazineBonus(const shared_str& weapon, const char* module)
{
	const float k = READ_IF_EXISTS(pSettings, r_float, module, "gw_mod_mag_size", 1.f);
	return iFloor(float(pSettings->r_s32(weapon, "ammo_mag_size")) * (k - 1.f) + 0.5f);
}

void CWeapon::GwModInstall(const shared_str& section)
{
	m_upgrades.push_back(section);
	if (const int bonus = GwMagazineBonus(m_section_id, section.c_str()))
		GwResizeMagazine(bonus);
	GwModsRefresh();
}

static CSE_ALifeInventoryItem* GwServerItem(u16 id)
{
	CSE_ALifeDynamicObject* obj = ai().get_alife() ? ai().alife().objects().object(id, true) : nullptr;
	return obj ? obj->cast_inventory_item() : nullptr;
}

// the saved copy learns at once what is on the gun: a save made right after taking a silencer off brought it back
void CWeapon::GwSyncAddons()
{
	CSE_ALifeInventoryItem* item = GwServerItem(ID());
	if (CSE_ALifeItemWeapon* gun = smart_cast<CSE_ALifeItemWeapon*>(item))
	{
		gun->m_addon_flags.assign(m_flagsAddOnState);
		gun->cur_scope = m_cur_scope;
	}
}

bool CWeapon::GwModAttach(const char* section)
{
	if (!GwModFits(section))
		return false;
	const int slot = gw_mods::SlotOf(section);
	GwModDetach(GwModule(slot).c_str(), true);
	if (slot == eGwModMuzzle && SilencerAttachable() && IsSilencerAttached())
		Detach(GetSilencerName().c_str(), true);
	if (slot == eGwModGrip && GrenadeLauncherAttachable() && IsGrenadeLauncherAttached())
		Detach(GetGrenadeLauncherName().c_str(), true);

	GwModInstall(section);
	if (CSE_ALifeInventoryItem* item = GwServerItem(ID()); item && !item->has_upgrade(section))
		item->add_upgrade(section);
	return true;
}

bool CWeapon::GwModDetach(const char* section, bool spawn)
{
	if (!section || !*section)
		return false;
	const shared_str name = section;
	auto it = std::find(m_upgrades.begin(), m_upgrades.end(), name);
	if (!gw_mods::IsModule(name) || it == m_upgrades.end())
		return false;

	m_upgrades.erase(it);
	if (const int bonus = GwMagazineBonus(m_section_id, section))
		GwResizeMagazine(-bonus);
	GwModsRefresh();

	if (CSE_ALifeInventoryItem* item = GwServerItem(ID()))
	{
		auto& saved = item->m_upgrades;
		saved.erase(std::remove(saved.begin(), saved.end(), name), saved.end());
	}
	if (spawn && H_Parent())
		CInventoryItem::Detach(name.c_str(), true);
	return true;
}

bool CWeaponMagazined::GwAttachReplaces(PIItem addon)
{
	const bool silencer = SilencerAttachable() && IsSilencerAttached();
	const bool launcher = GrenadeLauncherAttachable() && IsGrenadeLauncherAttached();
	const int slot = gw_mods::SlotOf(addon->object().cNameSect().c_str());
	if (slot >= 0)
		return GwModule(slot).size() || (slot == eGwModMuzzle && silencer) || (slot == eGwModGrip && launcher);
	if (addon->cast_addon_scope())
		return IsScopeAttached();
	if (addon->cast_addon_silencer())
		return GwModule(eGwModMuzzle).size() || (m_bRestGlSil && launcher);
	if (addon->cast_addon_grenade_launcher())
		return GwModule(eGwModGrip).size() || (m_bRestGlSil && silencer);
	return false;
}

void CWeapon::GwResizeMagazine(int delta)
{
	iMagazineSize = std::max(1, iMagazineSize + delta);
}

void CWeaponMagazined::GwResizeMagazine(int delta)
{
	if (delta < 0 && AmmoElapsed.MagazineElapsed > iMagazineSize + delta)
		UnloadMagazine();
	inherited::GwResizeMagazine(delta);
}

void CWeaponMagazinedWGrenade::GwResizeMagazine(int delta)
{
	const bool grenade = m_bGrenadeMode;
	if (grenade)
		PerformSwitchGL();
	inherited::GwResizeMagazine(delta);
	iMagazineSize2 = iMagazineSize;
	if (grenade)
		PerformSwitchGL();
}
