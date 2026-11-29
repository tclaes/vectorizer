"""Encode print PNG and vector SVG artifacts."""

import re
from io import BytesIO

import numpy as np
import vtracer
from PIL import Image, ImageFilter

DEFAULT_DPI = 300
DEFAULT_COLORS = 256
DEFAULT_MAX_PATHS = 10000
MAX_COLORS = 256
MAX_PATHS = 10000
TRACE_SIDE_PX = 2000
TRACE_SIDE_TEXTURED_PX = 1200
TEXTURED_COLOR_LIMIT = 50000
COLOR_PRECISION = 8
LAYER_DIFFERENCE = 1
FILTER_SPECKLE = 0
BACKGROUND_PATH_LIMIT = 64

_PATH_RE = re.compile(r"<path\b[^>]*?/?>")
_FILL_RE = re.compile(r'fill="(#[0-9a-fA-F]{6})"')


def encode_png(image: Image.Image, dpi: int = DEFAULT_DPI) -> bytes:
    """Encode an RGBA image as a PNG carrying 300 DPI resolution metadata."""
    buffer = BytesIO()
    image.save(buffer, format="PNG", dpi=(dpi, dpi))
    return buffer.getvalue()


def encode_cmyk_pdf(image: Image.Image, dpi: int = DEFAULT_DPI) -> bytes:
    """Encode a flattened DeviceCMYK PDF for print workflows."""
    white = Image.new("RGBA", image.size, (255, 255, 255, 255))
    flattened = Image.alpha_composite(white, image.convert("RGBA")).convert("RGB")
    buffer = BytesIO()
    flattened.convert("CMYK").save(buffer, format="PDF", resolution=dpi)
    return buffer.getvalue()


def _is_textured(image: Image.Image) -> bool:
    """Detect noisy artwork such as scans, where high-resolution tracing explodes."""
    return image.convert("RGB").getcolors(maxcolors=TEXTURED_COLOR_LIMIT) is None


def _prepare_trace_image(image: Image.Image) -> Image.Image:
    """Prepare the cutout for tracing with a clean, slightly inset silhouette."""
    pixels = np.asarray(image).copy()
    alpha = pixels[:, :, 3]
    opaque = alpha > 127
    if opaque.any():
        replacement = np.median(pixels[opaque][:, :3], axis=0).astype(np.uint8)
        pixels[alpha < 8, :3] = replacement
    result = Image.fromarray(pixels)
    # Polygon tracing rounds corners outwards; inset by one pixel so the
    # resulting paths stay inside the cutout silhouette instead of making a halo.
    inset = result.getchannel("A").filter(ImageFilter.MinFilter(3))
    result.putalpha(inset)
    return result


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
    max_paths: int = DEFAULT_MAX_PATHS,
) -> tuple[str, int]:
    """Trace the cutout into a layered SVG that follows the PNG closely."""
    if not 2 <= max_colors <= MAX_COLORS:
        raise ValueError(f"max_colors must be between 2 and {MAX_COLORS}")
    if not 1 <= max_paths <= MAX_PATHS:
        raise ValueError(f"max_paths must be between 1 and {MAX_PATHS}")

    background = _background_of(image)
    trace_image = _prepare_trace_image(image)
    side = TRACE_SIDE_TEXTURED_PX if _is_textured(image) else TRACE_SIDE_PX
    trace_image.thumbnail((side, side), Image.Resampling.LANCZOS)
    trace_image, palette = _quantize(trace_image, max_colors)

    buffer = BytesIO()
    trace_image.save(buffer, format="PNG")

    filter_speckle = FILTER_SPECKLE
    precision = COLOR_PRECISION
    for _ in range(8):
        svg = vtracer.convert_raw_image_to_svg(
            buffer.getvalue(),
            img_format="png",
            colormode="color",
            hierarchical="stacked",
            mode="polygon",
            filter_speckle=filter_speckle,
            color_precision=precision,
            layer_difference=LAYER_DIFFERENCE,
            corner_threshold=20,
            path_precision=2,
        )
        svg, path_count = _filter_paths(svg, background)
        svg = _snap_fills(svg, palette)
        if path_count <= max_paths:
            return svg, path_count
        filter_speckle *= 2
        precision = max(2, precision - 1)

    svg, path_count = _limit_paths(svg, max_paths)
    return _snap_fills(svg, palette), path_count
