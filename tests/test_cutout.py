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


def test_antialiased_edge_is_feathered_instead_of_leaving_a_halo():
    supersampled = Image.new("RGB", (800, 800), (255, 255, 255))
    ImageDraw.Draw(supersampled).ellipse((80, 80, 720, 720), fill=(180, 52, 43))
    image = supersampled.resize((200, 200), Image.Resampling.LANCZOS)

    result = remove_flat_background(image, tolerance=32)
    alpha = np.asarray(result)[:, :, 3]
    rgb = np.asarray(result)[:, :, :3].astype(np.float64)
    distance = np.linalg.norm(rgb - 255, axis=2)
    opaque_halo = (alpha == 255) & (distance > 32) & (distance < 160)

    assert not opaque_halo.any()
    assert ((alpha > 0) & (alpha < 255)).any()
    assert alpha[100, 100] == 255


def test_gray_anti_alias_edges_are_reconstructed_without_a_line():
    image = Image.new("RGB", (200, 200), (0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((40, 40, 160, 160), fill=(255, 255, 255))
    draw.rectangle((38, 38, 162, 162), outline=(128, 128, 128), width=2)

    result = remove_flat_background(image, tolerance=32)
    rgb = np.asarray(result)[:, :, :3].astype(np.float64)
    alpha = np.asarray(result)[:, :, 3]
    edge = (alpha > 0) & (alpha < 255)

    assert edge.any()
    assert np.all(rgb[edge] >= 250)
    assert not ((alpha > 0) & (rgb.mean(axis=2) < 200)).any()
    assert alpha[100, 100] == 255


def test_solid_artwork_colors_are_never_changed():
    supersampled = Image.new("RGB", (400, 400), (0, 0, 0))
    ImageDraw.Draw(supersampled).ellipse((40, 40, 360, 360), fill=(36, 156, 215))
    source = supersampled.resize((200, 200), Image.Resampling.LANCZOS)

    result = remove_flat_background(source, tolerance=32)

    source_rgb = np.asarray(source)
    result_rgb = np.asarray(result)[:, :, :3]
    solid = np.asarray(result)[:, :, 3] == 255
    assert solid.any()
    assert np.array_equal(result_rgb[solid], source_rgb[solid])
    assert not np.array_equal(result_rgb, source_rgb)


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
