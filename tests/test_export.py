"""Canvas fitting and artifact export tests."""

import xml.etree.ElementTree as ET
from io import BytesIO

import pytest
from PIL import Image, ImageDraw

from app.pipeline.canvas import fit_to_canvas
from app.pipeline.export import encode_png, trace_to_svg
from app.pipeline.validate import decode_upload


def test_default_canvas_is_thirty_cm_at_300_dpi(flat_art_png):
    canvas = fit_to_canvas(decode_upload(flat_art_png))
    assert canvas.size == (3543, 3543)
    assert canvas.getpixel((0, 0))[3] == 0
    assert canvas.getpixel((1771, 1771))[3] == 255


def test_canvas_size_follows_cm_to_pixels_conversion(flat_art_png):
    assert fit_to_canvas(decode_upload(flat_art_png), 10, 10).size == (1181, 1181)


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


def test_png_has_alpha_and_300_dpi_metadata(flat_art_png):
    png = encode_png(fit_to_canvas(decode_upload(flat_art_png), 5.08, 5.08))
    image = Image.open(BytesIO(png))
    assert image.mode == "RGBA"
    assert image.info["dpi"][0] == pytest.approx(300, abs=1)
    assert image.getpixel((0, 0))[3] == 0


def test_svg_contains_colored_paths_and_no_background(flat_art_png):
    svg, path_count = trace_to_svg(decode_upload(flat_art_png))
    root = ET.fromstring(svg)
    paths = [element for element in root.iter() if element.tag.endswith("path")]
    assert paths
    assert path_count == len(paths)
    assert any("#DC1E1E" in path.attrib.get("fill", "").upper() for path in paths)
    assert "<rect" not in svg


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
