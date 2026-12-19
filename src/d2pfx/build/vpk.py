import hashlib
import struct
import zlib
from pathlib import Path


def write_vpk(files, destination):
    tree = bytearray()
    data = bytearray()
    grouped = {}
    for path, content in sorted(files.items()):
        folder, _, name = path.rpartition("/")
        stem, dot, ext = name.rpartition(".")
        if not dot:
            stem, ext = name, ""
        grouped.setdefault(ext or " ", {}).setdefault(folder or " ", {})[stem] = content
    for ext, folders in grouped.items():
        tree += ext.encode() + b"\0"
        for folder, names in folders.items():
            tree += folder.encode() + b"\0"
            for stem, content in names.items():
                tree += stem.encode() + b"\0"
                tree += struct.pack("<IHHIIH", zlib.crc32(content) & 0xFFFFFFFF, 0, 0x7FFF, len(data), len(content), 0xFFFF)
                data += content
            tree += b"\0"
        tree += b"\0"
    tree += b"\0"
    header = struct.pack("<IIIIIII", 0x55AA1234, 2, len(tree), len(data), 0, 48, 0)
    tree_md5 = hashlib.md5(bytes(tree)).digest()
    archive_md5 = hashlib.md5(b"").digest()
    body = header + bytes(tree) + bytes(data)
    whole_md5 = hashlib.md5(body + tree_md5 + archive_md5).digest()
    Path(destination).write_bytes(body + tree_md5 + archive_md5 + whole_md5)
