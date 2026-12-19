import asyncio
import os
import sys
from pathlib import Path

import pystray
from PIL import Image, ImageDraw
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as SessionManager,
)
from winsdk.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
)
from winsdk.windows.storage.streams import DataReader

from .core import Service, Track, config_paths

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "LastMatch"


async def read_thumbnail(reference):
    stream = await reference.open_read_async()
    size = stream.size
    if not size:
        return None
    reader = DataReader(stream.get_input_stream_at(0))
    await reader.load_async(size)
    data = bytearray(size)
    reader.read_bytes(data)
    return bytes(data)


async def poll_async():
    manager = await SessionManager.request_async()
    for session in manager.get_sessions():
        info = session.get_playback_info()
        if info is None or info.playback_status != PlaybackStatus.PLAYING:
            continue
        properties = await session.try_get_media_properties_async()
        if properties is None or not properties.title:
            continue
        thumbnail = properties.thumbnail
        loader = None
        if thumbnail is not None:
            loader = lambda reference=thumbnail: asyncio.run(read_thumbnail(reference))
        return Track(properties.title, properties.artist or "", loader, key=f"smtc\x1f{properties.artist}\x1f{properties.title}")
    return None


def poll_smtc():
    return asyncio.run(poll_async())


def run_command():
    executable = Path(sys.executable)
    pythonw = executable.with_name("pythonw.exe")
    interpreter = pythonw if pythonw.exists() else executable
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    return f'"{interpreter}" -m d2pfx.np.windows'


def autostart_enabled():
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, RUN_NAME)
            return True
    except OSError:
        return False


def set_autostart(enabled):
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, run_command())
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except OSError:
                pass


def tray_image():
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 4, 60, 60), radius=12, fill=(30, 40, 50, 255))
    draw.ellipse((14, 38, 30, 54), fill=(255, 255, 255, 255))
    draw.rectangle((27, 14, 31, 46), fill=(255, 255, 255, 255))
    draw.polygon([(31, 14), (48, 20), (48, 28), (31, 22)], fill=(255, 255, 255, 255))
    return image


def open_config():
    path = config_paths()[-1]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(
            '{\n  "navidrome": {"url": "http://localhost:4533", "user": "", "password": ""}\n}\n',
            encoding="utf-8",
        )
    os.startfile(str(path))


def main():
    state = {"label": "Nothing playing"}
    holder = {}

    def on_change(track):
        state["label"] = f"{track.artist} — {track.title}" if track else "Nothing playing"
        icon = holder.get("icon")
        if icon is not None:
            icon.title = state["label"][:120]
            icon.update_menu()

    service = Service(poll_smtc, on_change)
    service.start()

    def quit_app(icon, item):
        service.stop()
        icon.stop()

    def toggle_autostart(icon, item):
        set_autostart(not autostart_enabled())

    menu = pystray.Menu(
        pystray.MenuItem(lambda item: state["label"][:80], None, enabled=False),
        pystray.MenuItem("Start with Windows", toggle_autostart, checked=lambda item: autostart_enabled()),
        pystray.MenuItem("Settings (Navidrome)", lambda icon, item: open_config()),
        pystray.MenuItem("Quit", quit_app),
    )
    icon = pystray.Icon("LastMatch", tray_image(), "LastMatch now playing", menu)
    holder["icon"] = icon
    icon.run()


if __name__ == "__main__":
    main()
