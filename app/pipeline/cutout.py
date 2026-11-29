"""Deterministic cutout for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MASK_SIDE_PX = 2000
RELAXED_MULTIPLIER = 2
RELAXED_BONUS = 16
RELAXED_CAP = 160
DARK_MAX_CHANNEL = 48
DARK_MAX_SPREAD = 24
DARK_SPECKLE_MAX_PX = 256
NEUTRAL_MAX_SPREAD = 24
NEUTRAL_MIN_LUM = 40
NEUTRAL_MAX_LUM = 240
PALETTE_COLORS = 16
CORE_ERODE_PX = 5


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


def _foreground_palette(
    pixels: np.ndarray, background_mask: np.ndarray, distance: np.ndarray, tolerance: int
) -> np.ndarray:
    """Collect representative subject colors from eroded interior regions."""
    subject = (~background_mask) & (distance > tolerance + 16)
    eroded = Image.fromarray((subject * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(CORE_ERODE_PX)
    )
    core = np.asarray(eroded) > 127
    if not core.any():
        core = (~background_mask) & (distance > tolerance)
    if not core.any():
        return pixels[np.unravel_index(np.argmax(distance), distance.shape)].reshape(1, 3)

    samples = pixels[core].astype(np.uint8)
    strip = Image.fromarray(samples.reshape(1, -1, 3).copy())
    quantized = strip.quantize(
        colors=PALETTE_COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")
    return np.unique(np.asarray(quantized).reshape(-1, 3), axis=0).astype(np.float64)


def _projected_alpha(
    pixels: np.ndarray, background: np.ndarray, palette: np.ndarray, background_mask: np.ndarray
) -> np.ndarray:
    """Recover coverage by projecting each pixel onto a known subject color."""
    values = pixels - background
    alpha = np.zeros(pixels.shape[:2], dtype=np.float64)
    best = np.full(pixels.shape[:2], np.inf)
    for foreground in palette:
        direction = foreground - background
        denominator = np.dot(direction, direction)
        if denominator == 0:
            continue
        coverage = np.clip((values @ direction) / denominator, 0.0, 1.0)
        residual = np.linalg.norm(values - coverage[:, :, None] * direction, axis=2)
        improved = residual < best
        alpha[improved] = coverage[improved]
        best[improved] = residual[improved]
    alpha[background_mask] = 0.0
    return alpha


def remove_flat_background(image: Image.Image, tolerance: int) -> Image.Image:
    """Return an RGBA copy with only the background made transparent.

    The RGB channels are copied unchanged from the source; edge work is limited
    to the alpha channel so the artwork keeps its original colors.
    """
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

    palette = _foreground_palette(pixels, background_mask, distance, tolerance)
    alpha_small = _projected_alpha(pixels, background, palette, background_mask)
    alpha_small[alpha_small < 0.45] = 0.0
    alpha_small[alpha_small >= 0.95] = 1.0

    spread = pixels.max(axis=2) - pixels.min(axis=2)
    luminance = pixels.mean(axis=2)
    neutral_edge = (
        (spread <= NEUTRAL_MAX_SPREAD)
        & (luminance >= NEUTRAL_MIN_LUM)
        & (luminance <= NEUTRAL_MAX_LUM)
        & (alpha_small < 0.95)
    )
    alpha_small[neutral_edge] = 0.0

    alpha_image = Image.fromarray((alpha_small * 255).astype(np.uint8))
    alpha = (
        np.asarray(alpha_image.resize(source.size, Image.Resampling.BILINEAR)).astype(np.float64)
        / 255
    )

    source_array = np.asarray(source)
    alpha = np.minimum(alpha, source_array[:, :, 3].astype(np.float64) / 255)

    result = source_array.copy()
    result[:, :, 3] = np.rint(alpha * 255).astype(np.uint8)
    return Image.fromarray(result)
