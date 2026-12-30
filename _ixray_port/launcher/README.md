# Launcher

`Core.cs` checks, downloads, installs, rolls back; `Window.cs` is the window; `build.sh <back.jpg> <out>` builds `GlobalWarIX_Launcher.exe` (Mono's `mcs`,
runs on the .NET Framework that Windows 10 and 11 have). The picture for the back is a shot of the game and is not kept here.
The launcher lies in the game folder; its own files (settings, log, the way back) are in `launcher\`.

A release: `python make_update.py <version> <folder> <news.json> <out> [previous update.json]` gives `update.json` and `gw_update_<version>.zip`.
Both go into one GitHub release of this repository, tag `v<version>`, not a pre-release: the launcher asks for `releases/latest/download/update.json`.
Never delete old releases: files that did not change since are still taken from them. A release with another purpose must not become "latest" without an `update.json`.

Tests: `python test_launcher.py GlobalWarIX_Launcher.exe` (add `mono` on Linux). `/root:<folder> /source:<folder or http://127.0.0.1:port> /do:check|verify|update|back`.

The whole game: `make_base.py` (called by `..\make_full.ps1`) gives a list of every file and parts of up to 1.9 GB; they go into a release of their own in the repository `global-war-ix-files`, tag `base-<version>`,
which must NOT be marked "latest" (the "latest" one has `update.json`). `make_update.py --base base.json` puts the list into the update; later updates take it over.
The launcher brings back missing files at every start and compares every file only when asked; files that the game or the player changes (options, faction editor) are only brought back.
Only the one-piece game is handled so. Players of 1.0 + 1.2 (layers) get updates and the repair of the updates' files.

The parts may move to another storage without a new launcher: `make_update.py ... --at https://...` (the storage must answer to range requests).

The next version: `collect.py` finds what changed in the game, `make_update.py` packs it, `publish.ps1` uploads (only the owner runs it). A published version is never replaced, a change needs a new number.
