"""Fit cutout artwork onto a print canvas at 300 DPI."""

import numpy as np
from PIL import Image

DEFAULT_DPI = 300
DEFAULT_WIDTH_CM = 30.0
DEFAULT_HEIGHT_CM = 30.0
MAX_CANVAS_CM = 100.0
CM_PER_INCH = 2.54


def _resize_rgba(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Resize with premultiplied alpha so transparent black cannot bleed into edges."""
    pixels = np.asarray(image).astype(np.float64)
    premultiplied = pixels.copy()
    premultiplied[:, :, :3] *= pixels[:, :, 3:4] / 255
    resized = Image.fromarray(np.clip(np.rint(premultiplied), 0, 255).astype(np.uint8)).resize(
        size, Image.Resampling.BILINEAR
    )
    output = np.asarray(resized).astype(np.float64)
    alpha = output[:, :, 3:4]
    output[:, :, :3] = np.where(
        alpha > 0, output[:, :, :3] * 255 / np.maximum(alpha, 1), 0
    )
    return Image.fromarray(np.clip(output, 0, 255).astype(np.uint8))


def fit_to_pixels(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Return the artwork at the source pixel size without scaling it."""
    if image.size == size:
        return image.copy()
    resized = _resize_rgba(image, size)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(resized, (0, 0))
    return canvas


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
    resized = _resize_rgba(image, scaled_size)

    canvas = Image.new("RGBA", (target_width, target_height), (0, 0, 0, 0))
    left = (target_width - scaled_size[0]) // 2
    top = (target_height - scaled_size[1]) // 2
    canvas.paste(resized, (left, top))
    return canvas
