"""Flat-art cutout tests."""

from io import BytesIO

import numpy as np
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


def test_anti_aliased_edges_are_never_made_semi_transparent():
    supersampled = Image.new("RGB", (800, 800), (255, 255, 255))
    ImageDraw.Draw(supersampled).ellipse((80, 80, 720, 720), fill=(180, 52, 43))
    image = supersampled.resize((200, 200), Image.Resampling.LANCZOS)

    result = remove_flat_background(image, tolerance=32)
    alpha = np.asarray(result)[:, :, 3]

    assert not ((alpha > 0) & (alpha < 255)).any()
    assert alpha[0, 0] == 0
    assert alpha[100, 100] == 255


def test_gray_anti_aliased_edge_is_unblended_to_white():
    image = Image.new("RGB", (200, 200), (0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 40, 160, 160), fill=(255, 255, 255))
    draw.rectangle((38, 38, 162, 162), outline=(128, 128, 128), width=2)

    result = remove_flat_background(image, tolerance=32)
    result_rgb = np.asarray(result)[:, :, :3]
    alpha = np.asarray(result)[:, :, 3]

    assert alpha[38, 100] == 255
    assert np.all(result_rgb[38, 98:102] == 255)
    assert not ((alpha > 0) & (alpha < 255)).any()


def test_solid_artwork_colors_are_never_changed():
    supersampled = Image.new("RGB", (400, 400), (0, 0, 0))
    ImageDraw.Draw(supersampled).ellipse((40, 40, 360, 360), fill=(36, 156, 215))
    source = supersampled.resize((200, 200), Image.Resampling.LANCZOS)

    result = remove_flat_background(source, tolerance=32)

    source_rgb = np.asarray(source)
    result_rgb = np.asarray(result)[:, :, :3]
    alpha = np.asarray(result)[:, :, 3]
    interior = np.zeros(alpha.shape, dtype=bool)
    interior[95:105, 95:105] = True

    assert np.all(alpha[interior] == 255)
    assert np.array_equal(result_rgb[interior], source_rgb[interior])
    assert (alpha == 0).any()


def test_enclosed_white_is_kept_in_textured_drawing():
    rng = np.random.default_rng(11)
    image = Image.new("RGB", (340, 340), (255, 255, 255))
    textured = Image.fromarray(rng.integers(30, 240, (260, 260, 3), dtype=np.uint8))
    image.paste(textured, (40, 40))
    ImageDraw.Draw(image).ellipse((140, 140, 200, 200), fill=(255, 255, 255))

    result = remove_flat_background(image, tolerance=32)
    alpha = np.asarray(result)[:, :, 3]

    assert alpha[0, 0] == 0
    assert alpha[170, 170] == 255


def test_dark_gradient_on_black_stays_opaque():
    """Artwork gradients must not be mistaken for anti-aliasing against black."""
    image = Image.new("RGB", (100, 100), (0, 0, 0))
    for x in range(20, 80):
        value = 60 + x
        for y in range(20, 80):
            image.putpixel((x, y), (value, 30, 30))

    result = remove_flat_background(image, tolerance=32)
    alpha = np.asarray(result)[:, :, 3]
    inner = alpha[30:70, 30:70]

    assert np.all(inner == 255)
    assert np.array_equal(np.asarray(result)[30:70, 30:70, :3], np.asarray(image)[30:70, 30:70])


def test_only_the_background_color_is_removed_from_small_details():
    image = Image.new("RGB", (200, 200), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 180, 180), fill=(220, 30, 30))
    draw.rectangle((40, 40, 44, 44), fill=(12, 12, 12))
    draw.rectangle((60, 60, 64, 64), fill=(20, 18, 19))
    draw.rectangle((100, 100, 170, 104), fill=(10, 10, 10))

    result = remove_flat_background(image, tolerance=32)
    alpha = np.asarray(result)[:, :, 3]

    assert alpha[42, 42] == 255
    assert alpha[62, 62] == 255
    assert alpha[120, 102] == 255


def test_existing_transparency_is_preserved():
    image = Image.new("RGBA", (100, 100), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 80, 80), fill=(220, 30, 30, 255))
    draw.rectangle((40, 40, 60, 60), fill=(0, 0, 255, 0))
    result = remove_flat_background(image, tolerance=32)
    assert result.getpixel((50, 50))[3] == 0
    assert result.getpixel((30, 30))[3] == 255
