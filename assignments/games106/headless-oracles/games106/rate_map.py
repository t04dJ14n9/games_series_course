"""Content- and motion-adaptive variable-rate shading reference."""

from __future__ import annotations

import numpy as np


def adaptive_rate_map(
    luminance: np.ndarray,
    motion: np.ndarray,
    *,
    tile_size: int = 8,
    content_thresholds: tuple[float, float] = (0.03, 0.12),
    motion_thresholds: tuple[float, float] = (1.0, 5.0),
    previous: np.ndarray | None = None,
    hysteresis_frames: int = 0,
) -> np.ndarray:
    """Return conservative 1x1, 2x2, or 4x4 rates for complete tiles.

    Content is the maximum horizontal/vertical luminance difference in a tile;
    motion is the maximum vector magnitude.  Taking maxima is deliberate: a
    thin edge or small fast object must keep full-rate shading.
    """

    luminance = np.asarray(luminance, dtype=np.float64)
    motion = np.asarray(motion, dtype=np.float64)
    if luminance.ndim != 2 or motion.shape != luminance.shape + (2,):
        raise ValueError("motion must have shape luminance.shape + (2,)")
    if tile_size <= 0 or luminance.shape[0] % tile_size or luminance.shape[1] % tile_size:
        raise ValueError("image dimensions must be positive multiples of tile_size")

    tile_rows = luminance.shape[0] // tile_size
    tile_columns = luminance.shape[1] // tile_size
    result = np.full((tile_rows, tile_columns), 4, dtype=np.uint8)
    content_low, content_high = content_thresholds
    motion_low, motion_high = motion_thresholds

    for row in range(tile_rows):
        for column in range(tile_columns):
            y0, x0 = row * tile_size, column * tile_size
            tile = luminance[y0 : y0 + tile_size, x0 : x0 + tile_size]
            dx = np.max(np.abs(np.diff(tile, axis=1)), initial=0.0)
            dy = np.max(np.abs(np.diff(tile, axis=0)), initial=0.0)
            content = max(float(dx), float(dy))
            vectors = motion[y0 : y0 + tile_size, x0 : x0 + tile_size]
            speed = float(np.max(np.linalg.norm(vectors, axis=2), initial=0.0))
            if content >= content_high or speed >= motion_high:
                result[row, column] = 1
            elif content >= content_low or speed >= motion_low:
                result[row, column] = 2

    if previous is not None and hysteresis_frames > 0:
        previous = np.asarray(previous, dtype=np.uint8)
        if previous.shape != result.shape or not set(np.unique(previous)).issubset({1, 2, 4}):
            raise ValueError("previous rate map has an incompatible shape or rate")
        # One invocation may move only one rung in the 1 -> 2 -> 4 ladder.
        result = np.where(result > previous, np.minimum(result, previous * 2), result)
        result = np.where(result < previous, np.maximum(result, previous // 2), result)
        result = result.astype(np.uint8)

    return result
