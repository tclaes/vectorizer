"""Canvas fitting and artifact export tests."""

import re
import xml.etree.ElementTree as ET
from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageDraw

from app.pipeline.canvas import fit_to_canvas, fit_to_pixels
from app.pipeline.cutout import remove_flat_background
from app.pipeline.export import encode_cmyk_pdf, encode_png, trace_to_svg
from app.pipeline.validate import decode_upload


def test_default_canvas_is_thirty_cm_at_300_dpi(flat_art_png):
    canvas = fit_to_canvas(decode_upload(flat_art_png))
    assert canvas.size == (3543, 3543)
    assert canvas.getpixel((0, 0))[3] == 0
    assert canvas.getpixel((1771, 1771))[3] == 255


def test_canvas_size_follows_cm_to_pixels_conversion(flat_art_png):
    assert fit_to_canvas(decode_upload(flat_art_png), 10, 10).size == (1181, 1181)


def test_source_size_keeps_the_original_pixels():
    image = Image.new("RGBA", (640, 480), (0, 0, 0, 0))
    ImageDraw.Draw(image).rectangle((100, 100, 540, 380), fill=(220, 30, 30, 255))

    result = fit_to_pixels(image, image.size)

    assert result.size == (640, 480)
    assert np.array_equal(np.asarray(result), np.asarray(image))


def test_non_square_size_is_applied(flat_art_png):
    assert fit_to_canvas(decode_upload(flat_art_png), 5.08, 2.54).size == (600, 300)


def test_nonsquare_artwork_is_centered_on_square_canvas():
    image = Image.new("RGBA", (200, 100), (0, 0, 0, 0))
    ImageDraw.Draw(image).rectangle((0, 0, 199, 99), fill=(220, 30, 30, 255))
    canvas = fit_to_canvas(image, 5.08, 5.08)
    assert canvas.size == (600, 600)
    assert canvas.getpixel((300, 225))[3] == 255
    assert canvas.getpixel((300, 149))[3] == 0
    assert canvas.getpixel((300, 450))[3] == 0


def test_canvas_resize_does_not_bleed_transparent_black_into_edges():
    image = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(image).ellipse((20, 20, 180, 180), fill=(180, 52, 43, 255))

    canvas = fit_to_canvas(image, 5.08, 5.08)
    pixels = np.asarray(canvas)
    alpha = pixels[:, :, 3]
    luminance = pixels[:, :, :3].mean(axis=2)
    visible_dark = (alpha > 64) & (luminance < 60)

    assert not visible_dark.any()
    assert ((alpha > 0) & (alpha < 255)).any()


def test_png_has_alpha_and_300_dpi_metadata(flat_art_png):
    png = encode_png(fit_to_canvas(decode_upload(flat_art_png), 5.08, 5.08))
    image = Image.open(BytesIO(png))
    assert image.mode == "RGBA"
    assert image.info["dpi"][0] == pytest.approx(300, abs=1)
    assert image.getpixel((0, 0))[3] == 0


def test_pdf_is_cmyk(flat_art_png):
    pdf = encode_cmyk_pdf(fit_to_canvas(decode_upload(flat_art_png), 5.08, 5.08))
    assert pdf.startswith(b"%PDF")
    assert b"/DeviceCMYK" in pdf


def test_svg_contains_colored_paths_and_no_background(flat_art_png):
    svg, path_count = trace_to_svg(decode_upload(flat_art_png))
    root = ET.fromstring(svg)
    paths = [element for element in root.iter() if element.tag.endswith("path")]
    assert paths
    assert path_count == len(paths)
    assert any("#DC1E1E" in path.attrib.get("fill", "").upper() for path in paths)
    assert "<rect" not in svg


