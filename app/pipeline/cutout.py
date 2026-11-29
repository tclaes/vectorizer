"""Deterministic cutout for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image

MASK_SIDE_PX = 2000
FEATHER = 128


def _background_color(rgb_small: Image.Image) -> np.ndarray:
    """Estimate the background color from the border pixels."""
    pixels = np.asarray(rgb_small)
    border = np.concatenate(
        (pixels[0, :, :], pixels[-1, :, :], pixels[:, 0, :], pixels[:, -1, :])
    )
    return np.median(border, axis=0).astype(np.uint8)


def remove_flat_background(image: Image.Image, tolerance: int) -> Image.Image:
    """Return an RGBA copy with the background removed and clean, feathered edges."""
    if not 0 <= tolerance <= 128:
        raise ValueError("tolerance must be between 0 and 128")

    source = image.convert("RGBA")
    scale = min(1.0, MASK_SIDE_PX / max(source.size))
    small_size = (max(1, round(source.width * scale)), max(1, round(source.height * scale)))
    rgb_small = source.convert("RGB").resize(small_size, Image.Resampling.LANCZOS)

    background = _background_color(rgb_small).astype(np.float64)
    pixels = np.asarray(rgb_small, dtype=np.float64)
    distance = np.linalg.norm(pixels - background, axis=2)

    inner = float(tolerance)
    outer = inner + FEATHER
    alpha_small = np.clip((distance - inner) / (outer - inner), 0.0, 1.0)
    alpha_image = Image.fromarray((alpha_small * 255).astype(np.uint8))
    alpha = (
        np.asarray(alpha_image.resize(source.size, Image.Resampling.BILINEAR)).astype(np.float64)
        / 255
    )

    source_array = np.asarray(source).astype(np.float64)
    alpha = np.minimum(alpha, source_array[:, :, 3] / 255)
    factor = alpha[:, :, None]
    rgb = source_array[:, :, :3]
    decontaminated = np.clip(
        (rgb - (1 - factor) * background) / np.maximum(factor, 1e-6), 0, 255
    )

    result = np.empty_like(source_array)
    result[:, :, :3] = np.where(factor > 0, decontaminated, rgb)
    result[:, :, 3] = alpha * 255
    return Image.fromarray(np.clip(result, 0, 255).astype(np.uint8))
