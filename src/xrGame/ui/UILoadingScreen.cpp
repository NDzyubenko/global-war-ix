#include "StdAfx.h"
#include "UILoadingScreen.h"

#include "../../xrEngine/GameFont.h"
#include "../../xrEngine/string_table.h"
#include "../../xrUI/UIHelper.h"
#include "../../xrUI/UIXmlInit.h"

UILoadingScreen::UILoadingScreen()
    : loadingProgressBackground(nullptr), loadingProgressPercent(nullptr),
      loadingLogo(nullptr), loadingLevel(nullptr), loadingStage(nullptr), loadingHeader(nullptr),
      loadingTipNumber(nullptr), loadingTip(nullptr), progressUnderBackground(true)
{
    UILoadingScreen::Initialize();
}

void UILoadingScreen::Initialize() 
{
    CUIXml uiXml;
    uiXml.Load(CONFIG_PATH, UI_PATH, "ui_mm_loading_screen.xml");

    // [GW] the picture of the level fills the screen: everything else is drawn over it
    const bool logoFirst = uiXml.ReadAttribInt("loading_logo", 0, "first", 0) != 0;
    if (logoFirst)
        loadingLogo = UIHelper::CreateStatic(uiXml, "loading_logo", this);

    const auto loadProgressBar = [&]()
        {
            if (uiXml.NavigateToNode("loading_progress_background", 0))
                loadingProgressBackground = UIHelper::CreateStatic(uiXml, "loading_progress_background", this);

            loadingProgress = new CUILoadingScreenProgress();
            AttachChild(loadingProgress);
            loadingProgress->SetAutoDelete(true);
            CUIXmlInit::InitLoadscreenProgress(uiXml, "loading_progress", 0, loadingProgress);
        };

    const auto loadBackground = [&] { CUIXmlInit::InitWindow(uiXml, "background", 0, this); };

    progressUnderBackground = uiXml.ReadAttribInt("loading_progress", 0, "under_background", 1) ? true : false;
    if (progressUnderBackground)
    {
        loadProgressBar();
        loadBackground();
    }
    else
    {
        loadBackground();
        loadProgressBar();
    }

    if (!logoFirst)
        loadingLogo = UIHelper::CreateStatic(uiXml, "loading_logo", this);

    if (uiXml.NavigateToNode("loading_level", 0))
        loadingLevel = UIHelper::CreateStatic(uiXml, "loading_level", this);

    if (uiXml.NavigateToNode("loading_progress_percent", 0))
        loadingProgressPercent = UIHelper::CreateStatic(uiXml, "loading_progress_percent", this);

    loadingStage = UIHelper::CreateStatic(uiXml, "loading_stage", this);

    if (uiXml.NavigateToNode("loading_header", 0))
        loadingHeader = UIHelper::CreateStatic(uiXml, "loading_header", this);

    if (uiXml.NavigateToNode("loading_tip_number", 0))
        loadingTipNumber = UIHelper::CreateStatic(uiXml, "loading_tip_number", this);

    if (uiXml.NavigateToNode("loading_tip", 0))
        loadingTip = UIHelper::CreateStatic(uiXml, "loading_tip", this);
}

void UILoadingScreen::Update(const int stagesCompleted, const int stagesTotal) 
{
    loadingProgress->SetPos(stagesCompleted, stagesTotal);

    CUIWindow::Update();
    Draw();
}

void UILoadingScreen::ForceFinish() 
{
    loadingProgress->SetPos(1.f);
}

void UILoadingScreen::SetLevelLogo(const char* name) const 
{ 
    loadingLogo->InitTexture(name); 

    // [GW] intro\intro_<level>_<number>: the name of the level
    const char* level = strstr(name, "intro_");
    if (!loadingLevel || !level)
        return;
    string256 id;
    xr_strcpy(id, level + xr_strlen("intro_"));
    if (char* number = strrchr(id, '_'); number && number[1] >= '0' && number[1] <= '9')
        *number = 0;
    const shared_str title = g_pStringTable->translate(id);
    loadingLevel->TextItemControl()->SetText(xr_strcmp(title.c_str(), id) ? title.c_str() : "");
}

void UILoadingScreen::SetStageTitle(const char* title) const 
{
    loadingStage->TextItemControl()->SetText(title);
}

void UILoadingScreen::SetStageTip(const char* header, const char* tipNumber,
                                  const char* tip) const 
{
    if (loadingHeader)
        loadingHeader->TextItemControl()->SetText(header);

    if (loadingTipNumber)
        loadingTipNumber->TextItemControl()->SetText(tipNumber);

    if (loadingTip)
        loadingTip->TextItemControl()->SetText(tip);
}

void UILoadingScreen::Draw()
{
    CUIWindow::Draw();
}