def test_svg_uses_at_most_sixteen_colors():
    image = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    palette = [(20 + i * 7, 40 + i * 5, 60 + i * 4, 255) for i in range(32)]
    for index, color in enumerate(palette):
        x = (index % 8) * 48
        y = (index // 8) * 100
        draw.ellipse((x, y, x + 40, y + 40), fill=color)
    svg, _ = trace_to_svg(image, max_colors=16)
    fills = set(re.findall(r'fill="(#[0-9a-fA-F]{6})"', svg))
    assert 1 < len(fills) <= 16


def test_svg_fills_are_snapped_to_the_sixteen_color_palette():
    image = Image.new("RGBA", (300, 300), (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)
    for index in range(64):
        color = (index * 4, 255 - index * 3, (index * 7) % 256, 255)
        x = (index % 8) * 36
        y = (index // 8) * 36
        draw.rectangle((x, y, x + 34, y + 34), fill=color)
    svg, _ = trace_to_svg(image, max_colors=16)
    fills = set(re.findall(r'fill="(#[0-9a-fA-F]{6})"', svg))
    assert 1 < len(fills) <= 16


def test_default_svg_keeps_the_full_source_palette():
    image = Image.new("RGBA", (300, 300), (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)
    for index in range(64):
        color = (index * 4, 255 - index * 3, (index * 7) % 256, 255)
        x = (index % 8) * 36
        y = (index // 8) * 36
        draw.rectangle((x, y, x + 34, y + 34), fill=color)

    svg, _ = trace_to_svg(image)
    fills = set(re.findall(r'fill="(#[0-9a-fA-F]{6})"', svg))

    assert len(fills) > 16
    assert len(fills) <= 256


def test_background_colored_paths_are_not_traced():
    image = Image.new("RGB", (200, 200), (0, 0, 0))
    ImageDraw.Draw(image).ellipse((50, 50, 150, 150), fill=(220, 30, 30))
    cutout = remove_flat_background(image, tolerance=32)
    svg, _ = trace_to_svg(cutout)
    fills = re.findall(r'fill="(#[0-9a-fA-F]{6})"', svg)
    assert fills
    assert not any(fill.lower() == "#000000" for fill in fills)


def test_svg_silhouette_matches_the_cutout_without_a_halo():
    cairosvg = pytest.importorskip("cairosvg")
    image = Image.new("RGB", (200, 200), (0, 0, 0))
    ImageDraw.Draw(image).ellipse((30, 30, 170, 170), fill=(220, 30, 30))
    cutout = remove_flat_background(image, tolerance=32)

    svg, _ = trace_to_svg(cutout)
    raster = cairosvg.svg2png(bytestring=svg.encode(), output_width=200, output_height=200)
    traced = np.asarray(Image.open(BytesIO(raster)).convert("RGBA"))
    expected = np.asarray(cutout)

    halo = (traced[:, :, 3] > 10) & (expected[:, :, 3] < 10)
    missing = (expected[:, :, 3] > 10) & (traced[:, :, 3] < 10)
    visible = expected[:, :, 3] > 10
    assert halo.sum() < 0.005 * visible.sum()
    assert missing.sum() < 0.03 * visible.sum()


def test_textured_artwork_traces_within_the_path_cap():
    rng = np.random.default_rng(7)
    image = Image.fromarray(rng.integers(0, 256, (300, 300, 3), dtype=np.uint8)).convert("RGBA")

    svg, path_count = trace_to_svg(image, max_colors=32)

    assert path_count <= 10000
    assert ET.fromstring(svg) is not None


def test_path_cap_is_enforced():
    image = Image.new("RGBA", (200, 200), (255, 255, 255, 255))
    draw = ImageDraw.Draw(image)
    for row in range(10):
        for column in range(10):
            color = (220, 30, 30, 255) if (row + column) % 2 else (30, 90, 220, 255)
            draw.rectangle(
                (column * 20, row * 20, column * 20 + 19, row * 20 + 19), fill=color
            )
    _, path_count = trace_to_svg(image, max_paths=5)
    assert path_count <= 5
