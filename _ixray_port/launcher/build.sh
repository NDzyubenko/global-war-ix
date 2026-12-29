#!/bin/sh
# build.sh <picture for the back, jpg> <out folder>: the launcher with Mono's compiler; runs on the .NET Framework 4 of Windows 10 and 11
set -e
cd "$(dirname "$0")"; mkdir -p "$2"
mcs -optimize+ -target:winexe -platform:x64 -langversion:5 -win32icon:icon.ico -resource:icon.ico,icon.ico -resource:"$1",back.jpg \
 -r:System.Windows.Forms.dll -r:System.Drawing.dll -r:System.Web.Extensions.dll -r:System.IO.Compression.dll -r:System.IO.Compression.FileSystem.dll \
 -out:"$2/GlobalWarIX_Launcher.exe" Core.cs Window.cs
