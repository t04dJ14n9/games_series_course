"""Spatiotemporal denoising references for GAMES202 HW5."""

from __future__ import annotations

import math

import numpy as np


def _validate_color(image: np.ndarray, name: str) -> np.ndarray:
    value = np.asarray(image, dtype=float)
    if value.ndim != 3 or value.shape[2] != 3 or not np.isfinite(value).all():
        raise ValueError(f"{name} must be a finite HxWx3 array")
    return value


def joint_bilateral(
    color: np.ndarray,
    normals: np.ndarray,
    depth: np.ndarray,
    guide_color: np.ndarray,
    radius: int = 3,
    sigma_spatial: float = 2.0,
    sigma_color: float = 0.35,
    sigma_normal: float = 0.2,
    sigma_depth: float = 0.12,
) -> np.ndarray:
    """Joint bilateral filter using color, normal, depth, and screen distance."""

    source = _validate_color(color, "color")
    normal = _validate_color(normals, "normals")
    guide = _validate_color(guide_color, "guide_color")
    z = np.asarray(depth, dtype=float)
    if z.shape != source.shape[:2] or normal.shape != source.shape or guide.shape != source.shape:
        raise ValueError("all guides must share the color image dimensions")
    radius = max(int(radius), 0)
    pad = ((radius, radius), (radius, radius), (0, 0))
    source_pad = np.pad(source, pad, mode="edge")
    normal_pad = np.pad(normal, pad, mode="edge")
    guide_pad = np.pad(guide, pad, mode="edge")
    depth_pad = np.pad(z, radius, mode="edge")
    result = np.zeros_like(source)
    weight_sum = np.zeros(source.shape[:2], dtype=float)
    sigma_spatial = max(float(sigma_spatial), 1e-8)
    sigma_color = max(float(sigma_color), 1e-8)
    sigma_normal = max(float(sigma_normal), 1e-8)
    sigma_depth = max(float(sigma_depth), 1e-8)
    h, w = source.shape[:2]
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            ys = slice(radius + dy, radius + dy + h)
            xs = slice(radius + dx, radius + dx + w)
            shifted_color = source_pad[ys, xs]
            shifted_normal = normal_pad[ys, xs]
            shifted_guide = guide_pad[ys, xs]
            shifted_depth = depth_pad[ys, xs]
            color_distance = np.sum((shifted_guide - guide) ** 2, axis=2)
            normal_distance = np.sum((shifted_normal - normal) ** 2, axis=2)
            depth_distance = (shifted_depth - z) ** 2
            exponent = -0.5 * (
                (dx * dx + dy * dy) / (sigma_spatial * sigma_spatial)
                + color_distance / (sigma_color * sigma_color)
                + normal_distance / (sigma_normal * sigma_normal)
                + depth_distance / (sigma_depth * sigma_depth)
            )
            weight = np.exp(exponent)
            result += shifted_color * weight[..., None]
            weight_sum += weight
    return result / np.maximum(weight_sum[..., None], 1e-15)


