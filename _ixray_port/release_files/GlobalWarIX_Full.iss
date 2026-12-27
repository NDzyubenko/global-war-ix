; Global War IX, the complete game (Inno Setup 6). Built by make_full.ps1.
; Nothing else is needed: GW's assets, the engine, all layers, STCoP Weapon Pack, the VC++ runtime are inside.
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
#define Skip "level_stat.tga,build.prj,Thumbs.db"
; sounds are packed already
Source: "{#Build}\gamedata\*"; DestDir: "{app}\gamedata"; Excludes: "*.ogg,\configs,\shaders,{#Skip}"; Flags: recursesubdirs ignoreversion
Source: "{#Build}\ixr_addons\15_stcop_assets\*"; DestDir: "{app}\ixr_addons\15_stcop_assets"; Excludes: "*.ogg,{#Skip}"; Flags: recursesubdirs ignoreversion
Source: "{#Build}\gamedata\*.ogg"; DestDir: "{app}\gamedata"; Flags: recursesubdirs ignoreversion nocompression
Source: "{#Build}\ixr_addons\15_stcop_assets\*.ogg"; DestDir: "{app}\ixr_addons\15_stcop_assets"; Flags: recursesubdirs ignoreversion nocompression skipifsourcedoesntexist

[Dirs]
Name: "{app}\gamedata\configs"
Name: "{app}\appdata_ix"

[Icons]
Name: "{autodesktop}\Global War IX"; Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"; Tasks: desktop
Name: "{autoprograms}\Global War IX"; Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\docs\README.txt"; Description: "{cm:Readme}"; Flags: postinstall shellexec skipifsilent unchecked
Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Global War IX}"; Flags: postinstall nowait skipifsilent

; caches and logs; savedgames, screenshots and user.ltx stay
[UninstallDelete]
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
