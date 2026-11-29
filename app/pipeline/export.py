"""Encode print PNG and vector SVG artifacts."""

import re
from io import BytesIO

import numpy as np
import vtracer
from PIL import Image

DEFAULT_DPI = 300
DEFAULT_COLORS = 16
TRACE_SIDE_PX = 1200
BACKGROUND_PATH_LIMIT = 64

_PATH_RE = re.compile(r"<path\b[^>]*?/?>")
_FILL_RE = re.compile(r'fill="(#[0-9a-fA-F]{6})"')


def encode_png(image: Image.Image, dpi: int = DEFAULT_DPI) -> bytes:
    """Encode an RGBA image as a PNG carrying 300 DPI resolution metadata."""
    buffer = BytesIO()
    image.save(buffer, format="PNG", dpi=(dpi, dpi))
    return buffer.getvalue()


def _prepare_trace_image(image: Image.Image) -> Image.Image:
    """Remove background color from fully transparent pixels before quantization."""
    pixels = np.asarray(image).copy()
    alpha = pixels[:, :, 3]
    opaque = alpha > 127
    if opaque.any():
        replacement = np.median(pixels[opaque][:, :3], axis=0).astype(np.uint8)
        pixels[alpha < 8, :3] = replacement
    return Image.fromarray(pixels)


def _quantize(image: Image.Image, max_colors: int) -> tuple[Image.Image, np.ndarray]:
    """Limit the RGB palette while preserving alpha, and return that palette."""
    rgb = image.convert("RGB").quantize(
        colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    reduced = rgb.convert("RGB")
    palette = np.unique(np.asarray(reduced).reshape(-1, 3), axis=0).astype(np.float64)
    red, green, blue = reduced.split()
    return Image.merge("RGBA", (red, green, blue, image.getchannel("A"))), palette


def _snap_fills(svg: str, palette: np.ndarray) -> str:
    """Snap traced fill colors to the quantized palette so the SVG stays capped."""
    def replace(match: re.Match[str]) -> str:
        color = match.group(1)
        rgb = np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], dtype=np.float64)
        nearest = palette[np.argmin(((palette - rgb) ** 2).sum(axis=1))].astype(int)
        return f'fill="#{nearest[0]:02X}{nearest[1]:02X}{nearest[2]:02X}"'

    return _FILL_RE.sub(replace, svg)


def _background_of(image: Image.Image) -> np.ndarray:
    pixels = np.asarray(image.convert("RGB"))
    border = np.concatenate(
        (pixels[0, :, :], pixels[-1, :, :], pixels[:, 0, :], pixels[:, -1, :])
    )
    return np.median(border, axis=0).astype(np.float64)


def _filter_paths(svg: str, background: np.ndarray) -> tuple[str, int]:
    """Drop paths whose fill color belongs to the removed background."""
    kept = []
    for path in _PATH_RE.findall(svg):
        fill = _FILL_RE.search(path)
        if fill:
            color = fill.group(1)
            rgb = np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)], dtype=np.float64)
            if np.linalg.norm(rgb - background) <= BACKGROUND_PATH_LIMIT:
                continue
        kept.append(path)
    first_path = svg.find("<path")
    header = svg[:first_path] if first_path >= 0 else svg[: svg.find("</svg>")]
    return header + "".join(kept) + "</svg>\n", len(kept)


def _limit_paths(svg: str, cap: int) -> tuple[str, int]:
    paths = _PATH_RE.findall(svg)
    if len(paths) <= cap:
        return svg, len(paths)
    first_path = svg.find("<path")
    return svg[:first_path] + "".join(paths[:cap]) + "</svg>\n", cap


def trace_to_svg(
    image: Image.Image,
    max_colors: int = DEFAULT_COLORS,
    max_paths: int = 500,
) -> tuple[str, int]:
    """Trace the cutout into a layered SVG with a capped color palette."""
    if not 2 <= max_colors <= 64:
        raise ValueError("max_colors must be between 2 and 64")
    if not 1 <= max_paths <= 2000:
        raise ValueError("max_paths must be between 1 and 2000")

    background = _background_of(image)
    trace_image = _prepare_trace_image(image)
    trace_image.thumbnail((TRACE_SIDE_PX, TRACE_SIDE_PX), Image.Resampling.LANCZOS)
    trace_image, palette = _quantize(trace_image, max_colors)

    buffer = BytesIO()
    trace_image.save(buffer, format="PNG")

    filter_speckle = 4
    precision = 6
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
        svg, path_count = _filter_paths(svg, background)
        svg = _snap_fills(svg, palette)
        if path_count <= max_paths:
            return svg, path_count
        filter_speckle *= 2
        precision = max(2, precision - 1)

    svg, path_count = _limit_paths(svg, max_paths)
    return _snap_fills(svg, palette), path_count
