"""Encode print PNG and vector SVG artifacts."""

import re
from io import BytesIO

import vtracer
from PIL import Image

DEFAULT_DPI = 300
TRACE_SIDE_PX = 1200

_PATH_RE = re.compile(r"<path\b[^>]*?/?>")


def encode_png(image: Image.Image, dpi: int = DEFAULT_DPI) -> bytes:
    """Encode an RGBA image as a PNG carrying 300 DPI resolution metadata."""
    buffer = BytesIO()
    image.save(buffer, format="PNG", dpi=(dpi, dpi))
    return buffer.getvalue()


def _limit_paths(svg: str, cap: int) -> tuple[str, int]:
    paths = _PATH_RE.findall(svg)
    if len(paths) <= cap:
        return svg, len(paths)
    first_path = svg.find("<path")
    return svg[:first_path] + "".join(paths[:cap]) + "</svg>\n", cap


def trace_to_svg(
    image: Image.Image,
    color_detail: int = 4,
    max_paths: int = 500,
) -> tuple[str, int]:
    """Trace the cutout into a layered SVG and return it with its path count."""
    if not 2 <= color_detail <= 8:
        raise ValueError("color_detail must be between 2 and 8")
    if not 1 <= max_paths <= 2000:
        raise ValueError("max_paths must be between 1 and 2000")

    trace_image = image.copy()
    trace_image.thumbnail((TRACE_SIDE_PX, TRACE_SIDE_PX), Image.Resampling.LANCZOS)
    buffer = BytesIO()
    trace_image.save(buffer, format="PNG")

    filter_speckle = 4
    precision = color_detail
    svg = ""
    for _ in range(8):
        svg = vtracer.convert_raw_image_to_svg(
            buffer.getvalue(),
            img_format="png",
            colormode="color",
            hierarchical="stacked",
            mode="spline",
            filter_speckle=filter_speckle,
            color_precision=precision,
            corner_threshold=60,
            path_precision=3,
        )
        path_count = svg.count("<path")
        if path_count <= max_paths:
            return svg, path_count
        filter_speckle *= 2
        precision = max(2, precision - 1)

    return _limit_paths(svg, max_paths)
