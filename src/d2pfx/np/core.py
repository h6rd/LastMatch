import hashlib
import io
import json
import os
import platform
import random
import shutil
import string
import subprocess
import sys
import threading
import traceback
import urllib.parse
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Optional

from PIL import Image, ImageDraw, ImageFont

from ..paths import app_dir, config_dir

WIDTH = 816
HEIGHT = 144
CONFIG_NAME = "lastmatch_np.json"


def log(*parts):
    if os.environ.get("LASTMATCH_DEBUG"):
        print("[lastmatch]", *parts, file=sys.stderr, flush=True)


DEFAULT_CONFIG = {
    "host": "127.0.0.1",
    "port": 8765,
    "poll_seconds": 2,
    "navidrome": {"url": "http://localhost:4533", "user": "", "password": "", "only_this_user": True},
}


@dataclass
class Track:
    title: str
    artist: str
    cover: Optional[Callable[[], Optional[bytes]]] = None
    key: str = ""

    def __post_init__(self):
        if not self.key:
            self.key = f"{self.artist}\x1f{self.title}"


def config_paths():
    return [app_dir() / CONFIG_NAME, config_dir() / CONFIG_NAME]


def load_config():
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    for path in config_paths():
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            for key, value in data.items():
                if isinstance(value, dict) and isinstance(config.get(key), dict):
                    config[key].update(value)
                else:
                    config[key] = value
    return config


def fetch(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return response.read()


class NavidromeSource:
    def __init__(self, settings):
        self.url = settings.get("url", "").rstrip("/")
        self.user = settings.get("user", "")
        self.password = settings.get("password", "")
        self.only_user = settings.get("only_this_user", True)

    @property
    def enabled(self):
        return bool(self.url and self.user and self.password)

    def api(self, method, **params):
        salt = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
        token = hashlib.md5((self.password + salt).encode()).hexdigest()
        query = {"u": self.user, "t": token, "s": salt, "v": "1.16.1", "c": "d2pfx", "f": "json"}
        query.update(params)
        return f"{self.url}/rest/{method}.view?" + urllib.parse.urlencode(query)

    def poll(self):
        data = json.loads(fetch(self.api("getNowPlaying")))
        entries = data.get("subsonic-response", {}).get("nowPlaying", {}).get("entry", [])
        if isinstance(entries, dict):
            entries = [entries]
        if self.only_user:
            entries = [entry for entry in entries if entry.get("username") == self.user]
        if not entries:
            return None
        entry = min(entries, key=lambda item: item.get("minutesAgo", 0))
        cover_id = entry.get("coverArt") or entry.get("id")
        return Track(
            entry.get("title", ""),
            entry.get("artist", ""),
            lambda: fetch(self.api("getCoverArt", id=cover_id, size=300)),
            key=f"nd\x1f{entry.get('id')}",
        )


class Fonts:
    def __init__(self):
        self.cache = {}
        self.match_cache = {}
        self.has_fc = shutil.which("fc-match") is not None
        self.windows = platform.system() == "Windows"

    def fc_match(self, bold, codepoint):
        key = (bold, codepoint)
        if key not in self.match_cache:
            pattern = "sans:bold" if bold else "sans"
            if codepoint:
                pattern += ":charset=%x" % codepoint
            result = (None, 0)
            try:
                output = subprocess.run(
                    ["fc-match", "-f", "%{file}\n%{index}", pattern], capture_output=True, text=True, timeout=5
                ).stdout.split("\n")
                if output and os.path.exists(output[0]):
                    result = (output[0], int(output[1]) if len(output) > 1 and output[1].isdigit() else 0)
            except Exception:
                pass
            self.match_cache[key] = result
        return self.match_cache[key]

    def windows_candidates(self, bold):
        folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        names = ["segoeuib.ttf", "arialbd.ttf"] if bold else ["segoeui.ttf", "arial.ttf"]
        names += ["msyhbd.ttc", "msyh.ttc", "YuGothB.ttc", "YuGothM.ttc", "malgunbd.ttf", "malgun.ttf", "seguisym.ttf", "seguiemj.ttf"]
        return [folder / name for name in names if (folder / name).exists()]

    @staticmethod
    def glyph_ok(font, char):
        try:
            return bytes(font.getmask(char)) != bytes(font.getmask("\uffff"))
        except Exception:
            return False

    def load(self, path, size, index=0):
        key = (str(path), index, size)
        if key not in self.cache:
            try:
                self.cache[key] = ImageFont.truetype(str(path), size, index=index)
            except Exception:
                self.cache[key] = ImageFont.load_default()
        return self.cache[key]

    def font_for(self, bold, size, char):
        codepoint = ord(char)
        if self.has_fc:
            path, index = self.fc_match(bold, codepoint if codepoint > 127 else 0)
            if path:
                return self.load(path, size, index)
        if self.windows:
            candidates = self.windows_candidates(bold)
            for path in candidates:
                font = self.load(path, size)
                if codepoint < 128 or self.glyph_ok(font, char):
                    return font
            if candidates:
                return self.load(candidates[0], size)
        for name in ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",):
            try:
                return self.load(name, size)
            except Exception:
                pass
        return ImageFont.load_default()


FONTS = Fonts()


def runs(text, bold, size):
    result = []
    for char in text:
        font = FONTS.font_for(bold, size, char)
        if result and result[-1][1] is font:
            result[-1][0] += char
        else:
            result.append([char, font])
    return result


def text_width(draw, text, bold, size):
    return sum(draw.textlength(chunk, font=font) for chunk, font in runs(text, bold, size))


def fit_text(draw, text, bold, size, max_width):
    if text_width(draw, text, bold, size) <= max_width:
        return text
    while text and text_width(draw, text + "…", bold, size) > max_width:
        text = text[:-1]
    return text + "…"


def draw_text(draw, x, baseline, text, bold, size, fill):
    for chunk, font in runs(text, bold, size):
        draw.text((x, baseline), chunk, font=font, fill=fill, anchor="ls")
        x += draw.textlength(chunk, font=font)


def blank_png():
    buffer = io.BytesIO()
    Image.new("RGBA", (2, 2), (0, 0, 0, 0)).save(buffer, "PNG")
    return buffer.getvalue()


def render(track):
    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    cover_data = None
    if track.cover:
        try:
            cover_data = track.cover()
        except Exception:
            cover_data = None
    if cover_data:
        try:
            cover = Image.open(io.BytesIO(cover_data)).convert("RGBA")
            side = min(cover.size)
            left = (cover.width - side) // 2
            top = (cover.height - side) // 2
            cover = cover.crop((left, top, left + side, top + side)).resize((HEIGHT, HEIGHT), Image.LANCZOS)
            mask = Image.new("L", (HEIGHT, HEIGHT), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, HEIGHT - 1, HEIGHT - 1), radius=16, fill=255)
            image.paste(cover, (0, 0), mask)
        except Exception:
            pass
    draw = ImageDraw.Draw(image)
    x = HEIGHT + 24
    max_width = WIDTH - x - 4
    draw_text(draw, x, 32, "NOW PLAYING", True, 30, (205, 212, 220, 255))
    title = fit_text(draw, track.title, True, 42, max_width)
    artist = fit_text(draw, track.artist, False, 32, max_width)
    draw_text(draw, x, 80, title, True, 42, (255, 255, 255, 255))
    draw_text(draw, x, 124, artist, False, 32, (154, 164, 174, 255))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