def reproject_history(
    history: np.ndarray,
    motion: np.ndarray,
    previous_id: np.ndarray,
    current_id: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Gather history at ``current_pixel + motion`` and reject ID changes."""

    image = _validate_color(history, "history")
    flow = np.asarray(motion, dtype=float)
    old_id = np.asarray(previous_id)
    new_id = np.asarray(current_id)
    h, w = image.shape[:2]
    if flow.shape != (h, w, 2) or old_id.shape != (h, w) or new_id.shape != (h, w):
        raise ValueError("motion and ID buffers must share history dimensions")
    yy, xx = np.indices((h, w))
    previous_x = np.rint(xx + flow[..., 0]).astype(int)
    previous_y = np.rint(yy + flow[..., 1]).astype(int)
    in_bounds = (
        (previous_x >= 0) & (previous_x < w) & (previous_y >= 0) & (previous_y < h)
    )
    clipped_x = np.clip(previous_x, 0, w - 1)
    clipped_y = np.clip(previous_y, 0, h - 1)
    matching_object = old_id[clipped_y, clipped_x] == new_id
    valid = in_bounds & matching_object
    result = np.zeros_like(image)
    result[valid] = image[clipped_y[valid], clipped_x[valid]]
    return result, valid


def _box3(image: np.ndarray) -> np.ndarray:
    padded = np.pad(image, ((1, 1), (1, 1), (0, 0)), mode="edge")
    total = np.zeros_like(image)
    for dy in range(3):
        for dx in range(3):
            total += padded[dy : dy + image.shape[0], dx : dx + image.shape[1]]
    return total / 9.0


def _color_bilateral(
    image: np.ndarray, radius: int, sigma_spatial: float, sigma_color: float
) -> np.ndarray:
    """Small self-guided bilateral used for robust temporal statistics."""

    h, w = image.shape[:2]
    padded = np.pad(image, ((radius, radius), (radius, radius), (0, 0)), mode="edge")
    result = np.zeros_like(image)
    weight_sum = np.zeros((h, w), dtype=float)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            shifted = padded[
                radius + dy : radius + dy + h, radius + dx : radius + dx + w
            ]
            distance = np.sum((shifted - image) ** 2, axis=2)
            weight = np.exp(
                -0.5 * (dx * dx + dy * dy) / (sigma_spatial * sigma_spatial)
                -0.5 * distance / (sigma_color * sigma_color)
            )
            result += shifted * weight[..., None]
            weight_sum += weight
    return result / np.maximum(weight_sum[..., None], 1e-15)


def temporal_accumulate(
    current: np.ndarray,
    history: np.ndarray,
    valid: np.ndarray,
    history_length: np.ndarray,
    alpha_min: float = 0.05,
    max_history: int = 32,
) -> np.ndarray:
    """Variance-clamped temporal accumulation with invalid-history reset."""

    current_image = _validate_color(current, "current")
    history_image = _validate_color(history, "history")
    mask = np.asarray(valid, dtype=bool)
    length = np.asarray(history_length, dtype=int)
    if history_image.shape != current_image.shape or mask.shape != current_image.shape[:2]:
        raise ValueError("history and valid mask dimensions must match current")
    if length.shape != mask.shape:
        raise ValueError("history_length must match valid")
    local_mean = _box3(current_image)
    local_square_mean = _box3(current_image * current_image)
    local_sigma = np.sqrt(np.maximum(local_square_mean - local_mean * local_mean, 0.0))
    smoothed_history = _color_bilateral(history_image, 2, 1.5, 0.20)
    clamped_history = np.clip(
        smoothed_history, local_mean - 3.0 * local_sigma, local_mean + 3.0 * local_sigma
    )
    # The current input is expected to be spatially filtered; a small box
    # estimate also makes this oracle robust when fed an intentionally noisy
    # current sample in isolation.
    current_estimate = _color_bilateral(current_image, 2, 1.5, 0.50)
    effective_length = np.minimum(np.maximum(length, 0), max(int(max_history), 1))
    alpha = np.maximum(float(alpha_min), 1.0 / (effective_length + 1.0))
    accumulated = clamped_history * (1.0 - alpha[..., None]) + current_estimate * alpha[..., None]
    return np.where(mask[..., None], accumulated, current_image)


def atrous_filter(
    color: np.ndarray,
    normals: np.ndarray,
    depth: np.ndarray,
    guide_color: np.ndarray,
    iterations: int = 3,
) -> np.ndarray:
    """Edge-aware A-Trous wavelet filter with strides 1, 2, 4, ..."""

    current = _validate_color(color, "color").copy()
    normal = _validate_color(normals, "normals")
    guide = _validate_color(guide_color, "guide_color")
    z = np.asarray(depth, dtype=float)
    h, w = current.shape[:2]
    if normal.shape != current.shape or guide.shape != current.shape or z.shape != (h, w):
        raise ValueError("all guides must share color dimensions")
    kernel = np.array([1.0, 2.0, 1.0])
    for iteration in range(max(int(iterations), 0)):
        step = 1 << iteration
        radius = step
        pad = ((radius, radius), (radius, radius), (0, 0))
        image_pad = np.pad(current, pad, mode="edge")
        normal_pad = np.pad(normal, pad, mode="edge")
        guide_pad = np.pad(guide, pad, mode="edge")
        depth_pad = np.pad(z, radius, mode="edge")
        output = np.zeros_like(current)
        weight_sum = np.zeros((h, w), dtype=float)
        for ky, dy in enumerate((-step, 0, step)):
            for kx, dx in enumerate((-step, 0, step)):
                ys = slice(radius + dy, radius + dy + h)
                xs = slice(radius + dx, radius + dx + w)
                guide_distance = np.sum((guide_pad[ys, xs] - guide) ** 2, axis=2)
                normal_distance = np.sum((normal_pad[ys, xs] - normal) ** 2, axis=2)
                depth_distance = (depth_pad[ys, xs] - z) ** 2
                edge_weight = np.exp(
                    -guide_distance / (2.0 * 0.30**2)
                    -normal_distance / (2.0 * 0.20**2)
                    -depth_distance / (2.0 * 0.15**2)
                )
                weight = kernel[kx] * kernel[ky] * edge_weight
                output += image_pad[ys, xs] * weight[..., None]
                weight_sum += weight
        current = output / np.maximum(weight_sum[..., None], 1e-15)
    return current
