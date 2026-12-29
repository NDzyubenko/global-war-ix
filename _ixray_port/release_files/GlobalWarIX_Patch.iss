; Update of the full Global War IX 1.0 (Inno Setup 6). Built from the stage of make_patch.py:
; ISCC /DAppVersion=1.1 /DStage=<stage> /DLevel=max /O<out> GlobalWarIX_Patch.iss
; The same AppId as the game: the folder is found by itself, and removing the game removes the update too.
; /DTest gives a build with an id of its own, for trying it on a copy.

[Setup]
#ifdef Test
AppId=GlobalWarIX_patch_test
CreateUninstallRegKey=no
UsePreviousAppDir=no
#else
AppId={{B0C6A6F2-5E0B-4C0B-8B1E-3F7C2A9D6E15}
#endif
AppName=Global War IX
AppVersion={#AppVersion}
AppVerName=Global War IX {#AppVersion}
DefaultDirName={sd}\Games\Global War IX
DisableDirPage=no
DisableProgramGroupPage=yes
AppendDefaultDirName=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputBaseFilename=GlobalWarIX_Update_{#AppVersion}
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
ru.NoGame=В папке %1 нет Global War IX 1.0. Выбери папку игры: в ней лежат bin, gamedata и ixr_addons.
en.NoGame=There is no Global War IX 1.0 in %1. Pick the folder of the game: it holds bin, gamedata and ixr_addons.
ru.Running=Закрой игру и попробуй ещё раз.
en.Running=Close the game and try again.

[Files]
; what the update replaces, once: a second run must not save the new files as old ones
Source: "{app}\bin\*"; DestDir: "{app}\_backup_before_{#AppVersion}\bin"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall; Check: FirstTime
Source: "{app}\engine_external.ltx"; DestDir: "{app}\_backup_before_{#AppVersion}"; Flags: external skipifsourcedoesntexist onlyifdoesntexist uninsneveruninstall; Check: FirstTime
Source: "{#Stage}\*"; DestDir: "{app}"; Excludes: "*.ogg"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "{#Stage}\*.ogg"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion nocompression skipifsourcedoesntexist

; the caches belong to the old files, the game makes them again
[InstallDelete]
Type: filesandordirs; Name: "{app}\appdata_ix\shaders_cache"
Type: filesandordirs; Name: "{app}\ixr_addons\90_gw_update"

[Run]
Filename: "{app}\bin\xrEngine.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Global War IX}"; Flags: postinstall nowait skipifsilent unchecked

[Code]
var
  First: Boolean;

function FirstTime: Boolean;
begin
  Result := First;
end;

function DirProblem(Dir: String): String;
begin
  Dir := AddBackslash(Dir);
  Result := '';
  if not (FileExists(Dir + 'bin\xrGame.dll') and FileExists(Dir + 'fsgame.ltx') and
          FileExists(Dir + 'ixr_addons\06_war_core\addon.init') and DirExists(Dir + 'gamedata\levels')) then
    Result := FmtMessage(CustomMessage('NoGame'), [Dir]);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  F: TFileStream;
begin
  Result := DirProblem(ExpandConstant('{app}'));
  if Result <> '' then exit;
  First := not FileExists(ExpandConstant('{app}\docs\update_version.txt'));
  try
    F := TFileStream.Create(ExpandConstant('{app}\bin\xrGame.dll'), fmOpenReadWrite);
    F.Free;
  except
    Result := CustomMessage('Running');
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  Msg: String;
begin
  Result := True;
  if CurPageID <> wpSelectDir then exit;
  Msg := DirProblem(WizardDirValue());
  if Msg <> '' then
  begin
    SuppressibleMsgBox(Msg, mbError, MB_OK, IDOK);
    Result := False;
  end;
end;
