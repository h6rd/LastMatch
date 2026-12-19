import os
import shutil
import stat
import subprocess
import urllib.request
import zipfile
from pathlib import Path

from ..paths import app_dir, data_dir
from .constants import VANILLA_FILES
from .steam import IS_WINDOWS


def say(text):
    print(text, flush=True)


def tools_dir():
    path = data_dir() / "tools"
    path.mkdir(parents=True, exist_ok=True)
    return path


def find_s2v(explicit):
    names = ["Source2Viewer-CLI", "Source2Viewer-CLI.exe", "cli", "cli.exe"]
    if explicit:
        return str(explicit)
    env = os.environ.get("D2PFX_S2V")
    if env:
        return env
    for name in names[:2]:
        found = shutil.which(name)
        if found:
            return found
    for folder in (app_dir(), data_dir() / "tools"):
        for name in names:
            candidate = folder / name
            if candidate.is_file():
                return str(candidate)
    return download_s2v()


def download_s2v():
    asset = "cli-windows-x64.zip" if IS_WINDOWS else "cli-linux-x64.zip"
    url = f"https://github.com/ValveResourceFormat/ValveResourceFormat/releases/latest/download/{asset}"
    target = tools_dir()
    say(f"downloading Source2Viewer-CLI: {url}")
    archive = target / asset
    try:
        urllib.request.urlretrieve(url, archive)
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(target)
    except Exception as error:
        raise SystemExit(f"download failed ({error}). Put Source2Viewer-CLI next to the executable or pass --s2v")
    finally:
        archive.unlink(missing_ok=True)
    for name in ("Source2Viewer-CLI", "Source2Viewer-CLI.exe", "cli", "cli.exe"):
        for found in target.rglob(name):
            if found.is_file():
                found.chmod(found.stat().st_mode | stat.S_IEXEC)
                return str(found)
    raise SystemExit("no Source2Viewer-CLI executable found in the archive")


def extract_vanilla(vpk, s2v, work):
    extracted = work / "vanilla_raw"
    shutil.rmtree(extracted, ignore_errors=True)
    extracted.mkdir(parents=True)
    result = {}
    for name, inner in VANILLA_FILES.items():
        say(f"extracting from the game: {inner}")
        completed = subprocess.run(
            [s2v, "-i", str(vpk), "--vpk_filepath", inner, "-d", "-o", str(extracted)],
            capture_output=True,
            text=True,
        )
        matches = [path for path in extracted.rglob(name) if path.is_file()]
        if not matches:
            raise SystemExit(f"could not extract {inner}\n{completed.stdout}\n{completed.stderr}")
        result[name] = matches[0]
    return result


def use_vanilla_dir(folder):
    result = {}
    for name in VANILLA_FILES:
        path = Path(folder) / name
        if not path.is_file():
            raise SystemExit(f"{folder} has no {name}")
        result[name] = path
    return result