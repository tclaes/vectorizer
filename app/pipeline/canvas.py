"""Fit cutout artwork onto a print canvas at 300 DPI."""

from PIL import Image

DEFAULT_DPI = 300
DEFAULT_WIDTH_CM = 30.0
DEFAULT_HEIGHT_CM = 30.0
MAX_CANVAS_CM = 100.0
CM_PER_INCH = 2.54


def fit_to_canvas(
    image: Image.Image,
    width_cm: float = DEFAULT_WIDTH_CM,
    height_cm: float = DEFAULT_HEIGHT_CM,
    dpi: int = DEFAULT_DPI,
) -> Image.Image:
    """Return a transparent canvas with the artwork scaled and centered."""
    if not 1 <= width_cm <= MAX_CANVAS_CM or not 1 <= height_cm <= MAX_CANVAS_CM:
        raise ValueError("Print size must be between 1 and 100 cm")
    target_width = round(width_cm * dpi / CM_PER_INCH)
    target_height = round(height_cm * dpi / CM_PER_INCH)

    scale = min(target_width / image.width, target_height / image.height)
    scaled_size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
    resized = image.resize(scaled_size, Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (target_width, target_height), (0, 0, 0, 0))
    left = (target_width - scaled_size[0]) // 2
    top = (target_height - scaled_size[1]) // 2
    canvas.paste(resized, (left, top))
    return canvas
