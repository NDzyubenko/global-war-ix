; Global War IX installer (Inno Setup 6). Built by make_release.ps1:
;   ISCC /DAppVersion=0.1 /DStage=<release\stage> /O<release> GlobalWarIX.iss
; Ships the engine and the ixr_addons layers. GW's assets stay in the player's Global War install:
; {app}\gamedata\<dir> are junctions to <GW>\gamedata\<dir>, made after install and removed (links only)
; before uninstall, so nothing in the Global War folder is ever written or deleted.

#ifndef AppVersion
  #define AppVersion "0.1"
#endif
#ifndef Stage
  #define Stage "..\release\stage"
#endif

[Setup]
AppId={{6F2B7A3E-1C4D-4E8B-9A55-2D7E0B3C9F41}
AppName=Global War IX
AppVersion={#AppVersion}
AppVerName=Global War IX {#AppVersion}
DefaultDirName={sd}\Games\Global War IX
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=GlobalWarIX_Setup_{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=no
DiskSpanning=yes
DiskSliceSize=max
LZMANumBlockThreads=4
WizardStyle=modern
UninstallDisplayIcon={app}\bin\xrEngine.exe
UninstallDisplayName=Global War IX {#AppVersion}
DirExistsWarning=no

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
ru.GwTitle=Папка Global War
ru.GwSub=Где установлен Global War Beta 0.5.5?
ru.GwText=Global War IX берёт из него карты, модели, звуки и текстуры. Сам Global War не изменяется. Укажи папку, в которой лежит gamedata.
ru.GwBad=В этой папке не найден Global War: нет gamedata\levels или gamedata\spawns\all.spawn.
ru.GwSame=Global War IX нельзя ставить в папку Global War или внутрь неё. Выбери другую папку.
ru.VcMissing=Не найден Microsoft Visual C++ Redistributable 2015-2022 (x64). Без него игра не запустится. Скачай его: https://aka.ms/vs/17/release/vc_redist.x64.exe%n%nПродолжить установку?
ru.LinkFail=Не удалось связать папку %1 с Global War. Код: %2
ru.Readme=Открыть README
ru.NotEmpty=Папка %1 не пуста. Выбери пустую папку или папку с прошлой установкой Global War IX.
en.GwTitle=Global War folder
en.GwSub=Where is Global War Beta 0.5.5 installed?
en.GwText=Global War IX uses its maps, models, sounds and textures. Global War itself is not changed. Pick the folder that contains gamedata.
en.GwBad=Global War was not found in this folder: gamedata\levels or gamedata\spawns\all.spawn is missing.
en.GwSame=Global War IX cannot be installed into the Global War folder or inside it. Pick another folder.
en.VcMissing=Microsoft Visual C++ Redistributable 2015-2022 (x64) was not found. The game will not start without it: https://aka.ms/vs/17/release/vc_redist.x64.exe%n%nContinue the installation?
en.LinkFail=Could not link the folder %1 to Global War. Code: %2
en.Readme=Open README
en.NotEmpty=The folder %1 is not empty. Pick an empty folder or a previous Global War IX install.

[Files]
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Dirs]
Name: "{app}\gamedata\configs"
Name: "{app}\appdata_ix"

[Icons]
Name: "{autodesktop}\Global War IX"; Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"
Name: "{autoprograms}\Global War IX"; Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\docs\README.txt"; Description: "{cm:Readme}"; Flags: postinstall shellexec skipifsilent unchecked
Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Global War IX}"; Flags: postinstall nowait skipifsilent

[Code]
const
  GW_REPARSE_POINT = $400;

function GetFileAttributes(lpFileName: String): Cardinal;
  external 'GetFileAttributesW@kernel32.dll stdcall';

var
  GwPage: TInputDirWizardPage;

function GwDir(): String;
begin
  Result := RemoveBackslashUnlessRoot(GwPage.Values[0]);
end;

function IsGwFolder(const Dir: String): Boolean;
begin
  Result := DirExists(AddBackslash(Dir) + 'gamedata\levels') and FileExists(AddBackslash(Dir) + 'gamedata\spawns\all.spawn');
end;

function FindGw(): String;
var
  Cands: array of String;
  I: Integer;
begin
  Result := '';
  SetArrayLength(Cands, 6);
  Cands[0] := 'D:\Games\Global War';
  Cands[1] := 'C:\Games\Global War';
  Cands[2] := 'E:\Games\Global War';
  Cands[3] := ExpandConstant('{commonpf32}\Global War');
  Cands[4] := ExpandConstant('{commonpf64}\Global War');
  Cands[5] := 'D:\Global War';
  for I := 0 to GetArrayLength(Cands) - 1 do
    if IsGwFolder(Cands[I]) then begin Result := Cands[I]; exit; end;
end;

function VcInstalled(): Boolean;
var
  V: Cardinal;
begin
  Result := (RegQueryDWordValue(HKLM64, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Installed', V) and (V = 1))
         or FileExists(ExpandConstant('{sys}\msvcp140.dll')) and FileExists(ExpandConstant('{sys}\vcruntime140_1.dll'));
end;

// Only an empty folder or a previous Global War IX install: never overwrite another build or game folder.
function DirUsable(const Dir: String): Boolean;
var
  FR: TFindRec;
begin
  Result := True;
  if not DirExists(Dir) or FileExists(AddBackslash(Dir) + 'unins000.dat') then exit;
  if FindFirst(AddBackslash(Dir) + '*', FR) then
  try
    repeat
      if (FR.Name <> '.') and (FR.Name <> '..') then begin Result := False; exit; end;
    until not FindNext(FR);
  finally
    FindClose(FR);
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  App, Gw: String;
begin
  Result := '';
  App := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  Gw := GwDir();
  if not IsGwFolder(Gw) then Result := CustomMessage('GwBad')
  else if Pos(Lowercase(AddBackslash(Gw)), Lowercase(AddBackslash(App))) = 1 then Result := CustomMessage('GwSame')
  else if not DirUsable(App) then Result := FmtMessage(CustomMessage('NotEmpty'), [App]);
end;

procedure InitializeWizard();
begin
  GwPage := CreateInputDirPage(wpWelcome, CustomMessage('GwTitle'), CustomMessage('GwSub'), CustomMessage('GwText'), False, '');
  GwPage.Add('');
  GwPage.Values[0] := FindGw();
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  App, Gw: String;
begin
  Result := True;
  if CurPageID = wpWelcome then
  begin
    if not VcInstalled() then
      Result := SuppressibleMsgBox(CustomMessage('VcMissing'), mbConfirmation, MB_YESNO, IDYES) = IDYES;
  end
  else if CurPageID = GwPage.ID then
  begin
    if not IsGwFolder(GwDir()) then
    begin
      SuppressibleMsgBox(CustomMessage('GwBad'), mbError, MB_OK, IDOK);
      Result := False;
      exit;
    end;
    if not WizardSilent() then
      WizardForm.DirEdit.Text := AddBackslash(ExtractFileDir(GwDir())) + 'Global War IX';
  end
  else if CurPageID = wpSelectDir then
  begin
    App := Lowercase(AddBackslash(WizardDirValue()));
    Gw := Lowercase(AddBackslash(GwDir()));
    if Pos(Gw, App) = 1 then
    begin
      SuppressibleMsgBox(CustomMessage('GwSame'), mbError, MB_OK, IDOK);
      Result := False;
    end
    else if not DirUsable(RemoveBackslashUnlessRoot(WizardDirValue())) then
    begin
      SuppressibleMsgBox(FmtMessage(CustomMessage('NotEmpty'), [WizardDirValue()]), mbError, MB_OK, IDOK);
      Result := False;
    end;
  end;
end;

function IsSkipped(const Name: String): Boolean;
var
  N: String;
begin
  N := Lowercase(Name);
  Result := (N = 'configs') or (N = 'scripts') or (N = 'shaders') or (N = 'fonts') or (N = 'tools');
end;

procedure LinkGwData();
var
  Src, Dst: String;
  FR: TFindRec;
  Code: Integer;
begin
  Src := AddBackslash(GwDir()) + 'gamedata\';
  Dst := ExpandConstant('{app}\gamedata\');
  ForceDirectories(Dst);
  if FindFirst(Src + '*', FR) then
  try
    repeat
      if (FR.Name = '.') or (FR.Name = '..') then continue;
      if FR.Attributes and FILE_ATTRIBUTE_DIRECTORY <> 0 then
      begin
        if IsSkipped(FR.Name) or DirExists(Dst + FR.Name) then continue;
        if not Exec(ExpandConstant('{cmd}'), '/c mklink /J "' + Dst + FR.Name + '" "' + Src + FR.Name + '"', '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
          SuppressibleMsgBox(FmtMessage(CustomMessage('LinkFail'), [FR.Name, IntToStr(Code)]), mbError, MB_OK, IDOK);
      end
      else
        CopyFile(Src + FR.Name, Dst + FR.Name, False);
    until not FindNext(FR);
  finally
    FindClose(FR);
  end;
  SaveStringToFile(ExpandConstant('{app}\gw_path.txt'), GwDir(), False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    LinkGwData();
  end;
end;

// Uninstall: remove the junctions themselves (RemoveDir on a junction deletes only the link), then the
// files copied from GW and our empty folders. Never recurse into gamedata, so GW is untouched even if a link stays.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  G: String;
  FR: TFindRec;
begin
  if CurUninstallStep <> usUninstall then exit;
  G := ExpandConstant('{app}\gamedata\');
  if FindFirst(G + '*', FR) then
  try
    repeat
      if (FR.Name = '.') or (FR.Name = '..') then continue;
      if FR.Attributes and GW_REPARSE_POINT <> 0 then
        RemoveDir(G + FR.Name)
      else if FR.Attributes and FILE_ATTRIBUTE_DIRECTORY = 0 then
        DeleteFile(G + FR.Name);
    until not FindNext(FR);
  finally
    FindClose(FR);
  end;
  DelTree(G + 'configs', True, True, True);
  RemoveDir(G);
  DeleteFile(ExpandConstant('{app}\gw_path.txt'));
end;
