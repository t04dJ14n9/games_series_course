"""Function fitting algorithms for GAMES102 homeworks 1 and 2."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


FloatArray = NDArray[np.float64]


def _samples(x: ArrayLike, y: ArrayLike) -> tuple[FloatArray, FloatArray]:
    """Return checked one-dimensional sample arrays."""

    xs = np.asarray(x, dtype=float)
    ys = np.asarray(y, dtype=float)
    if xs.ndim != 1 or ys.ndim != 1 or xs.shape != ys.shape:
        raise ValueError("x and y must be one-dimensional arrays of equal length")
    if len(xs) == 0 or not np.isfinite(xs).all() or not np.isfinite(ys).all():
        raise ValueError("samples must be non-empty and finite")
    return xs, ys


def polynomial_interpolate(x: ArrayLike, y: ArrayLike) -> FloatArray:
    """Interpolate samples in the monomial basis.

    Coefficients are returned in increasing degree order so the result can be
    evaluated directly with :func:`numpy.polynomial.polynomial.polyval`.
    """

    xs, ys = _samples(x, y)
    if len(np.unique(xs)) != len(xs):
        raise ValueError("interpolation abscissae must be distinct")
    vandermonde = np.vander(xs, N=len(xs), increasing=True)
    return np.linalg.solve(vandermonde, ys)


def evaluate_polynomial(coefficients: ArrayLike, x: ArrayLike) -> FloatArray:
    """Evaluate increasing-order polynomial coefficients at ``x``."""

    return np.polynomial.polynomial.polyval(
        np.asarray(x, dtype=float), np.asarray(coefficients, dtype=float)
    )


def _gaussian_matrix(x: FloatArray, centers: FloatArray, sigma: float) -> FloatArray:
    if sigma <= 0 or not np.isfinite(sigma):
        raise ValueError("sigma must be positive and finite")
    distances = x[:, None] - centers[None, :]
    return np.exp(-0.5 * (distances / sigma) ** 2)


def gaussian_interpolate(
    x: ArrayLike, y: ArrayLike, sigma: float = 1.0
) -> FloatArray:
    """Interpolate with a constant plus Gaussian bases centered at samples.

    The course specification leaves one more unknown than interpolation
    equations.  The minimum-norm solution is the deterministic extra
    constraint used here.
    """

    xs, ys = _samples(x, y)
    if len(np.unique(xs)) != len(xs):
        raise ValueError("interpolation abscissae must be distinct")
    design = np.column_stack((np.ones(len(xs)), _gaussian_matrix(xs, xs, sigma)))
    coefficients, *_ = np.linalg.lstsq(design, ys, rcond=None)
    return coefficients


def evaluate_gaussian(
    coefficients: ArrayLike,
    x: ArrayLike,
    centers: ArrayLike,
    sigma: float = 1.0,
) -> FloatArray:
    """Evaluate a constant-plus-Gaussian basis expansion."""

    query = np.asarray(x, dtype=float)
    if query.ndim == 0:
        query = query.reshape(1)
    basis_centers = np.asarray(centers, dtype=float)
    weights = np.asarray(coefficients, dtype=float)
    if weights.shape != (len(basis_centers) + 1,):
        raise ValueError("expected one bias and one weight per Gaussian center")
    return weights[0] + _gaussian_matrix(query, basis_centers, sigma) @ weights[1:]


def polynomial_fit(
    x: ArrayLike,
    y: ArrayLike,
    degree: int,
    ridge: float = 0.0,
) -> FloatArray:
    """Fit a polynomial by least squares or intercept-free ridge regression."""

    xs, ys = _samples(x, y)
    if degree < 0 or degree >= len(xs):
        raise ValueError("degree must be between zero and sample_count - 1")
    if ridge < 0 or not np.isfinite(ridge):
        raise ValueError("ridge must be non-negative and finite")
    design = np.vander(xs, N=degree + 1, increasing=True)
    normal = design.T @ design
    penalty = np.eye(degree + 1)
    penalty[0, 0] = 0.0
    return np.linalg.solve(normal + ridge * penalty, design.T @ ys)


@dataclass(frozen=True)
class RBFNetwork:
    """A one-hidden-layer Gaussian RBF regression network."""

    centers: FloatArray
    width: float
    coefficients: FloatArray


def fit_rbf_network(
    x: ArrayLike,
    y: ArrayLike,
    centers: int | ArrayLike,
    width: float,
    regularization: float = 0.0,
) -> RBFNetwork:
    """Fit Gaussian hidden units and a linear output layer in closed form."""

    xs, ys = _samples(x, y)
    if isinstance(centers, (int, np.integer)):
        if centers < 1:
            raise ValueError("centers must be positive")
        basis_centers = np.linspace(xs.min(), xs.max(), int(centers))
    else:
        basis_centers = np.asarray(centers, dtype=float)
        if basis_centers.ndim != 1 or len(basis_centers) == 0:
            raise ValueError("center locations must be a non-empty vector")
    if regularization < 0 or not np.isfinite(regularization):
        raise ValueError("regularization must be non-negative and finite")

    hidden = _gaussian_matrix(xs, basis_centers, width)
    # The affine skip connection makes broad trends inexpensive while the RBF
    # units model local detail.  Only RBF weights are regularized.
    design = np.column_stack((np.ones(len(xs)), xs, hidden))
    penalty = np.eye(design.shape[1])
    penalty[:2, :2] = 0.0
    coefficients = np.linalg.solve(
        design.T @ design + regularization * penalty, design.T @ ys
    )
    return RBFNetwork(basis_centers, float(width), coefficients)


def predict_rbf_network(model: RBFNetwork, x: ArrayLike) -> FloatArray:
    """Evaluate an :class:`RBFNetwork`."""

    query = np.asarray(x, dtype=float)
    if query.ndim == 0:
        query = query.reshape(1)
    hidden = _gaussian_matrix(query, model.centers, model.width)
    design = np.column_stack((np.ones(len(query)), query, hidden))
    return design @ model.coefficients
