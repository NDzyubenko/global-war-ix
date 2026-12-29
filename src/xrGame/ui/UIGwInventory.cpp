#include "StdAfx.h"
#include "UIGwInventory.h"
#include "UIActorMenu.h"
#include "UIHelperGame.h"
#include "UIInventoryUtilities.h"
#include "UIDragDropListEx.h"
#include "UICellItem.h"
#include "../Inventory.h"
#include "../InventoryOwner.h"
#include "../InventoryWeaponSlotLayout.h"
#include "../WeaponMagazined.h"
#include "../GwWeaponMods.h"
#include "../Silencer.h"
#include "../GrenadeLauncher.h"
#include "../../xrUI/UICursor.h"
#include "../../xrEngine/string_table.h"
#include "../../xrEngine/xr_level_controller.h"

static const char* const GW_CELLS[eGwCellCount] = { "scope", "muzzle", "grip", "magazine", "stock" };

// what is in this place of the gun; false - the gun has no such place
static bool GwPart(CWeapon* gun, int cell, shared_str& part)
{
	part = nullptr;
	if (cell == eGwCellScope)
	{
		if (!gun->ScopeAttachable())
			return false;
		if (gun->IsScopeAttached())
			part = gun->GetScopeName();
		return true;
	}
	const int slot = cell - eGwCellMuzzle;
	bool exists = gun->GwModSlotExists(slot);
	part = gun->GwModule(slot);
	if (cell == eGwCellMuzzle && gun->SilencerAttachable())
	{
		exists = true;
		if (gun->IsSilencerAttached())
			part = gun->GetSilencerName();
	}
	if (cell == eGwCellGrip && gun->GrenadeLauncherAttachable())
	{
		exists = true;
		if (gun->IsGrenadeLauncherAttached())
			part = gun->GetGrenadeLauncherName();
	}
	return exists;
}

// the item's icon, whole and undistorted, in the middle of the box
static void GwFitIcon(CUIStatic* icon, const shared_str& section, const Fvector2& box)
{
	const float scale = READ_IF_EXISTS(pSettings, r_float, section, "inv_scale", 1.0f);
	const float w = pSettings->r_float(section, "inv_grid_width");
	const float h = pSettings->r_float(section, "inv_grid_height");
	Frect rect;
	rect.lt.set(pSettings->r_float(section, "inv_grid_x") * INV_GRID_WIDTH(scale), pSettings->r_float(section, "inv_grid_y") * INV_GRID_HEIGHT(scale));
	rect.rb.set(rect.lt.x + w * INV_GRID_WIDTH(scale), rect.lt.y + h * INV_GRID_HEIGHT(scale));
	icon->SetShader(InventoryUtilities::GetEquipmentIconsShader(READ_IF_EXISTS(pSettings, r_string, section, "icons_texture", nullptr)));
	icon->SetTextureRect(rect);
	icon->SetStretchTexture(true);

	const float kx = UI().get_current_kx();
	const float k = std::min(box.x / (w * kx), box.y / h);
	const Fvector2 size = { w * kx * k, h * k };
	icon->SetWndSize(size);
	icon->SetWndPos(Fvector2().set((box.x - size.x) * 0.5f, (box.y - size.y) * 0.5f));
}

void CUIGwModCell::Init(CUIXml& xml, CUIActorMenu* menu, UIHint* hint, int cell, u16 slot)
{
	string64 path;
	m_menu = menu;
	m_slot = slot;
	m_cell = cell;
	CUIXmlInit::InitWindow(xml, GW_CELLS[cell], 0, this);
	set_hint_wnd(hint);
	set_hint_delay(250);
	m_back = UIHelper::CreateStatic(xml, xr_strconcat(path, GW_CELLS[cell], ":back"), this);
	m_light = UIHelper::CreateStatic(xml, xr_strconcat(path, GW_CELLS[cell], ":light"), this);
	m_empty = UIHelper::CreateStatic(xml, xr_strconcat(path, GW_CELLS[cell], ":empty"), this);
	m_icon = new CUIStatic();
	m_icon->SetAutoDelete(true);
	AttachChild(m_icon);
	m_light->Show(false);
	m_icon->Show(false);
	Show(false);
}

