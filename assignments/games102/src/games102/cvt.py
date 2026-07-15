"""Bounded centroidal Voronoi tessellation for homework 8."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray


FloatArray = NDArray[np.float64]


def _sampled_energy(samples: FloatArray, sites: FloatArray) -> tuple[float, NDArray[np.int64]]:
    squared = np.sum((samples[:, None, :] - sites[None, :, :]) ** 2, axis=2)
    labels = np.argmin(squared, axis=1)
    energy = float(np.mean(squared[np.arange(len(samples)), labels]))
    return energy, labels


def lloyd_cvt(
    points: ArrayLike,
    iterations: int = 20,
    resolution: int = 128,
) -> tuple[FloatArray, list[float]]:
    """Run deterministic sampled Lloyd iterations inside the unit square.

    A regular cell-center quadrature grid clips every Voronoi cell to the
    square.  Replacing each site by its assigned samples' centroid is the exact
    minimizer of this discrete CVT objective, so the recorded energy is
    monotonically non-increasing.
    """

    sites = np.asarray(points, dtype=float)
    if sites.ndim != 2 or sites.shape[1] != 2 or len(sites) == 0:
        raise ValueError("points must be a non-empty (n, 2) array")
    if not np.isfinite(sites).all() or np.any((sites < 0.0) | (sites > 1.0)):
        raise ValueError("points must be finite and inside the unit square")
    if iterations < 0 or resolution < 2:
        raise ValueError("iterations must be non-negative and resolution at least two")

    axis = (np.arange(resolution, dtype=float) + 0.5) / resolution
    x, y = np.meshgrid(axis, axis, indexing="xy")
    samples = np.column_stack((x.ravel(), y.ravel()))
    sites = sites.copy()
    energy, labels = _sampled_energy(samples, sites)
    history = [energy]
    for _ in range(iterations):
        updated = sites.copy()
        for index in range(len(sites)):
            cell = samples[labels == index]
            if len(cell):
                updated[index] = cell.mean(axis=0)
        sites = np.clip(updated, 0.0, 1.0)
        energy, labels = _sampled_energy(samples, sites)
        history.append(energy)
    return sites, history
