"""Shared image fixtures for the test suite."""

from io import BytesIO

import pytest
from PIL import Image, ImageDraw


def _encode(image: Image.Image, image_format: str) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format=image_format)
    return buffer.getvalue()


def make_flat_art(background=(255, 255, 255), image_format="PNG") -> bytes:
    image = Image.new("RGB", (240, 180), background)
    draw = ImageDraw.Draw(image)
    draw.ellipse((60, 40, 180, 140), fill=(220, 30, 30))
    draw.rectangle((100, 80, 140, 120), fill=(30, 90, 220))
    return _encode(image, image_format)


@pytest.fixture
def flat_art_png() -> bytes:
    return make_flat_art()


@pytest.fixture
def flat_art_jpeg() -> bytes:
    return make_flat_art(image_format="JPEG")
