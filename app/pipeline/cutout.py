"""Deterministic cutout for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image

MASK_SIDE_PX = 800


def _background_color(rgb_small: Image.Image) -> np.ndarray:
    """Estimate the background color from the border pixels."""
    pixels = np.asarray(rgb_small)
    border = np.concatenate(
        (pixels[0, :, :], pixels[-1, :, :], pixels[:, 0, :], pixels[:, -1, :])
    )
    return np.median(border, axis=0).astype(np.uint8)


def _background_mask(rgb_small: Image.Image, tolerance: int) -> np.ndarray:
    """Mark every pixel close to the border background color, including enclosed pockets."""
    background = _background_color(rgb_small).astype(np.int32)
    pixels = np.asarray(rgb_small, dtype=np.int32)
    distance = np.sqrt(((pixels - background) ** 2).sum(axis=2))
    return distance <= tolerance


def remove_flat_background(image: Image.Image, tolerance: int) -> Image.Image:
    """Return an RGBA copy with all near-uniform background pixels removed."""
    if not 0 <= tolerance <= 128:
        raise ValueError("tolerance must be between 0 and 128")

    source = image.convert("RGBA")
    scale = min(1.0, MASK_SIDE_PX / max(source.size))
    small_size = (max(1, round(source.width * scale)), max(1, round(source.height * scale)))
    rgb_small = source.convert("RGB").resize(small_size, Image.Resampling.LANCZOS)

    mask_small = _background_mask(rgb_small, tolerance)
    mask_image = Image.fromarray((mask_small * 255).astype(np.uint8))
    mask = np.asarray(mask_image.resize(source.size, Image.Resampling.NEAREST)) > 127

    result = np.asarray(source).copy()
    result[mask, 3] = 0
    return Image.fromarray(result)
