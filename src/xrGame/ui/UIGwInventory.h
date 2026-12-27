#pragma once

// [GW compat] The inventory laid out after PUBG: a card for every weapon slot with cells for the sight and the
// modules (configs\ui\gw_inventory_16.xml). CUIActorMenu owns the cards; without the xml nothing here is created.

#include "../../xrUI/Widgets/UIHint.h"

class CUIActorMenu;
class CUIStatic;
class CUIXml;
class CWeapon;
class CInventoryItem;

enum EGwCardCell { eGwCellScope, eGwCellMuzzle, eGwCellGrip, eGwCellMagazine, eGwCellStock, eGwCellCount };

class CUIGwModCell final : public UIHintWindow
{
	typedef UIHintWindow inherited;

public:
	void			Init(CUIXml& xml, CUIActorMenu* menu, UIHint* hint, int cell);
	void			Set(CWeapon* weapon);		// nullptr - the cell is hidden
	void			Highlight(bool on);
	virtual bool	OnMouseDown(int mouse_btn);
	virtual bool	OnDbClick();

private:
	bool			Detach();

	CUIActorMenu*	m_menu = nullptr;
	CUIStatic*		m_back = nullptr;
	CUIStatic*		m_light = nullptr;
	CUIStatic*		m_empty = nullptr;
	CUIStatic*		m_icon = nullptr;
	CWeapon*		m_weapon = nullptr;
	shared_str		m_part;
	int				m_cell = 0;
};

class CUIGwWeaponCard final : public CUIWindow
{
	typedef CUIWindow inherited;

public:
	void			Init(CUIXml& xml, CUIActorMenu* menu, UIHint* hint);
	void			Refresh(CInventoryItem* item, CInventoryItem* dragged);
	u16				Slot() const { return m_slot; }

private:
	u16				m_slot = 0;
	CUIStatic*		m_key = nullptr;
	CUIStatic*		m_name = nullptr;
	CUIStatic*		m_ammo = nullptr;
	CUIStatic*		m_caliber = nullptr;
	CUIGwModCell*	m_cells[eGwCellCount]{};
	shared_str		m_shown;
};