class Service:
    def __init__(self, media_poll, on_change=None):
        self.config = load_config()
        self.media_poll = media_poll
        self.on_change = on_change
        self.navidrome = NavidromeSource(self.config["navidrome"])
        self.lock = threading.Lock()
        self.png = blank_png()
        self.key = None
        self.stop_event = threading.Event()
        self.current = None

    def current_track(self):
        track = None
        if self.media_poll:
            try:
                track = self.media_poll()
            except Exception:
                log("media source failed:\n" + traceback.format_exc())
                track = None
        if track is None and self.navidrome.enabled:
            try:
                track = self.navidrome.poll()
            except Exception:
                log("navidrome failed:\n" + traceback.format_exc())
                track = None
        return track

    def poll_loop(self):
        interval = max(1, float(self.config["poll_seconds"]))
        while not self.stop_event.is_set():
            track = self.current_track()
            key = track.key if track else None
            if key != self.key:
                log("now playing:", f"{track.artist} - {track.title}" if track else "nothing")
                try:
                    png = render(track) if track else blank_png()
                except Exception:
                    log("render failed:\n" + traceback.format_exc())
                    png = blank_png()
                with self.lock:
                    self.png = png
                    self.key = key
                    self.current = track
                if self.on_change:
                    try:
                        self.on_change(track)
                    except Exception:
                        pass
            self.stop_event.wait(interval)

    def serve(self):
        service = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if not self.path.startswith("/np.png"):
                    self.send_response(404)
                    self.end_headers()
                    return
                with service.lock:
                    body = service.png
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.httpd = ThreadingHTTPServer((self.config["host"], int(self.config["port"])), Handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def start(self):
        self.serve()
        threading.Thread(target=self.poll_loop, daemon=True).start()

    def stop(self):
        self.stop_event.set()
        try:
            self.httpd.shutdown()
        except Exception:
            pass


def read_cover_url(url):
    if not url:
        return None
    if url.startswith("file://"):
        path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
        if platform.system() == "Windows" and path.startswith("/"):
            path = path[1:]
        return Path(path).read_bytes()
    if url.startswith(("http://", "https://")):
        return fetch(url)
    return None
