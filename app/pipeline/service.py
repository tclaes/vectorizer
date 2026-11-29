"""Orchestrate the image pipeline into print-ready artifacts."""

from dataclasses import dataclass

from PIL import Image

from app.pipeline.canvas import DEFAULT_HEIGHT_CM, DEFAULT_WIDTH_CM, fit_to_canvas
from app.pipeline.cutout import remove_flat_background
from app.pipeline.export import DEFAULT_COLORS, DEFAULT_MAX_PATHS, encode_png, trace_to_svg


@dataclass(frozen=True)
class ProcessOptions:
    tolerance: int = 32
    width_cm: float = DEFAULT_WIDTH_CM
    height_cm: float = DEFAULT_HEIGHT_CM
    max_colors: int = DEFAULT_COLORS
    max_paths: int = DEFAULT_MAX_PATHS


@dataclass(frozen=True)
class ProcessResult:
    png: bytes
    svg: str
    width_px: int
    height_px: int
    path_count: int


def process_image(image: Image.Image, options: ProcessOptions) -> ProcessResult:
    """Produce a transparent 300 DPI PNG and a layered color SVG."""
    cutout = remove_flat_background(image, options.tolerance)
    canvas = fit_to_canvas(cutout, options.width_cm, options.height_cm)
    svg, path_count = trace_to_svg(cutout, options.max_colors, options.max_paths)
    return ProcessResult(
        png=encode_png(canvas),
        svg=svg,
        width_px=canvas.width,
        height_px=canvas.height,
        path_count=path_count,
    )
