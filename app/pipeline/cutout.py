"""Deterministic cutout for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image, ImageDraw

MASK_SIDE_PX = 2000
FEATHER = 128
RELAXED_MULTIPLIER = 2
RELAXED_BONUS = 16
RELAXED_CAP = 160
DARK_MAX_CHANNEL = 48
DARK_MAX_SPREAD = 24
DARK_SPECKLE_MAX_PX = 256


def _background_color(rgb_small: Image.Image) -> np.ndarray:
    """Estimate the background color from the border pixels."""
    pixels = np.asarray(rgb_small)
    border = np.concatenate(
        (pixels[0, :, :], pixels[-1, :, :], pixels[:, 0, :], pixels[:, -1, :])
    )
    return np.median(border, axis=0).astype(np.uint8)


def _border_connected(rgb_small: Image.Image, distance: np.ndarray, limit: float) -> np.ndarray:
    """Mark relaxed-background pixels that are connected to the image border."""
    height, width = distance.shape
    candidates = distance <= limit
    labels = Image.fromarray(np.where(candidates, 0, 255).astype(np.uint8))
    marked = labels.copy()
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
        if labels.getpixel(seed) == 0:
            ImageDraw.floodfill(marked, seed, 128, thresh=0)
    return np.asarray(marked) == 128


def _small_dark_speckles(pixels: np.ndarray) -> np.ndarray:
    """Mark tiny neutral dark specks while preserving deliberate dark artwork."""
    channel_max = pixels.max(axis=2)
    channel_min = pixels.min(axis=2)
    candidates = (channel_max <= DARK_MAX_CHANNEL) & (
        channel_max - channel_min <= DARK_MAX_SPREAD
    )
    if not candidates.any():
        return candidates

    labels = Image.fromarray(np.where(candidates, 0, 255).astype(np.uint8)).copy()
    marker = 0
    for y, x in np.argwhere(candidates):
        if labels.getpixel((x, y)) != 0:
            continue
        marker += 1
        if marker > 254:
            break
        ImageDraw.floodfill(labels, (x, y), marker, thresh=0)

    labelled = np.asarray(labels)
    values, counts = np.unique(labelled[candidates], return_counts=True)
    result = np.zeros_like(candidates)
    for value, count in zip(values, counts, strict=True):
        if 0 < value <= 254 and count <= DARK_SPECKLE_MAX_PX:
            result |= labelled == value
    return result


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

    background_mask = distance <= tolerance
    relaxed_limit = min(tolerance * RELAXED_MULTIPLIER + RELAXED_BONUS, RELAXED_CAP)
    background_mask |= _border_connected(rgb_small, distance, relaxed_limit)
    background_mask |= _small_dark_speckles(pixels)

    inner = float(tolerance)
    outer = inner + FEATHER
    alpha_small = np.clip((distance - inner) / (outer - inner), 0.0, 1.0)
    alpha_small[background_mask] = 0.0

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
