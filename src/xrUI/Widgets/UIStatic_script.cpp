#include "stdafx.h"
#include "UIStatic.h"
#include "UIAnimatedStatic.h"
#include "UI3dStatic.h"
#include "../../Include/xrRender/RenderVisual.h"
#include "../../Include/xrRender/KinematicsAnimated.h"

#include <luabind/luabind.hpp>

using namespace luabind;

#pragma optimize("s",on)

void CUIStatic::script_register(lua_State *L)
{
	module(L)
	[
		class_<CUILines>("CUILines")
		.def("SetFont",				&CUILines::SetFont)
		.def("SetText",				&CUILines::SetText)
		.def("SetTextST",			&CUILines::SetTextST)
		.def("GetText",				&CUILines::GetText)
		.def("SetElipsis",			&CUILines::SetEllipsis)
		.def("SetTextColor",		&CUILines::SetTextColor),


		class_<CUIStatic, CUIWindow>("CUIStatic")
		.def(						constructor<>())
		.def("SetTextureColor", 	&CUIStatic::SetTextureColor)
		.def("GetTextureColor", 	&CUIStatic::GetTextureColor)
		.def("AdjustHeightToText", 	&CUIStatic::AdjustHeightToText)
		.def("AdjustWidthToText", 	&CUIStatic::AdjustWidthToText)
		.def("GetStretchTexture", 	&CUIStatic::GetStretchTexture)														  
		.def("TextControl",			&CUIStatic::TextItemControl)
			
       .def("SetText",				(void (CUIStatic::*)(const char*)) (&CUIStatic::SetText))
       .def("SetTextST",			(void (CUIStatic::*)(const char*)) (&CUIStatic::SetTextST))

       .def("GetText",				&CUIStatic::GetText)

		.def("SetFont",				&CUIStatic::SetFont)

       .def("SetTextX",				&CUIStatic::SetTextX)
       .def("SetTextY",				&CUIStatic::SetTextY)
	   .def("GetTextX",				&CUIStatic::GetTextX)
       .def("GetTextY",				&CUIStatic::GetTextY)

       .def("SetColor",				&CUIStatic::SetTextureColor)
       .def("GetColor",				&CUIStatic::GetTextureColor)

        .def("SetTextColor",		&CUIStatic::SetTextColor_script)
		.def("SetTextColor",		&CUIStatic::SetTextColor)
		.def("GetTextColor",		&CUIStatic::GetTextColor)

        .def("InitTexture",			(bool (CUIStatic::*)(const char*, bool)) &CUIStatic::InitTexture)
        .def("InitTexture",			+[](CUIStatic* self, const char* texture) { self->InitTexture(texture); })
        .def("InitTextureEx",		&CUIStatic::InitTextureEx)
        .def("InitTextureEx",		+[](CUIStatic* self, const char* texture, const char* shader) { self->InitTextureEx(texture, shader); })
        .def("ResetOriginalRect", &CUIStatic::ResetOriginalRect)

		.def("SetTextureOffset",	&CUIStatic::SetTextureOffset)

		.def("SetTextureRect",		&CUIStatic::SetTextureRect_script)
		.def("GetTextureRect",		&CUIStatic::GetTextureRect_script)

        .def("SetOriginalRect",		&CUIStatic::SetTextureRect_script)
        .def("GetOriginalRect",		&CUIStatic::GetTextureRect_script)

		.def("SetStretchTexture",	&CUIStatic::SetStretchTexture)
        .def("GetStretchTexture",	&CUIStatic::GetStretchTexture)

        .def("SetTextAlign",		&CUIStatic::SetTextAlign_script)
        .def("GetTextAlign",		&CUIStatic::GetTextAlign_script)

        .def("SetHeading",			&CUIStatic::SetHeading)
        .def("GetHeading",			&CUIStatic::GetHeading)

        .def("SetElipsis",			&CUIStatic::SetEllipsis)
        .def("SetEllipsis",			&CUIStatic::SetEllipsis_script)
		.def("SetTextAlignment",	&CUIStatic::SetTextAlignment)
		.def("SetVTextAlignment",	&CUIStatic::SetVTextAlignment)
		.def("SetTextComplexMode",	&CUIStatic::SetTextComplexMode)
		.def("GetFont",				&CUIStatic::GetFont)
		.def("SetTextOffset",		&CUIStatic::SetTextOffset),

		// a model in the UI: previews of characters in the faction editor
		class_<CUI3dStatic, CUIStatic>("CUI3dStatic")
		.def(						constructor<>())
		.def("SetVisual",			+[](CUI3dStatic* self, const char* name)
			{
				string_path file, path;
				if (!name || !name[0])
				{
					self->SetVisual(static_cast<IRenderVisual*>(nullptr));
					return false;
				}
				xr_sprintf(file, strext(name) ? "%s" : "%s.ogf", name);
				if (!FS.exist(path, "$game_meshes$", file))
				{
					self->SetVisual(static_cast<IRenderVisual*>(nullptr));
					return false;
				}
				self->SetVisual(shared_str(name));
				return self->GetVisual() != nullptr;
			})
		.def("PlayCycle",			+[](CUI3dStatic* self, const char* name)
			{
				auto* Visual = self->GetVisual();
				auto* Animated = Visual ? Visual->dcast_PKinematicsAnimated() : nullptr;
				const MotionID Motion = Animated ? Animated->ID_Cycle_Safe(name) : MotionID();
				if (!Motion)
				{
					return false;
				}
				Animated->PlayCycle(Motion, false);
				return true;
			})
		.def("SetHPB",				(void (CUI3dStatic::*)(float, float, float)) &CUI3dStatic::SetHPB)
		.def("SetScaleFactor",		&CUI3dStatic::SetScaleFactor)
	];
}