#!/bin/sh
# build.sh <picture for the back, jpg> <out folder>: the launcher with Mono's compiler; runs on the .NET Framework 4.5+ of Windows 10 and 11.
# Compiled against Microsoft's own reference assemblies, not Mono's: Mono has methods that Windows lacks (String.Split(char)), and those fail only there.
# REF: build/.NETFramework/v4.5 of the NuGet package Microsoft.NETFramework.ReferenceAssemblies.net45
set -e
cd "$(dirname "$0")"; mkdir -p "$2"
R="${REF:-/tmp/ref/build/.NETFramework/v4.5}"
[ -f "$R/mscorlib.dll" ] || { echo "no reference assemblies in $R"; exit 1; }
mcs -optimize+ -target:winexe -platform:x64 -langversion:5 -win32icon:icon.ico -resource:icon.ico,icon.ico -resource:"$1",back.jpg \
 -nostdlib -noconfig -lib:"$R" -r:"$R/mscorlib.dll" -r:"$R/System.dll" -r:"$R/System.Core.dll" \
 -r:"$R/System.Windows.Forms.dll" -r:"$R/System.Drawing.dll" -r:"$R/System.Web.Extensions.dll" -r:"$R/System.IO.Compression.dll" -r:"$R/System.IO.Compression.FileSystem.dll" \
 -out:"$2/GlobalWarIX_Launcher.exe" Core.cs Window.cs
