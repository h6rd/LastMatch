# LastMatch

[![CI](https://github.com/h6rd/LastMatch/actions/workflows/ci.yml/badge.svg)](https://github.com/h6rd/LastMatch/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/h6rd/LastMatch)](https://github.com/h6rd/LastMatch/releases/latest)

An animated Dota 2 main-menu wallpaper with a frosted info card on top of it:

- last match summary (hero, result, KDA, items) in a blurred glass card;
- communication score, behavior score and MMR under it;
- a **now playing** plate with cover art, title and artist, fed by whatever plays on your PC;
- a button to show or hide the last-match hero (the 3D scene is what causes lag for some people).

https://github.com/user-attachments/assets/8e92971d-a4a8-493b-999d-a08720410af2


LastMatch ships two tools:

| Tool | What it does |
| --- | --- |
| `lastmatch-build` | Takes the current game files, patches them, compiles them and packs a `pak01_dir.vpk`. Re-run it after every game update. |
| `lastmatch-np` | Now-playing feed. A background daemon on Linux, a tray app on Windows. |

## Quick start

1. Download the archive for your OS from the [latest release](https://github.com/h6rd/LastMatch/releases/latest) and unpack it.
2. Put your wallpaper video next to the executable as `d2pfx_bg.webm`.
3. Build the mod:

   ```sh
   ./lastmatch-build            # Linux
   lastmatch-build.exe          # Windows
   ```

   The result is `build/pak01_dir.vpk`.
4. Load that VPK the same way you load any other Dota 2 mod (see [Loading the VPK](#loading-the-vpk)).
5. Optional: start the now-playing feed, see [Now playing](#now-playing).

Useful options:

```text
--dota PATH         'dota 2 beta' folder (auto-detected from Steam libraries by default)
--video PATH        wallpaper video, default: ./d2pfx_bg.webm
--out PATH          output folder, default: ./build
--lang {en,ru}      language of the in-game labels, default: en
--skip-compile      only write patched sources to build/work/src
--vanilla-dir PATH  use already extracted vanilla files instead of reading the game
--no-static         do not ship the static hero_loadout and home replacements
--s2v PATH          path to Source2Viewer-CLI (downloaded automatically if missing)
```

## Requirements

- Dota 2 installed through Steam.
- The video must be a WebM that Panorama can play. Short loops (a few seconds) are fine. Heavy videos cost CPU because the blur uses a second copy of the same video.
- Linux now-playing: `playerctl` (`pacman -S playerctl`, `apt install playerctl`).
- Windows now-playing: nothing extra, the binary is self-contained.

Compiling uses the bundled resource compiler wrapper, which downloads the Valve resource compiler on first run into your data folder (`~/.local/share/d2pfx_compiler` or `%LOCALAPPDATA%\d2pfx_compiler`).

## Now playing

The game cannot make network requests from menu scripts, so a small helper renders a ready-made PNG plate and serves it on `http://127.0.0.1:8765/np.png`. The menu reloads that image every few seconds. Nothing leaves your machine.

### Linux

Captures every player on the system through MPRIS (browsers, Spotify, mpv and so on):

```sh
./lastmatch-np                       # run in the foreground
./lastmatch-np --install-service     # install and start as a systemd user service
./lastmatch-np --uninstall-service
```

### Windows

Run `lastmatch-np.exe`. It lives in the system tray and reads the Windows media controls (anything that shows up in the volume flyout). The tray menu has *Start with Windows*, *Settings* and *Quit*.

### Navidrome (optional)

Copy `examples/lastmatch_np.json` next to the executable (or into the config folder) and fill in your server. Empty `user` or `password` keeps Navidrome disabled. Navidrome is used as a fallback when no local player is active.

```json
{
  "port": 8765,
  "poll_seconds": 2,
  "navidrome": {
    "url": "http://localhost:4533",
    "user": "",
    "password": "",
    "only_this_user": true
  }
}
```

Config lookup order: next to the executable, then `~/.config/LastMatch/` (Linux) or `%APPDATA%\LastMatch\` (Windows). The password is stored in plain text, so keep the file out of git (it is in `.gitignore`).

## Loading the VPK

`lastmatch-build` only produces the VPK. How it gets loaded is up to you, usually by adding a search path to `game/dota/gameinfo.gi`. Game updates overwrite `gameinfo.gi`, which is the most common reason a mod silently stops loading. Check it first when the menu looks vanilla again.

## After a game update

Run `lastmatch-build` again. It re-extracts the vanilla files from the updated game and re-applies the patches. If Valve changed the structure of a file, the build stops with `PATCH FAILED` and names the element it could not find. Open an issue and attach the fresh vanilla files (see [docs/troubleshooting.md](docs/troubleshooting.md)).

`hero_loadout_background_images` and `dashboard_page_home` are shipped as full static replacements, not patches. If an update changes them, build once with `--no-static`, or compare `build/work/home_vs_vanilla.diff`.

## Build from source

```sh
git clone https://github.com/h6rd/LastMatch
cd LastMatch
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
lastmatch build --help
```

Binaries are built with PyInstaller:

```sh
pip install -e ".[binaries]"
pyinstaller --onefile --name lastmatch-build --collect-data d2pfx packaging/entry_build.py
pyinstaller --onefile --name lastmatch-np packaging/entry_np.py
```

## Project layout

```text
src/d2pfx/   (internal Python package name, kept short on purpose)
  build/     extraction, patching, VPK writer, build pipeline
  np/        now-playing core, Linux daemon, Windows tray app
  assets/    CSS overlay, menu script, static panorama files
  vendor/    bundled panorama resource compiler wrapper
tests/       unit tests
docs/        how it works, troubleshooting
packaging/   PyInstaller entry points
```

More detail: [docs/how-it-works.md](docs/how-it-works.md).

## Disclaimer

This is an unofficial fan project, not affiliated with or endorsed by Valve. It does not redistribute any Valve files: everything is extracted from your own installation at build time. Modifying game files is done at your own risk. Check Valve's terms before using it on VAC-secured servers.

## License

[GNUv3](LICENSE)
