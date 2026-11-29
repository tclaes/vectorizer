"""Deterministic cutout for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image, ImageDraw

MASK_SIDE_PX = 800


def _background_color(rgb_small: Image.Image) -> np.ndarray:
    """Estimate the background color from the border pixels."""
    pixels = np.asarray(rgb_small)
    height, width = pixels.shape[:2]
    border = np.concatenate(
        (pixels[0, :, :], pixels[-1, :, :], pixels[:, 0, :], pixels[:, -1, :])
    )
    return np.median(border, axis=0).astype(np.uint8)


def _contiguous_background(rgb_small: Image.Image, tolerance: int) -> np.ndarray:
    """Mark background-like pixels connected to the image border."""
    background = _background_color(rgb_small).astype(np.int32)
    pixels = np.asarray(rgb_small, dtype=np.int32)
    distance = np.sqrt(((pixels - background) ** 2).sum(axis=2))
    candidates = distance <= tolerance
    height, width = candidates.shape

    base = Image.fromarray(np.where(candidates, 0, 255).astype(np.uint8))
    marker = base.copy()
    seeds = {
        (0, 0),
        (width - 1, 0),
        (0, height - 1),
        (width - 1, height - 1),
        (width // 2, 0),
        (width // 2, height - 1),
        (0, height // 2),
        (width - 1, height // 2),
    }
    for seed in seeds:
        if base.getpixel(seed) == 0:
            ImageDraw.floodfill(marker, seed, 128, thresh=0)
    return np.asarray(marker) == 128


def remove_flat_background(image: Image.Image, tolerance: int) -> Image.Image:
    """Return an RGBA copy with the contiguous near-uniform background removed."""
    if not 0 <= tolerance <= 128:
        raise ValueError("tolerance must be between 0 and 128")

    source = image.convert("RGBA")
    scale = min(1.0, MASK_SIDE_PX / max(source.size))
    small_size = (max(1, round(source.width * scale)), max(1, round(source.height * scale)))
    rgb_small = source.convert("RGB").resize(small_size, Image.Resampling.LANCZOS)

    mask_small = _contiguous_background(rgb_small, tolerance)
    mask_image = Image.fromarray((mask_small * 255).astype(np.uint8))
    mask = np.asarray(mask_image.resize(source.size, Image.Resampling.NEAREST)) > 127

    result = np.asarray(source).copy()
    result[mask, 3] = 0
    return Image.fromarray(result)
