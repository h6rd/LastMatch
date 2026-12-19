import argparse
import difflib
import shutil
import sys
from pathlib import Path

from ..paths import app_dir
from .constants import OUT_DIRS, STATIC_FILES, VIDEO_DIR, VIDEO_NAME, VPK_FILE
from .patches import ASSETS, PatchError, patch_css, patch_last_match_xml, patch_manager_xml
from .s2v import extract_vanilla, find_s2v, say, use_vanilla_dir
from .steam import find_dota
from .vpk import write_vpk


def build_sources(vanilla, src_dir, static_ok, lang="en"):
    shutil.rmtree(src_dir, ignore_errors=True)
    src_dir.mkdir(parents=True)
    patch_last_match_xml(vanilla["dashboard_background_last_match.xml"], src_dir / "dashboard_background_last_match.xml", lang)
    patch_css(vanilla["dashboard_background_last_match.css"], src_dir / "dashboard_background_last_match.css")
    patch_manager_xml(vanilla["dashboard.xml"], src_dir / "dashboard.xml")
    patch_manager_xml(vanilla["dashboard_background_manager.xml"], src_dir / "dashboard_background_manager.xml")
    shutil.copy2(ASSETS / "d2pfx_stats.js", src_dir / "d2pfx_stats.js")
    if static_ok:
        for name in STATIC_FILES:
            shutil.copy2(ASSETS / name, src_dir / name)
        home_vanilla = vanilla["dashboard_page_home.xml"].read_text(encoding="utf-8").splitlines()
        home_mod = (ASSETS / "dashboard_page_home.xml").read_text(encoding="utf-8").splitlines()
        diff = "\n".join(difflib.unified_diff(home_vanilla, home_mod, "vanilla", "mod", lineterm=""))
        (src_dir.parent / "home_vs_vanilla.diff").write_text(diff, encoding="utf-8")


def run_compiler(src_dir):
    from ..vendor import compiler

    say("compiling panorama resources")
    previous = sys.argv
    sys.argv = ["compiler", str(src_dir), "--keep-source", "--no-wait"]
    try:
        compiler.main()
    finally:
        sys.argv = previous


def collect_compiled(src_dir, video):
    files = {}
    for path in sorted(src_dir.iterdir()):
        folder = OUT_DIRS.get(path.suffix)
        if folder:
            files[f"{folder}/{path.name}"] = path.read_bytes()
    expected = [
        "panorama/layout/dashboard.vxml_c",
        "panorama/layout/dashboard_background_manager.vxml_c",
        "panorama/layout/dashboard_background_last_match.vxml_c",
        "panorama/styles/dashboard_background_last_match.vcss_c",
        "panorama/scripts/d2pfx_stats.vjs_c",
    ]
    missing = [name for name in expected if name not in files]
    if missing:
        raise SystemExit("failed to compile: " + ", ".join(missing))
    files[f"{VIDEO_DIR}/{VIDEO_NAME}"] = Path(video).read_bytes()
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rebuild the menu mod: take files from the game, patch, compile, pack into a VPK")
    parser.add_argument("--dota", help="'dota 2 beta' folder")
    parser.add_argument("--s2v", help="path to Source2Viewer-CLI")
    parser.add_argument("--video", default=None, help="path to the background video (d2pfx_bg.webm)")
    parser.add_argument("--out", default=str(Path.cwd() / "build"), help="output folder")
    parser.add_argument("--vanilla-dir", help="use already extracted vanilla files from a folder instead of the game")
    parser.add_argument("--skip-compile", action="store_true", help="only generate patched sources, skip compile and VPK")
    parser.add_argument("--lang", choices=["en", "ru"], default="en", help="in-game label language")
    parser.add_argument("--no-static", action="store_true", help="do not ship the static hero_loadout and home files")
    arguments = parser.parse_args(argv)

    out = Path(arguments.out)
    work = out / "work"
    work.mkdir(parents=True, exist_ok=True)

    if arguments.vanilla_dir:
        vanilla = use_vanilla_dir(arguments.vanilla_dir)
    else:
        dota = find_dota(arguments.dota)
        say(f"Dota: {dota}")
        vanilla = extract_vanilla(dota / "game" / "dota" / VPK_FILE, find_s2v(arguments.s2v), work)

    src_dir = work / "src"
    try:
        build_sources(vanilla, src_dir, not arguments.no_static, arguments.lang)
    except PatchError as error:
        raise SystemExit(f"PATCH FAILED: {error}\nThe game update changed the file structure. Open an issue with the fresh vanilla files so the anchor can be fixed.")
    say(f"sources: {src_dir}")

    if arguments.skip_compile:
        return

    video = Path(arguments.video) if arguments.video else next(
        (p for p in (Path.cwd() / VIDEO_NAME, app_dir() / VIDEO_NAME) if p.is_file()), None
    )
    if not video or not video.is_file():
        raise SystemExit(f"{VIDEO_NAME} not found, pass --video")

    run_compiler(src_dir)
    files = collect_compiled(src_dir, video)
    destination = out / VPK_FILE
    write_vpk(files, destination)
    say(f"done: {destination} ({destination.stat().st_size // 1024} KB, {len(files)} files)")
    say("put it where your mod is loaded from. If the mod stops loading after a game update, check gameinfo.gi: updates overwrite it")

if __name__ == "__main__":
    main()