void CUIGwModCell::Set(CWeapon* weapon)
{
	m_part = nullptr;
	const bool exists = weapon && GwPart(weapon, m_cell, m_part);
	if (exists != IsShown())
		Show(exists);
	if (!exists)
		return;

	const bool has = m_part.size() && pSettings->section_exist(m_part) && pSettings->line_exist(m_part, "inv_grid_x");
	m_icon->Show(has);
	m_empty->Show(!has);
	string64 id;
	xr_string text = g_pStringTable->translate(xr_strconcat(id, "gw_inv_cell_", GW_CELLS[m_cell])).c_str();
	if (has)
	{
		GwFitIcon(m_icon, m_part, Fvector2().set(GetWidth() - 4.f, GetHeight() - 4.f));
		m_icon->SetWndPos(Fvector2().add(m_icon->GetWndPos(), Fvector2().set(2.f, 2.f)));
		text += ": ";
		text += g_pStringTable->translate(pSettings->r_string(m_part, "inv_name")).c_str();
		if (gw_mods::IsModule(m_part))
		{
			text += "\\n";
			text += g_pStringTable->translate(pSettings->r_string(m_part, "description")).c_str();
		}
		text += "\\n";
		text += g_pStringTable->translate("gw_inv_detach_hint").c_str();
	}
	else
	{
		text += "\\n";
		text += g_pStringTable->translate("gw_inv_attach_hint").c_str();
	}
	set_hint_text(text.c_str());
}

void CUIGwModCell::Highlight(bool on)
{
	m_light->Show(on);
}

bool CUIGwModCell::Detach()
{
	// the gun is asked for anew: loading a save makes another object with the same id, and the menu lives through it
	CWeapon* gun = m_menu->GwGun(m_slot);
	shared_str part;
	if (!gun || !GwPart(gun, m_cell, part) || !part.size() || part != m_part || !gun->CanDetach(part.c_str()))
		return false;
	disable_hint();
	m_menu->GwDetach(part.c_str(), gun);
	return true;
}

bool CUIGwModCell::OnMouseDown(int mouse_btn)
{
	return mouse_btn == MOUSE_2 ? Detach() : inherited::OnMouseDown(mouse_btn);
}

bool CUIGwModCell::OnDbClick()
{
	return Detach();
}

void CUIGwWeaponCard::Init(CUIXml& xml, CUIActorMenu* menu, UIHint* hint)
{
	m_slot = (u16)xml.ReadAttribInt(xml.GetLocalRoot(), "slot", 0);
	R_ASSERT2(m_slot && m_slot <= LAST_SLOT, "gw_inventory: bad slot of a card");
	m_key = UIHelper::CreateStatic(xml, "key", this);
	m_name = UIHelper::CreateStatic(xml, "name", this);
	m_ammo = UIHelper::CreateStatic(xml, "ammo", this, false);
	m_caliber = UIHelper::CreateStatic(xml, "caliber", this, false);
	for (int i = 0; i < eGwCellCount; ++i)
	{
		if (!xml.NavigateToNode(GW_CELLS[i], 0))
			continue;
		m_cells[i] = new CUIGwModCell();
		m_cells[i]->SetAutoDelete(true);
		AttachChild(m_cells[i]);
		m_cells[i]->Init(xml, menu, hint, i, m_slot);
	}
}

void CUIGwWeaponCard::Refresh(CInventoryItem* item, CInventoryItem* dragged)
{
	CWeapon* weapon = item ? item->cast_weapon() : nullptr;
	CWeaponMagazined* gun = weapon ? weapon->cast_weapon_magazined() : nullptr;

	// everything the card shows, in one line: rebuild the texts and icons only when it changes
	string512 now;
	const int dik = get_action_dik(EGameActions(InventoryWeaponSlotToGameAction(m_slot)), 0);
	xr_sprintf(now, "%d %u %s %d %d", dik, item ? item->object_id() : 0, item ? item->object().cNameSect().c_str() : "",
		gun ? gun->GetAmmoElapsed() : 0, gun ? gun->GetAmmoMagSize() : 0);
	if (gun)
	{
		for (int i = 0; i < eGwCellCount; ++i)
		{
			shared_str part;
			GwPart(gun, i, part);
			xr_strcat(now, "|");
			xr_strcat(now, part.size() ? part.c_str() : "");
		}
		if (gun->m_ammoTypes.size() > gun->AmmoType.MagazineType)
			xr_strcat(now, gun->m_ammoTypes[gun->AmmoType.MagazineType].c_str());
	}

	if (!m_shown.size() || xr_strcmp(m_shown, now))
	{
		m_shown = now;
		const char* key = dik ? dik_to_keyname(dik) : nullptr;
		// "X (4)" in a localised layout: the box has room for the key only
		string64 name;
		xr_strcpy(name, key ? key : "-");
		if (char* tail = strstr(name, " ("))
			*tail = 0;
		m_key->SetText(name);
		m_name->SetText(item ? item->NameItem() : "");
		if (m_ammo)
		{
			string64 text = "";
			if (gun)
				xr_sprintf(text, "%d | %d", gun->GetAmmoElapsed(), gun->GetAmmoMagSize());
			m_ammo->SetText(text);
		}
		if (m_caliber)
		{
			// ammo_5.45x39_fmj -> 5.45x39
			string64 text = "";
			if (gun && gun->m_ammoTypes.size() > gun->AmmoType.MagazineType)
				_GetItem(gun->m_ammoTypes[gun->AmmoType.MagazineType].c_str(), 1, text, '_');
			m_caliber->SetText(text);
		}
		for (CUIGwModCell* cell : m_cells)
		{
			if (cell)
				cell->Set(gun);
		}
	}

	// the cell the dragged part would go to
	int target = -1;
	if (gun && dragged && dragged != item && gun->CanAttach(dragged))
	{
		const shared_str section = dragged->object().cNameSect();
		const int slot = gw_mods::SlotOf(section.c_str());
		if (slot >= 0)
			target = eGwCellMuzzle + slot;
		else if (smart_cast<CSilencer*>(dragged))
			target = eGwCellMuzzle;
		else if (smart_cast<CGrenadeLauncher*>(dragged))
			target = eGwCellGrip;
		else
			target = eGwCellScope;
	}
	for (int i = 0; i < eGwCellCount; ++i)
	{
		if (m_cells[i])
			m_cells[i]->Highlight(i == target);
	}
}

