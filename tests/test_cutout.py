"""Flat-art cutout tests."""

from io import BytesIO

from PIL import Image, ImageDraw

from app.pipeline.cutout import remove_flat_background
from app.pipeline.validate import decode_upload


def test_white_background_becomes_transparent(flat_art_png):
    result = remove_flat_background(decode_upload(flat_art_png), tolerance=32)
    assert result.mode == "RGBA"
    assert result.getpixel((0, 0))[3] == 0
    assert result.getpixel((120, 90))[3] == 255


def test_colored_uniform_background_becomes_transparent():
    image = Image.new("RGB", (100, 100), (0, 255, 0))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    result = remove_flat_background(decode_upload(buffer.getvalue()), tolerance=32)
    assert result.getpixel((0, 0))[3] == 0


def test_enclosed_background_pockets_are_removed():
    image = Image.new("RGB", (200, 200), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.ellipse((30, 30, 170, 170), fill=(220, 30, 30))
    draw.ellipse((80, 80, 120, 120), fill=(255, 255, 255))
    result = remove_flat_background(image, tolerance=32)
    assert result.getpixel((100, 100))[3] == 0
    assert result.getpixel((50, 100))[3] == 255


def test_existing_transparency_is_preserved():
    image = Image.new("RGBA", (100, 100), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 80, 80), fill=(220, 30, 30, 255))
    draw.rectangle((40, 40, 60, 60), fill=(0, 0, 255, 0))
    result = remove_flat_background(image, tolerance=32)
    assert result.getpixel((50, 50))[3] == 0
    assert result.getpixel((30, 30))[3] == 255
