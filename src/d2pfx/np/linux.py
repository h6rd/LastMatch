import argparse
import os
import shutil
import signal
import subprocess
import sys
import threading
from pathlib import Path

from .core import Service, Track, read_cover_url

FORMAT = "{{status}}\x1f{{artist}}\x1f{{title}}\x1f{{mpris:artUrl}}"
SERVICE_NAME = "lastmatch-np.service"


def poll_mpris():
    output = subprocess.run(
        ["playerctl", "-a", "metadata", "--format", FORMAT],
        capture_output=True,
        text=True,
        timeout=5,
    ).stdout
    playing = None
    for line in output.splitlines():
        parts = line.split("\x1f")
        if len(parts) < 4:
            continue
        status, artist, title, art_url = parts[0], parts[1], parts[2], parts[3]
        if status == "Playing" and title:
            playing = Track(title, artist, lambda url=art_url: read_cover_url(url), key=f"mpris\x1f{artist}\x1f{title}")
            break
    return playing


def unit_text():
    if getattr(sys, "frozen", False):
        command = sys.executable
    else:
        command = f"{sys.executable} -m d2pfx.np.linux"
    return (
        "[Unit]\nDescription=LastMatch now-playing feed\nAfter=graphical-session.target\n\n"
        f"[Service]\nExecStart={command}\nRestart=on-failure\nRestartSec=3\n\n"
        "[Install]\nWantedBy=default.target\n"
    )


def install_service():
    directory = Path.home() / ".config" / "systemd" / "user"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / SERVICE_NAME).write_text(unit_text())
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    subprocess.run(["systemctl", "--user", "enable", "--now", SERVICE_NAME], check=False)
    print("service installed and started:", SERVICE_NAME)


def uninstall_service():
    subprocess.run(["systemctl", "--user", "disable", "--now", SERVICE_NAME], check=False)
    (Path.home() / ".config" / "systemd" / "user" / SERVICE_NAME).unlink(missing_ok=True)
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    print("service removed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--install-service", action="store_true", help="install as a systemd user service")
    parser.add_argument("--uninstall-service", action="store_true")
    parser.add_argument("--debug", action="store_true", help="print tracks and errors to stderr")
    arguments = parser.parse_args()
    if arguments.debug:
        os.environ["LASTMATCH_DEBUG"] = "1"
    if arguments.install_service:
        install_service()
        return
    if arguments.uninstall_service:
        uninstall_service()
        return
    media = poll_mpris if shutil.which("playerctl") else None
    if media is None:
        print("playerctl not found: install it to capture system media (only Navidrome works without it)", file=sys.stderr)
    service = Service(media)
    service.start()
    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    stop.wait()
    service.stop()


if __name__ == "__main__":
    main()
