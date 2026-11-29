"""Input validation tests."""

from io import BytesIO

import pytest
from PIL import Image

from app.pipeline.errors import InvalidUploadError
from app.pipeline.validate import decode_upload


def test_accepts_png(flat_art_png):
    image = decode_upload(flat_art_png)
    assert image.mode == "RGBA"
    assert image.size == (240, 180)


def test_accepts_jpeg(flat_art_jpeg):
    assert decode_upload(flat_art_jpeg).size == (240, 180)


def test_rejects_other_formats():
    buffer = BytesIO()
    Image.new("RGB", (10, 10), "red").save(buffer, format="GIF")
    with pytest.raises(InvalidUploadError) as exc:
        decode_upload(buffer.getvalue())
    assert exc.value.field == "file"
    assert "PNG and JPEG" in exc.value.message


def test_rejects_files_over_limit():
    with pytest.raises(InvalidUploadError) as exc:
        decode_upload(b"x" * (20 * 1024 * 1024 + 1))
    assert "20 MB" in exc.value.message


def test_rejects_images_over_dimension_limit():
    buffer = BytesIO()
    Image.new("RGB", (4001, 10), "white").save(buffer, format="PNG")
    with pytest.raises(InvalidUploadError) as exc:
        decode_upload(buffer.getvalue())
    assert "4000" in exc.value.message
