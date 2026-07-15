"""Screen-space ray tracing and Lambertian estimator references for HW3."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np


def ray_march(
    depth_buffer: np.ndarray,
    origin: tuple[float, float, float],
    direction: tuple[float, float, float],
    step_size: float,
    max_steps: int,
    thickness: float,
) -> dict[str, object]:
    """March a screen-space ray until it crosses the frontmost stored depth."""

    depth = np.asarray(depth_buffer, dtype=float)
    if depth.ndim != 2 or min(depth.shape) == 0:
        raise ValueError("depth_buffer must be a non-empty 2-D array")
    position = np.asarray(origin, dtype=float).copy()
    ray_direction = np.asarray(direction, dtype=float)
    if step_size <= 0.0 or max_steps < 0 or thickness < 0.0:
        raise ValueError("step_size/max_steps/thickness must be non-negative")
    for step in range(1, int(max_steps) + 1):
        position += ray_direction * float(step_size)
        u, v, ray_depth = map(float, position)
        if u < 0.0 or u > 1.0 or v < 0.0 or v > 1.0:
            return {"hit": False, "uv": (u, v), "ray_depth": ray_depth, "steps": step}
        x = int(round(u * (depth.shape[1] - 1)))
        y = int(round(v * (depth.shape[0] - 1)))
        scene_depth = float(depth[y, x])
        delta = ray_depth - scene_depth
        if -float(thickness) <= delta <= float(thickness):
            return {"hit": True, "uv": (u, v), "ray_depth": ray_depth, "steps": step}
        if delta > thickness:
            return {"hit": False, "uv": (u, v), "ray_depth": ray_depth, "steps": step}
    return {
        "hit": False,
        "uv": (float(position[0]), float(position[1])),
        "ray_depth": float(position[2]),
        "steps": int(max_steps),
    }


def eval_directional_light(
    normal: Iterable[float],
    albedo: Iterable[float],
    light_direction: Iterable[float],
    radiance: Iterable[float],
    visibility: float,
) -> np.ndarray:
    n = np.asarray(normal, dtype=float)
    wi = np.asarray(light_direction, dtype=float)
    n /= np.linalg.norm(n)
    wi /= np.linalg.norm(wi)
    cosine = max(float(np.dot(n, wi)), 0.0)
    return (
        np.asarray(albedo, dtype=float)
        * np.asarray(radiance, dtype=float)
        * cosine
        * min(max(float(visibility), 0.0), 1.0)
        / math.pi
    )


def estimate_indirect_diffuse(
    albedo: np.ndarray,
    normal: np.ndarray,
    directions: np.ndarray,
    incoming_radiance: np.ndarray,
    pdf: np.ndarray,
    hit_mask: np.ndarray,
) -> np.ndarray:
    """Unbiased Monte Carlo estimate of one-bounce diffuse radiance."""

    n = np.asarray(normal, dtype=float)
    n /= np.linalg.norm(n)
    wi = np.asarray(directions, dtype=float)
    li = np.asarray(incoming_radiance, dtype=float)
    probabilities = np.asarray(pdf, dtype=float)
    hits = np.asarray(hit_mask, dtype=bool)
    if wi.ndim != 2 or wi.shape[1] != 3 or li.shape != (len(wi), 3):
        raise ValueError("directions and incoming_radiance must be (N,3)")
    if probabilities.shape != (len(wi),) or hits.shape != (len(wi),):
        raise ValueError("pdf and hit_mask must be length N")
    if np.any(probabilities <= 0.0):
        raise ValueError("pdf values must be positive")
    cosine = np.maximum(wi @ n, 0.0)
    weights = cosine * hits / probabilities
    return np.mean(li * weights[:, None], axis=0) * np.asarray(albedo, dtype=float) / math.pi

