import platform
import re
from pathlib import Path

from .constants import VPK_FILE

IS_WINDOWS = platform.system() == "Windows"


def steam_roots():
    roots = []
    home = Path.home()
    if IS_WINDOWS:
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                roots.append(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except Exception:
            pass
        roots += [Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")]
    else:
        roots += [
            home / ".local/share/Steam",
            home / ".steam/steam",
            home / ".steam/root",
            home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        ]
    libraries = []
    for root in roots:
        libraries.append(root)
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            for match in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(errors="replace")):
                libraries.append(Path(match.group(1).replace("\\\\", "\\")))
    return libraries


def find_dota(explicit):
    if explicit:
        path = Path(explicit)
        if (path / "game" / "dota" / VPK_FILE).exists():
            return path
        raise SystemExit(f"{path} has no game/dota/{VPK_FILE}")
    for library in steam_roots():
        candidate = library / "steamapps" / "common" / "dota 2 beta"
        if (candidate / "game" / "dota" / VPK_FILE).exists():
            return candidate
    raise SystemExit("Dota 2 not found, pass its folder with --dota")
