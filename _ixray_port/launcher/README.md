# Launcher

`Core.cs` checks, downloads, installs, rolls back; `Window.cs` is the window; `build.sh <back.jpg> <out>` builds `GlobalWarIX_Launcher.exe` (Mono's `mcs`,
runs on the .NET Framework that Windows 10 and 11 have). The picture for the back is a shot of the game and is not kept here.
The launcher lies in the game folder; its own files (settings, log, the way back) are in `launcher\`.

A release: `python make_update.py <version> <folder> <news.json> <out> [previous update.json]` gives `update.json` and `gw_update_<version>.zip`.
Both go into one GitHub release of this repository, tag `v<version>`, not a pre-release: the launcher asks for `releases/latest/download/update.json`.
Never delete old releases: files that did not change since are still taken from them. A release with another purpose must not become "latest" without an `update.json`.

Tests: `python test_launcher.py GlobalWarIX_Launcher.exe` (add `mono` on Linux). `/root:<folder> /source:<folder or http://127.0.0.1:port> /do:check|verify|update|back`.
