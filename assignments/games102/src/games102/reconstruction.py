"""Implicit RBF surface reconstruction for homework 10."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes


FloatArray = NDArray[np.float64]
IndexArray = NDArray[np.int64]


def _estimate_normals(points: FloatArray) -> FloatArray:
    """Estimate PCA normals and orient them away from the cloud centroid."""

    neighbor_count = min(12, len(points))
    tree = cKDTree(points)
    _, neighborhoods = tree.query(points, k=neighbor_count)
    center = points.mean(axis=0)
    normals = np.empty_like(points)
    for row, (point, indices) in enumerate(zip(points, neighborhoods)):
        patch = points[np.atleast_1d(indices)]
        centered = patch - patch.mean(axis=0)
        covariance = centered.T @ centered
        _, vectors = np.linalg.eigh(covariance)
        normal = vectors[:, 0]
        if normal @ (point - center) < 0.0:
            normal = -normal
        normals[row] = normal / np.linalg.norm(normal)
    return normals


def reconstruct_rbf_surface(
    points: ArrayLike,
    resolution: int = 40,
    padding: float = 0.2,
) -> tuple[FloatArray, IndexArray, float]:
    """Fit an oriented implicit RBF and extract its zero set.

    Because an unoriented point set supplies only ``f(p)=0`` constraints, local
    PCA normals generate paired inside/outside constraints.  A thin-plate RBF
    interpolates those signed samples, then marching cubes extracts ``f=0``.
    The returned residual is RMS on-surface field error normalized by the
    normal-offset distance.
    """

    samples = np.asarray(points, dtype=float)
    if samples.ndim != 2 or samples.shape[1] != 3 or len(samples) < 8:
        raise ValueError("points must be an (n, 3) array with at least eight samples")
    if not np.isfinite(samples).all():
        raise ValueError("point coordinates must be finite")
    if len(np.unique(samples, axis=0)) != len(samples):
        raise ValueError("duplicate point samples make normal constraints ambiguous")
    if resolution < 12:
        raise ValueError("resolution must be at least 12")
    if padding <= 0 or not np.isfinite(padding):
        raise ValueError("padding must be positive and finite")

    lower = samples.min(axis=0)
    upper = samples.max(axis=0)
    span = upper - lower
    if np.any(span <= np.finfo(float).eps):
        raise ValueError("point cloud must have nonzero extent in all dimensions")
    diagonal = float(np.linalg.norm(span))
    offset = 0.025 * diagonal
    normals = _estimate_normals(samples)

    controls = np.vstack((samples, samples + offset * normals, samples - offset * normals))
    values = np.concatenate(
        (
            np.zeros(len(samples)),
            np.full(len(samples), offset),
            np.full(len(samples), -offset),
        )
    )
    interpolant = RBFInterpolator(
        controls,
        values,
        kernel="thin_plate_spline",
        degree=1,
        smoothing=1e-10 * diagonal,
    )

    grid_lower = lower - padding * span
    grid_upper = upper + padding * span
    axes = [
        np.linspace(grid_lower[axis], grid_upper[axis], resolution)
        for axis in range(3)
    ]
    x, y, z = np.meshgrid(*axes, indexing="ij")
    query = np.column_stack((x.ravel(), y.ravel(), z.ravel()))
    field = interpolant(query).reshape((resolution, resolution, resolution))
    if not field.min() < 0.0 < field.max():
        raise RuntimeError("the fitted field does not bracket its zero level")

    spacing = tuple((grid_upper - grid_lower) / (resolution - 1))
    vertices, faces, _, _ = marching_cubes(field, level=0.0, spacing=spacing)
    vertices += grid_lower
    residual = float(np.sqrt(np.mean(interpolant(samples) ** 2)) / offset)
    return np.asarray(vertices, dtype=float), np.asarray(faces, dtype=np.int64), residual
