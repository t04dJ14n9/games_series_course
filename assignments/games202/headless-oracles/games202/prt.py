"""Order-2 real spherical-harmonic references for GAMES202 HW2."""

from __future__ import annotations

import math
from typing import Iterable, Literal

import numpy as np


def _directions(values: Iterable[Iterable[float]]) -> np.ndarray:
    directions = np.asarray(values, dtype=float)
    if directions.ndim == 1:
        directions = directions[None, :]
    if directions.ndim != 2 or directions.shape[1] != 3:
        raise ValueError("directions must have shape (N, 3)")
    lengths = np.linalg.norm(directions, axis=1)
    if np.any(lengths <= 1e-15) or not np.isfinite(directions).all():
        raise ValueError("directions must be finite and non-zero")
    return directions / lengths[:, None]


def real_sh_basis(directions: Iterable[Iterable[float]], order: int = 2) -> np.ndarray:
    """Return orthonormal real SH bases in band-major ``l(l+1)+m`` order."""

    if order not in (0, 1, 2):
        raise ValueError("this course reference supports orders 0, 1, and 2")
    d = _directions(directions)
    x, y, z = d.T
    columns = [np.full(len(d), 0.28209479177387814)]
    if order >= 1:
        columns.extend((0.4886025119029199 * y, 0.4886025119029199 * z, 0.4886025119029199 * x))
    if order >= 2:
        columns.extend(
            (
                1.0925484305920792 * x * y,
                1.0925484305920792 * y * z,
                0.31539156525252005 * (3.0 * z * z - 1.0),
                1.0925484305920792 * x * z,
                0.5462742152960396 * (x * x - y * y),
            )
        )
    return np.column_stack(columns)


def _solid_angle_projection(values: np.ndarray, directions: np.ndarray, order: int) -> np.ndarray:
    basis = real_sh_basis(directions, order)
    return (4.0 * math.pi / len(directions)) * np.asarray(values, dtype=float).T @ basis


def project_environment(
    directions: Iterable[Iterable[float]], radiance: Iterable[Iterable[float]], order: int = 2
) -> np.ndarray:
    """Project uniform-solid-angle environment samples into RGB SH coefficients."""

    d = _directions(directions)
    values = np.asarray(radiance, dtype=float)
    if values.shape != (len(d), 3) or not np.isfinite(values).all():
        raise ValueError("radiance must be a finite (N, 3) array")
    return _solid_angle_projection(values, d, order)


def precompute_transport(
    normal: Iterable[float],
    directions: Iterable[Iterable[float]],
    mode: Literal["unshadowed", "shadowed", "interreflection"] = "unshadowed",
    visibility: Iterable[bool] | None = None,
    bounced_radiance: Iterable[float] | None = None,
    order: int = 2,
) -> np.ndarray:
    """Project cosine transfer, optional visibility, and one-bounce transfer."""

    d = _directions(directions)
    n = np.asarray(normal, dtype=float)
    n /= np.linalg.norm(n)
    cosine = np.maximum(d @ n, 0.0)
    if mode == "unshadowed":
        transfer = cosine
    else:
        if visibility is None:
            raise ValueError(f"{mode} transport requires visibility")
        visible = np.asarray(visibility, dtype=bool)
        if visible.shape != (len(d),):
            raise ValueError("visibility must have one entry per direction")
        transfer = cosine * visible
        if mode == "interreflection":
            if bounced_radiance is None:
                raise ValueError("interreflection transport requires bounced_radiance")
            bounced = np.asarray(bounced_radiance, dtype=float)
            if bounced.shape != (len(d),):
                raise ValueError("bounced_radiance must have one entry per direction")
            transfer = transfer + cosine * np.maximum(bounced, 0.0)
        elif mode != "shadowed":
            raise ValueError(f"unknown transport mode: {mode}")
    return _solid_angle_projection(transfer[:, None], d, order)[0]


def evaluate_sh(
    coefficients: Iterable[float] | Iterable[Iterable[float]],
    directions: Iterable[Iterable[float]],
    order: int = 2,
) -> np.ndarray:
    """Evaluate scalar or channel-major SH coefficients at directions."""

    basis = real_sh_basis(directions, order)
    coeffs = np.asarray(coefficients, dtype=float)
    expected = (order + 1) ** 2
    if coeffs.ndim == 1:
        if coeffs.shape != (expected,):
            raise ValueError("coefficient count does not match order")
        return basis @ coeffs
    if coeffs.ndim == 2 and coeffs.shape[1] == expected:
        return basis @ coeffs.T
    raise ValueError("coefficients must have shape (K,) or (C, K)")


def _fibonacci_sphere(count: int) -> np.ndarray:
    i = np.arange(count, dtype=float)
    z = 1.0 - 2.0 * (i + 0.5) / count
    phi = i * (math.pi * (3.0 - math.sqrt(5.0)))
    radius = np.sqrt(np.maximum(0.0, 1.0 - z * z))
    return np.column_stack((radius * np.cos(phi), radius * np.sin(phi), z))


def rotate_sh(
    coefficients: Iterable[float] | Iterable[Iterable[float]],
    rotation: Iterable[Iterable[float]],
    order: int = 2,
) -> np.ndarray:
    """Rotate real SH coefficients while preserving the represented function.

    A deterministic overdetermined projection is used here.  It is equivalent
    to a band rotation for order two, while remaining easy to audit against the
    defining identity ``f_rot(d) = f(d @ R)``.
    """

    matrix = np.asarray(rotation, dtype=float)
    if matrix.shape != (3, 3) or not np.allclose(matrix.T @ matrix, np.eye(3), atol=1e-8):
        raise ValueError("rotation must be an orthonormal 3x3 matrix")
    probes = _fibonacci_sphere(256)
    basis = real_sh_basis(probes, order)
    target = evaluate_sh(coefficients, probes @ matrix, order)
    rotated, _, _, _ = np.linalg.lstsq(basis, target, rcond=None)
    if np.asarray(coefficients).ndim == 1:
        return rotated
    return rotated.T

