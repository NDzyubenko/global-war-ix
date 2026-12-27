#include "StdAfx.h"
#include "UIPdaMsgListItem.h"
#include "../../xrUI/xrUIXmlParser.h"
#include "../../xrUI/UIXmlInit.h"

void CUIPdaMsgListItem::SetFont(CGameFont* pFont)
{
	if (&UITimeText)
		UITimeText.SetFont		(pFont);
	if (UICaptionText)
		UICaptionText->SetFont	(pFont);
	UIMsgText.SetFont		(pFont);
}

void CUIPdaMsgListItem::InitPdaMsgListItem(const Fvector2& size)
{
	UICaptionText = nullptr;
	inherited::SetWndSize	(size);

	CUIXml					uiXml;
	uiXml.Load				(CONFIG_PATH, UI_PATH,"maingame_pda_msg.xml");

	CUIXmlInit				xml_init;
	const auto CreatePlate = [&](const char* Node) -> CUIStatic*
	{
		if (!uiXml.NavigateToNode(Node, 0))
		{
			return nullptr;
		}
		CUIStatic* Plate = new CUIStatic();
		Plate->SetAutoDelete(true);
		AttachChild(Plate);
		xml_init.InitStatic(uiXml, Node, 0, Plate);
		return Plate;
	};
	Back = CreatePlate("back_static");
	Stripe = CreatePlate("stripe_static");
	if (Back)
	{
		BackPad.set(uiXml.ReadAttribFlt("back_static", 0, "pad_x", 0.f), uiXml.ReadAttribFlt("back_static", 0, "pad_y", 0.f));
	}
	AttachChild				(&UIIcon);
	xml_init.InitStatic		(uiXml, "icon_static", 0, &UIIcon);

	if (uiXml.NavigateToNode("time_static"))
	{
		AttachChild(&UITimeText);
		xml_init.InitStatic(uiXml, "time_static", 0, &UITimeText);
	}

	if (uiXml.NavigateToNode("caption_static"))
	{
		UICaptionText = new CUIStatic();
		AttachChild(UICaptionText);
		xml_init.InitStatic(uiXml, "caption_static", 0, UICaptionText);
	}
	AttachChild				(&UIMsgText);
	xml_init.InitStatic	(uiXml, uiXml.NavigateToNode("msg_static") ? "msg_static" : "text_static", 0, &UIMsgText);
}

void CUIPdaMsgListItem::FitBack()
{
	if (!Back)
	{
		return;
	}
	float Right = 0.f;
	for (CUIStatic* Line : {&UITimeText, UICaptionText, &UIMsgText})
	{
		if (!Line)
		{
			continue;
		}
		// the width of the longest line as it is seen: without the colour marks
		CGameFont* Font = Line->GetFont();
		const char* Text = Line->GetText();
		if (!Font || !Text)
		{
			continue;
		}
		xr_string Clean;
		float Width = 0.f;
		const auto Finish = [&]()
		{
			float LineWidth = Font->SizeOf_(Clean.c_str());
			UI().ClientToScreenScaledWidth(LineWidth);
			Width = std::max(Width, LineWidth);
			Clean.clear();
		};
		for (const char* Ch = Text; *Ch; ++Ch)
		{
			if (Ch[0] == '%' && Ch[1] == 'c' && Ch[2] == '[')
			{
				const char* End = strchr(Ch, ']');
				if (End)
				{
					Ch = End;
					continue;
				}
			}
			if (Ch[0] == '\\' && Ch[1] == 'n')
			{
				Finish();
				++Ch;
				continue;
			}
			Clean.push_back(*Ch);
		}
		Finish();
		Right = std::max(Right, Line->GetWndPos().x + std::min(Width, Line->GetWidth()));
	}
	const float Height = std::max(UIIcon.GetWndPos().y + UIIcon.GetHeight(), UIMsgText.GetWndPos().y + UIMsgText.GetHeight()) + BackPad.y;
	Back->SetWndSize(Fvector2().set(std::max(Back->GetWidth(), Right + BackPad.x), Height));
	if (Stripe)
	{
		Stripe->SetHeight(Height);
	}
	SetHeight(std::max(GetHeight(), Height));
}
