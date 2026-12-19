import io

from PIL import Image

from d2pfx.np.core import HEIGHT, WIDTH, Track, blank_png, render


def test_render_size():
    track = Track("тест", "Bones 東京")
    image = Image.open(io.BytesIO(render(track)))
    assert image.size == (WIDTH, HEIGHT)


def test_blank_is_tiny():
    assert Image.open(io.BytesIO(blank_png())).size == (2, 2)


def test_track_key_changes_with_title():
    assert Track("a", "b").key != Track("a2", "b").key