// ---------------------------------------------------------------------------------------------- CUIActorMenu

void CUIActorMenu::GwCreateCards(CUIXml& xml)
{
	XML_NODE* root = xml.GetLocalRoot();
	const int count = xml.GetNodesNum(root ? root : xml.GetRoot(), "gw_card");
	for (int i = 0; i < count; ++i)
	{
		CUIGwWeaponCard* card = new CUIGwWeaponCard();
		card->SetAutoDelete(true);
		AttachChild(card);
		CUIXmlInit::InitWindow(xml, "gw_card", i, card);
		xml.SetLocalRoot(xml.NavigateToNode("gw_card", i));
		card->Init(xml, this, m_hint_wnd);
		xml.SetLocalRoot(root);
		m_gw_cards.push_back(card);
	}
}

void CUIActorMenu::GwUpdateCards()
{
	if (m_gw_cards.empty() || !m_pActorInvOwner)
		return;
	PIItem dragged = CUIDragDropListEx::m_drag_item ? CurrentIItem() : nullptr;
	for (CUIGwWeaponCard* card : m_gw_cards)
		card->Refresh(m_pActorInvOwner->inventory().ItemFromSlot(card->Slot()), dragged);
}

CWeapon* CUIActorMenu::GwGun(u16 slot)
{
	PIItem item = m_pActorInvOwner ? m_pActorInvOwner->inventory().ItemFromSlot(slot) : nullptr;
	return item ? item->cast_weapon() : nullptr;
}

// a part dropped anywhere on a weapon's card goes on that weapon
bool CUIActorMenu::GwDropOnCard(CUICellItem* cell)
{
	PIItem part = CurrentIItem();
	if (m_gw_cards.empty() || !part || cell->OwnerList() != GetActorList())
		return false;
	Fvector2 cursor = GetUICursor().GetCursorPosition();
	for (CUIGwWeaponCard* card : m_gw_cards)
	{
		Frect rect;
		card->GetAbsoluteRect(rect);
		if (!rect.in(cursor))
			continue;
		PIItem gun = m_pActorInvOwner->inventory().ItemFromSlot(card->Slot());
		if (!gun || gun == part || !gun->CanAttach(part))
			return false;
		AttachAddon(gun);
		return true;
	}
	return false;
}

// double click on a part in the bag: on the gun in hands, else on the first one that takes it
bool CUIActorMenu::GwQuickAttach(CUICellItem* cell)
{
	PIItem part = CurrentIItem();
	if (m_gw_cards.empty() || !part || part->BaseSlot() != NO_ACTIVE_SLOT)
		return false;
	CInventory& inventory = m_pActorInvOwner->inventory();
	PIItem gun = inventory.ActiveItem();
	if (!gun || !gun->cast_weapon() || !gun->CanAttach(part))
	{
		gun = nullptr;
		for (CUIGwWeaponCard* card : m_gw_cards)
		{
			PIItem item = inventory.ItemFromSlot(card->Slot());
			if (!gun && item && item->cast_weapon() && item->CanAttach(part))
				gun = item;
		}
	}
	if (!gun)
		return false;
	AttachAddon(gun);
	return true;
}

void CUIActorMenu::GwDetach(const char* section, CInventoryItem* gun)
{
	DetachAddon(section, gun);
	SetCurrentItem(nullptr);
}
