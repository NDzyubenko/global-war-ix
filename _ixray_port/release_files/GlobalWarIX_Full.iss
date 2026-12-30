; Global War IX, the complete game (Inno Setup 6). Built by make_full.ps1.
; Nothing else is needed: the one-piece game (make_one_game.py), the engine, the VC++ runtime and the launcher are inside.
; What is installed must be the same as the list of make_base.py: the launcher compares the game with it.
; Its own AppId: release 0.1 linked gamedata into the player's Global War, and an update over such links
; would write into that folder.

[Setup]
AppId={{B0C6A6F2-5E0B-4C0B-8B1E-3F7C2A9D6E15}
AppName=Global War IX
AppVersion={#AppVersion}
AppVerName=Global War IX {#AppVersion}
DefaultDirName={sd}\Games\Global War IX
DisableDirPage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=GlobalWarIX_Full_{#AppVersion}
Compression=lzma2/{#Level}
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=5
DiskSpanning=yes
DiskSliceSize=1990000000
WizardStyle=modern
UninstallDisplayIcon={app}\bin\xrEngine.exe
UninstallDisplayName=Global War IX {#AppVersion}
DirExistsWarning=no

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
ru.Readme=Открыть README
ru.Desktop=Ярлык на рабочем столе
ru.NotEmpty=Папка %1 не пуста. Выбери пустую папку или папку с прошлой установкой полной версии Global War IX.
ru.Latin=В пути к папке есть русские буквы или особые символы: %1%nИз такой папки игра вылетает. Выбери путь только с латинскими буквами, например C:\Games\Global War IX.
en.Latin=The path has non-Latin characters: %1%nThe game crashes from such a folder. Pick a path with Latin letters only, for example C:\Games\Global War IX.
en.Readme=Open README
en.Desktop=Desktop shortcut
en.NotEmpty=The folder %1 is not empty. Pick an empty folder or a previous install of the full Global War IX.

[Tasks]
Name: "desktop"; Description: "{cm:Desktop}"

[Files]
Source: "{#Stage}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
#define Skip "level_stat.tga,build.prj,Thumbs.db,desktop.ini"
; sounds are packed already
Source: "{#Build}\gamedata\*"; DestDir: "{app}\gamedata"; Excludes: "*.ogg,\configs\axr_options.ltx,\configs\gw_version.ltx,*.write.ltx,*.gwnew,*.gwold,*.bak,*.orig,*.log,*.mdmp,*.py,{#Skip}"; Flags: recursesubdirs ignoreversion
Source: "{#Build}\gamedata\*.ogg"; DestDir: "{app}\gamedata"; Flags: recursesubdirs ignoreversion nocompression

; an older full version had its layers here; in the one-piece game they would lie over the new files. Layers of the player stay
[InstallDelete]
Type: filesandordirs; Name: "{app}\ixr_addons\00_ixray_core"
Type: filesandordirs; Name: "{app}\ixr_addons\05_gw_war"
Type: filesandordirs; Name: "{app}\ixr_addons\06_war_core"
Type: filesandordirs; Name: "{app}\ixr_addons\10_gw_ixray_compat"
Type: filesandordirs; Name: "{app}\ixr_addons\12_ix_ui"
Type: filesandordirs; Name: "{app}\ixr_addons\15_stcop_assets"
Type: filesandordirs; Name: "{app}\ixr_addons\20_gw_stcop"
Type: filesandordirs; Name: "{app}\ixr_addons\25_gw_sights"
Type: filesandordirs; Name: "{app}\ixr_addons\30_gw_mods"
Type: filesandordirs; Name: "{app}\ixr_addons\40_gw_ui"
Type: filesandordirs; Name: "{app}\ixr_addons\45_gw_base_staff"
Type: filesandordirs; Name: "{app}\ixr_addons\50_gw_anomalies"
Type: filesandordirs; Name: "{app}\ixr_addons\51_gw_marsh_fog"
Type: filesandordirs; Name: "{app}\ixr_addons\52_gw_puddles"
Type: filesandordirs; Name: "{app}\ixr_addons\53_gw_ixrtr"
Type: filesandordirs; Name: "{app}\ixr_addons\54_gw_vehicles"
Type: filesandordirs; Name: "{app}\ixr_addons\55_gw_terrain"
Type: filesandordirs; Name: "{app}\ixr_addons\56_gw_flora"
Type: filesandordirs; Name: "{app}\ixr_addons\57_gw_skies"
Type: filesandordirs; Name: "{app}\ixr_addons\58_gw_light"
Type: filesandordirs; Name: "{app}\ixr_addons\60_gw_weather"
Type: filesandordirs; Name: "{app}\ixr_addons\61_gw_packs"
Type: filesandordirs; Name: "{app}\ixr_addons\62_gw_grass"
Type: filesandordirs; Name: "{app}\ixr_addons\63_gw_torch"
Type: filesandordirs; Name: "{app}\ixr_addons\64_gw_optics"
Type: filesandordirs; Name: "{app}\ixr_addons\65_gw_guns"
Type: filesandordirs; Name: "{app}\ixr_addons\66_gw_flora_mix"
Type: filesandordirs; Name: "{app}\ixr_addons\67_gw_autumn"
Type: filesandordirs; Name: "{app}\ixr_addons\68_gw_ak_look"
Type: filesandordirs; Name: "{app}\ixr_addons\69_gw_grips"
Type: filesandordirs; Name: "{app}\ixr_addons\70_gw_detail"
Type: filesandordirs; Name: "{app}\ixr_addons\71_gw_leaders"
Type: filesandordirs; Name: "{app}\ixr_addons\72_gw_gamma_guns"
Type: filesandordirs; Name: "{app}\ixr_addons\73_gw_own_grips"
Type: filesandordirs; Name: "{app}\ixr_addons\90_gw_update"

[Dirs]
Name: "{app}\ixr_addons"
Name: "{app}\appdata_ix"

[Icons]
Name: "{autodesktop}\Global War IX"; Filename: "{app}\GlobalWarIX_Launcher.exe"; WorkingDir: "{app}"; Tasks: desktop
Name: "{autoprograms}\Global War IX"; Filename: "{app}\GlobalWarIX_Launcher.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\docs\README.txt"; Description: "{cm:Readme}"; Flags: postinstall shellexec skipifsilent unchecked
Filename: "{app}\GlobalWarIX_Launcher.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Global War IX}"; Flags: postinstall nowait skipifsilent

; caches and logs; savedgames, screenshots and user.ltx stay
[UninstallDelete]
Type: filesandordirs; Name: "{app}\launcher"
Type: files; Name: "{app}\GlobalWarIX_Launcher.exe*"
Type: filesandordirs; Name: "{app}\appdata_ix\level_cache"
Type: filesandordirs; Name: "{app}\appdata_ix\shaders_cache"
Type: filesandordirs; Name: "{app}\appdata_ix\fix_texture_thm"
Type: filesandordirs; Name: "{app}\appdata_ix\logs"
Type: files; Name: "{app}\appdata_ix\gw_sounds.cache"
Type: files; Name: "{app}\appdata_ix\tmp.ltx"
Type: files; Name: "{app}\_g_script.log"
Type: files; Name: "{app}\imgui.ini"

[Code]
// Only an empty folder, a previous full install, or the saves an uninstall left: never overwrite another build or game folder.
function DirUsable(const Dir: String): Boolean;
var
  FR: TFindRec;
begin
  Result := True;
  if not DirExists(Dir) or FileExists(AddBackslash(Dir) + 'docs\full_version.txt') then exit;
  if FindFirst(AddBackslash(Dir) + '*', FR) then
  try
    repeat
      if (FR.Name <> '.') and (FR.Name <> '..') and (CompareText(FR.Name, 'appdata_ix') <> 0) then begin Result := False; exit; end;
    until not FindNext(FR);
  finally
    FindClose(FR);
  end;
end;

// The engine opens files by ANSI names: a path with other letters crashes it.
function IsLatin(const Dir: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to Length(Dir) do
    if Ord(Dir[I]) > 126 then exit;
  Result := True;
end;

function DirProblem(const Dir: String): String;
begin
  Result := '';
  if not IsLatin(Dir) then Result := FmtMessage(CustomMessage('Latin'), [Dir])
  else if not DirUsable(Dir) then Result := FmtMessage(CustomMessage('NotEmpty'), [Dir]);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := DirProblem(RemoveBackslashUnlessRoot(ExpandConstant('{app}')));
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Msg: String;
begin
  Result := True;
  if CurPageID <> wpSelectDir then exit;
  Msg := DirProblem(RemoveBackslashUnlessRoot(WizardDirValue()));
  if Msg <> '' then
  begin
    SuppressibleMsgBox(Msg, mbError, MB_OK, IDOK);
    Result := False;
  end;
end;
