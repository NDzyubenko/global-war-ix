@echo off
for /f "delims=" %%i in ('"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath') do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul
cd /d %~dp0
cl /nologo /std:c++20 /O2 /EHsc /DNOMINMAX_ /I"D:/Games/ixray-1.6-stcop/build/x64/Engine-Windows/packages/ImeSense.Packages.LibVorbis.1.3.7.4/native/include" /I"D:/Games/ixray-1.6-stcop/build/x64/Engine-Windows/packages/ImeSense.Packages.LibOgg.1.3.5.4/native/include" /Fe%1.exe %1.cpp /link /LIBPATH:D:/Games/ixray-1.6-stcop/build/x64/Engine-Windows/packages/ImeSense.Packages.LibVorbis.1.3.7.4/native/lib/x64/Release
