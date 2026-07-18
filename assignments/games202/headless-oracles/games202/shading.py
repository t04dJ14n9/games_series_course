"""Blinn--Phong and shadow-map reference implementations for HW0/HW1."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np


def _unit(value: Iterable[float]) -> np.ndarray:
    vector = np.asarray(value, dtype=float)
    length = float(np.linalg.norm(vector))
    if not math.isfinite(length) or length <= 1e-15:
        return np.zeros_like(vector)
    return vector / length


def blinn_phong(
    normal: Iterable[float],
    light_direction: Iterable[float],
    view_direction: Iterable[float],
    light_radiance: Iterable[float],
    diffuse: Iterable[float],
    specular: Iterable[float],
    shininess: float,
    ambient: Iterable[float],
) -> np.ndarray:
    """Evaluate a non-negative Blinn--Phong BRDF under one directional light.

    ``light_radiance`` is already the incident radiance, so no unrecorded
    distance attenuation is introduced by this small reference function.
    """

    n = _unit(normal)
    wi = _unit(light_direction)
    wo = _unit(view_direction)
    radiance = np.asarray(light_radiance, dtype=float)
    kd = np.asarray(diffuse, dtype=float)
    ks = np.asarray(specular, dtype=float)
    ambient_term = np.asarray(ambient, dtype=float)
    n_dot_l = max(float(np.dot(n, wi)), 0.0)
    if n_dot_l == 0.0:
        return np.maximum(ambient_term, 0.0)
    half_vector = _unit(wi + wo)
    n_dot_h = max(float(np.dot(n, half_vector)), 0.0)
    glossy = n_dot_h ** max(float(shininess), 0.0)
    return np.maximum(ambient_term + radiance * (kd * n_dot_l + ks * glossy), 0.0)


def _sample_depth(depth_map: np.ndarray, uv: tuple[float, float]) -> float:
    depth = np.asarray(depth_map, dtype=float)
    if depth.ndim != 2 or min(depth.shape) == 0:
        raise ValueError("depth_map must be a non-empty 2-D array")
    u = min(max(float(uv[0]), 0.0), 1.0)
    v = min(max(float(uv[1]), 0.0), 1.0)
    x = int(round(u * (depth.shape[1] - 1)))
    y = int(round(v * (depth.shape[0] - 1)))
    return float(depth[y, x])


def shadow_visibility(
    depth_map: np.ndarray,
    uv: tuple[float, float],
    receiver_depth: float,
    bias: float = 1e-4,
) -> float:
    """Return one for a lit receiver and zero for an occluded receiver."""

    stored = _sample_depth(depth_map, uv)
    return float(float(receiver_depth) - max(float(bias), 0.0) <= stored)


def pcf_visibility(
    depth_map: np.ndarray,
    uv: tuple[float, float],
    receiver_depth: float,
    radius: int = 2,
    bias: float = 1e-4,
) -> float:
    """Box PCF over a bounded texel footprint."""

    depth = np.asarray(depth_map, dtype=float)
    radius = max(int(radius), 0)
    width_scale = max(depth.shape[1] - 1, 1)
    height_scale = max(depth.shape[0] - 1, 1)
    visibility = 0.0
    samples = 0
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            sample_uv = (uv[0] + dx / width_scale, uv[1] + dy / height_scale)
            visibility += shadow_visibility(depth, sample_uv, receiver_depth, bias)
            samples += 1
    return visibility / samples


def _blocker_depths(
    depth_map: np.ndarray,
    uv: tuple[float, float],
    receiver_depth: float,
    search_radius_uv: float,
    bias: float,
) -> np.ndarray:
    depth = np.asarray(depth_map, dtype=float)
    radius = max(1, int(math.ceil(search_radius_uv * max(depth.shape))))
    width_scale = max(depth.shape[1] - 1, 1)
    height_scale = max(depth.shape[0] - 1, 1)
    blockers: list[float] = []
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            stored = _sample_depth(
                depth, (uv[0] + dx / width_scale, uv[1] + dy / height_scale)
            )
            if stored < receiver_depth - bias:
                blockers.append(stored)
    return np.asarray(blockers, dtype=float)


def pcss_visibility(
    depth_map: np.ndarray,
    uv: tuple[float, float],
    receiver_depth: float,
    light_radius: float,
    bias: float = 1e-4,
) -> float:
    """Percentage-closer soft shadow with blocker-dependent penumbra width."""

    depth = np.asarray(depth_map, dtype=float)
    light_radius = max(float(light_radius), 0.0)
    blockers = _blocker_depths(depth, uv, receiver_depth, light_radius, bias)
    if blockers.size == 0:
        return 1.0
    average_blocker = max(float(np.mean(blockers)), 1e-8)
    penumbra_uv = light_radius * max(receiver_depth - average_blocker, 0.0) / average_blocker
    filter_radius = max(1, int(math.ceil(penumbra_uv * max(depth.shape))))
    return pcf_visibility(depth, uv, receiver_depth, filter_radius, bias)

