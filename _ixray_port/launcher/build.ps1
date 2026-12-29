# build.ps1 <picture for the back, jpg> <out folder>: the launcher with the compiler that every Windows 10 and 11 has
param([string]$Back, [string]$Out)
$ErrorActionPreference = 'Stop'
$net = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$here = $PSScriptRoot
New-Item -ItemType Directory -Force $Out | Out-Null
& "$net\csc.exe" /nologo /codepage:65001 /optimize+ /target:winexe /platform:x64 "/win32icon:$here\icon.ico" "/resource:$here\icon.ico,icon.ico" "/resource:$Back,back.jpg" `
  /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Web.Extensions.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll `
  "/out:$Out\GlobalWarIX_Launcher.exe" "$here\Core.cs" "$here\Window.cs"
exit $LASTEXITCODE
