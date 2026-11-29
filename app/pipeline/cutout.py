"""Deterministic background removal for flat artwork on a near-uniform background."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MASK_SIDE_PX = 2000
RELAXED_MULTIPLIER = 2
RELAXED_BONUS = 16
RELAXED_CAP = 160
CORE_ERODE_PX = 5
SOLID_MARGIN = 16
LABEL_RADIUS = 4
UNBLEND_MAX_COVERAGE = 0.98
RESIDUAL_MARGIN = 32
TEXTURED_COLOR_LIMIT = 50000


def _background_color(rgb_small: Image.Image) -> np.ndarray:
    """Estimate the background color from the border pixels."""
    pixels = np.asarray(rgb_small)
    border = np.concatenate(
        (pixels[0, :, :], pixels[-1, :, :], pixels[:, 0, :], pixels[:, -1, :])
    )
    return np.median(border, axis=0).astype(np.uint8)


def _border_connected(rgb_small: Image.Image, distance: np.ndarray, limit: float) -> np.ndarray:
    """Mark near-background pixels that are connected to the image border."""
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


def _nearest_core_labels(core: np.ndarray, radius: int) -> np.ndarray:
    """Label each pixel with the index of the closest core pixel within ``radius``."""
    height, width = core.shape
    indices = np.arange(height * width, dtype=np.int32).reshape(height, width)
    labels = np.where(core, indices, -1)
    neighbors = ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))
    for _ in range(radius):
        padded = np.pad(labels, 1, constant_values=-1)
        updated = labels.copy()
        for dy, dx in neighbors:
            shifted = padded[1 + dy : 1 + dy + height, 1 + dx : 1 + dx + width]
            take = (shifted >= 0) & (updated < 0)
            updated[take] = shifted[take]
        labels = updated
    return labels


def _clean_edges(
    rgb: np.ndarray,
    pixels: np.ndarray,
    background: np.ndarray,
    foreground: np.ndarray,
    core: np.ndarray,
    tolerance: int,
) -> np.ndarray:
    """Replace background-contaminated edge pixels with their solid artwork color.

    Anti-aliased pixels are blends of the artwork and the sampled background.
    Using the nearest solid color from the artwork, they are projected back onto
    that color and stored fully opaque. Interior pixels, including genuine
    gradients, are never touched.
    """
    labels = _nearest_core_labels(core, LABEL_RADIUS)
    edge = foreground & ~core & (labels >= 0)
    if not edge.any():
        return rgb

    solid = pixels.reshape(-1, 3)[labels[edge]]
    direction = solid - background
    denominator = np.sum(direction * direction, axis=1)
    valid = denominator > 0
    coverage = np.zeros(len(solid), dtype=np.float64)
    coverage[valid] = np.clip(
        np.sum((pixels[edge] - background) * direction[valid], axis=1) / denominator[valid],
        0.0,
        1.0,
    )
    residual = np.linalg.norm(
        pixels[edge] - background - coverage[:, None] * direction, axis=1
    )
    unblend = valid & (coverage < UNBLEND_MAX_COVERAGE) & (
        residual <= tolerance + RESIDUAL_MARGIN
    )

    cleaned = rgb.copy()
    coordinates = np.argwhere(edge)[unblend]
    cleaned[coordinates[:, 0], coordinates[:, 1]] = solid[unblend].astype(np.uint8)
    return cleaned


def remove_flat_background(image: Image.Image, tolerance: int) -> Image.Image:
    """Return an RGBA copy with the background removed and the artwork untouched.

    Only pixels that match the sampled background (within ``tolerance``) are made
    transparent. A narrow band of anti-aliased edge pixels is snapped back to the
    nearest solid artwork color so no gray line survives. Every other pixel keeps
    its exact RGB value; no gradient is made semi-transparent.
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

    near_background = distance <= tolerance
    relaxed_limit = min(tolerance * RELAXED_MULTIPLIER + RELAXED_BONUS, RELAXED_CAP)
    border_connected = _border_connected(rgb_small, distance, relaxed_limit)

    # Flat art: enclosed background pockets are holes in the artwork.
    # Scans and textured drawings: enclosed white is part of the design.
    if rgb_small.getcolors(maxcolors=TEXTURED_COLOR_LIMIT) is None:
        background_mask = border_connected
    else:
        background_mask = near_background
    foreground = ~background_mask

    seed = foreground & (distance > tolerance + SOLID_MARGIN)
    eroded = np.asarray(
        Image.fromarray((seed * 255).astype(np.uint8)).filter(
            ImageFilter.MinFilter(CORE_ERODE_PX)
        )
    ) > 127
    core = eroded if eroded.any() else seed
    if not core.any():
        core = foreground

    cleaned = _clean_edges(
        np.asarray(rgb_small), pixels, background, foreground, core, tolerance
    )
    alpha_small = foreground.astype(np.float64)

    if small_size == source.size:
        rgb_full = cleaned
        alpha_full = np.rint(alpha_small * 255).astype(np.uint8)
    else:
        premultiplied = np.rint(cleaned.astype(np.float64) * alpha_small[:, :, None]).astype(
            np.uint8
        )
        premultiplied_image = Image.fromarray(premultiplied).resize(
            source.size, Image.Resampling.BILINEAR
        )
        alpha_image = Image.fromarray(np.rint(alpha_small * 255).astype(np.uint8)).resize(
            source.size, Image.Resampling.BILINEAR
        )
        alpha_full = np.asarray(alpha_image)
        premultiplied_full = np.asarray(premultiplied_image)
        rgb_full = np.zeros_like(premultiplied_full)
        visible = alpha_full > 0
        rgb_full[visible] = np.clip(
            np.rint(
                premultiplied_full[visible].astype(np.float32)
                * 255.0
                / alpha_full[visible, None]
            ),
            0,
            255,
        ).astype(np.uint8)

    source_array = np.asarray(source)
    output_alpha = np.minimum(alpha_full, source_array[:, :, 3])

    result = np.zeros_like(source_array)
    result[:, :, :3] = rgb_full
    result[:, :, 3] = output_alpha
    return Image.fromarray(result)
