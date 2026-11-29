"""Deterministic cutout for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MASK_SIDE_PX = 2000
RELAXED_MULTIPLIER = 2
RELAXED_BONUS = 16
RELAXED_CAP = 160
PALETTE_COLORS = 16
CORE_ERODE_PX = 5
MIN_ALPHA = 0.03
MAX_ALPHA = 0.98
RESIDUAL_MARGIN = 12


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


def _foreground_palette(
    pixels: np.ndarray, background_mask: np.ndarray, distance: np.ndarray, tolerance: int
) -> np.ndarray:
    """Collect exact subject colors from eroded interior regions."""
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
    centers = np.unique(np.asarray(quantized).reshape(-1, 3), axis=0)
    exact = []
    for center in centers:
        nearest = int(np.argmin(np.linalg.norm(samples - center, axis=1)))
        exact.append(samples[nearest])
    return np.unique(np.asarray(exact), axis=0).astype(np.float64)


def _coverage_and_foreground(
    pixels: np.ndarray,
    background: np.ndarray,
    palette: np.ndarray,
    background_mask: np.ndarray,
    tolerance: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Recover edge coverage and the original foreground color behind it.

    Solid pixels are returned unchanged. Semi-transparent pixels are projected
    onto the closest line between the background and a subject color; their RGB
    is replaced by that subject color so the sampled background is not baked
    into the anti-aliased edge.
    """
    values = pixels - background
    alpha = np.zeros(pixels.shape[:2], dtype=np.float64)
    best = np.full(pixels.shape[:2], np.inf)
    foreground = np.zeros_like(pixels)

    for subject_color in palette:
        direction = subject_color - background
        denominator = float(np.dot(direction, direction))
        if denominator == 0:
            continue
        coverage = np.clip((values @ direction) / denominator, 0.0, 1.0)
        residual = np.linalg.norm(values - coverage[:, :, None] * direction, axis=2)
        improved = residual < best
        alpha[improved] = coverage[improved]
        best[improved] = residual[improved]
        foreground[improved] = subject_color

    distance = np.linalg.norm(values, axis=2)
    mixed_color = (best > tolerance + RESIDUAL_MARGIN) & (
        distance > tolerance + RESIDUAL_MARGIN
    )
    alpha[mixed_color] = 1.0
    foreground[mixed_color] = pixels[mixed_color]
    alpha[background_mask] = 0.0

    alpha[alpha < MIN_ALPHA] = 0.0
    solid = alpha >= MAX_ALPHA
    alpha[solid] = 1.0
    foreground[solid] = pixels[solid]
    return alpha, foreground


def _resize_cutout(
    foreground: np.ndarray,
    alpha: np.ndarray,
    size: tuple[int, int],
    source_rgb: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Resize premultiplied color so transparent black cannot bleed into edges."""
    premultiplied = np.rint(foreground * alpha[:, :, None]).astype(np.uint8)
    premultiplied_image = Image.fromarray(premultiplied).resize(size, Image.Resampling.BILINEAR)
    alpha_image = Image.fromarray(np.rint(alpha * 255).astype(np.uint8)).resize(
        size, Image.Resampling.BILINEAR
    )

    resized_alpha = np.asarray(alpha_image).astype(np.float64) / 255
    resized_premultiplied = np.asarray(premultiplied_image).astype(np.float64) / 255
    resized_rgb = np.zeros_like(resized_premultiplied)
    visible = resized_alpha > 0
    resized_rgb[visible] = resized_premultiplied[visible] / resized_alpha[visible, None]
    resized_rgb = np.clip(np.rint(resized_rgb * 255), 0, 255)

    opaque = resized_alpha >= 0.999
    resized_rgb[opaque] = source_rgb[opaque]
    return resized_rgb, resized_alpha


def remove_flat_background(image: Image.Image, tolerance: int) -> Image.Image:
    """Return an RGBA copy with only the background removed.

    Solid artwork pixels keep their exact source RGB. Anti-aliased edge pixels
    are reconstructed against the sampled background so no dark or gray line
    remains when the PNG is placed on a different color.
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

    palette = _foreground_palette(pixels, background_mask, distance, tolerance)
    alpha, foreground = _coverage_and_foreground(
        pixels, background, palette, background_mask, tolerance
    )

    source_array = np.asarray(source)
    if small_size != source.size:
        foreground, alpha = _resize_cutout(foreground, alpha, source.size, source_array[:, :, :3])

    alpha = np.minimum(alpha, source_array[:, :, 3].astype(np.float64) / 255)
    result = source_array.copy()
    visible = alpha > 0
    result[:, :, :3] = np.where(
        visible[:, :, None], np.rint(foreground), source_array[:, :, :3]
    ).astype(np.uint8)
    result[:, :, 3] = np.rint(alpha * 255).astype(np.uint8)
    return Image.fromarray(result)
