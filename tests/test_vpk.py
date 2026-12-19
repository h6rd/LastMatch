import pytest

from d2pfx.build.vpk import write_vpk

vpk = pytest.importorskip("vpk")


def test_roundtrip(tmp_path):
    files = {
        "panorama/layout/a.vxml_c": b"hello",
        "panorama/styles/b.vcss_c": b"css" * 100,
        "dota2pornfx/d2pfx_bg.webm": b"x" * 5000,
    }
    target = tmp_path / "pak01_dir.vpk"
    write_vpk(files, target)
    package = vpk.open(str(target))
    assert sorted(package) == sorted(files)
    for name, content in files.items():
        assert package.get_file(name).read() == content
