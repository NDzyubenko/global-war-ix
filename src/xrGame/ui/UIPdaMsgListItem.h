#pragma once
#include "../../xrUI/Widgets/UIStatic.h"

class CUIPdaMsgListItem final :
	public CUIColorAnimConrollerContainer
{
	typedef	CUIColorAnimConrollerContainer	inherited;
public:
			void		InitPdaMsgListItem				(const Fvector2& size);
	virtual void		SetFont							(CGameFont* pFont);
	
	virtual CUIWindow* ui_cast_window() { return this; }

	CUIStatic			UIIcon;
	CUIStatic			UITimeText;
	CUIStatic*			UICaptionText;
	CUIStatic			UIMsgText;
	CUIStatic*			Back = nullptr;		// [GW] a plate under the text, fits its size
	CUIStatic*			Stripe = nullptr;	// [GW] accent at the left edge of the plate
	Fvector2			BackPad = {0.f, 0.f};

			void		FitBack							();
};