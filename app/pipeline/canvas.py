"""Fit cutout artwork onto a print canvas at 300 DPI."""

from PIL import Image

DEFAULT_DPI = 300
DEFAULT_WIDTH_IN = 12.0
DEFAULT_HEIGHT_IN = 12.0
MAX_CANVAS_PX = 12000


def fit_to_canvas(
    image: Image.Image,
    width_in: float = DEFAULT_WIDTH_IN,
    height_in: float = DEFAULT_HEIGHT_IN,
    dpi: int = DEFAULT_DPI,
) -> Image.Image:
    """Return a transparent canvas with the artwork scaled and centered."""
    target_width = round(width_in * dpi)
    target_height = round(height_in * dpi)
    if not 1 <= target_width <= MAX_CANVAS_PX or not 1 <= target_height <= MAX_CANVAS_PX:
        raise ValueError("Print size must be between 1 and 40 inches")

    scale = min(target_width / image.width, target_height / image.height)
    scaled_size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    resized = image.resize(scaled_size, Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (target_width, target_height), (0, 0, 0, 0))
    left = (target_width - scaled_size[0]) // 2
    top = (target_height - scaled_size[1]) // 2
    canvas.paste(resized, (left, top))
    return canvas
