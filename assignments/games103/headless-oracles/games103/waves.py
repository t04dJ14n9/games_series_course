"""Damped shallow waves and masked pressure coupling."""

from __future__ import annotations

import numpy as np


def _neumann_laplacian(field: np.ndarray) -> np.ndarray:
    field = np.asarray(field, dtype=float)
    padded = np.pad(field, 1, mode="edge")
    return (
        padded[:-2, 1:-1]
        + padded[2:, 1:-1]
        + padded[1:-1, :-2]
        + padded[1:-1, 2:]
        - 4.0 * field
    )


def _zero_laplacian(field: np.ndarray) -> np.ndarray:
    """Return the standard five-point Laplacian with zero exterior values."""

    field = np.asarray(field, dtype=float)
    padded = np.pad(field, 1, mode="constant")
    return (
        padded[:-2, 1:-1]
        + padded[2:, 1:-1]
        + padded[1:-1, :-2]
        + padded[1:-1, 2:]
        - 4.0 * field
    )


def _masked_positive_laplacian(field: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Apply ``-L`` inside ``mask`` with zero values just outside the mask.

    At the outer water-grid boundary only existing grid neighbors contribute,
    matching the Unity starter's masked operator.  Every returned value outside
    the solvable region is exactly zero, so CG residuals and directions cannot
    leak out of the obstacle mask.
    """

    field = np.asarray(field, dtype=float)
    mask = np.asarray(mask, dtype=bool)
    result = np.zeros_like(field)
    rows, columns = field.shape
    for row, column in np.argwhere(mask):
        value = 0.0
        for neighbor_row, neighbor_column in (
            (row - 1, column),
            (row + 1, column),
            (row, column - 1),
            (row, column + 1),
        ):
            if 0 <= neighbor_row < rows and 0 <= neighbor_column < columns:
                value += field[row, column]
                if mask[neighbor_row, neighbor_column]:
                    value -= field[neighbor_row, neighbor_column]
        result[row, column] = value
    return result


def add_zero_volume_drop(
    height: np.ndarray, *, row: int, column: int, amplitude: float
) -> np.ndarray:
    result = np.asarray(height, dtype=float).copy()
    if not (0 <= row < result.shape[0] and 0 <= column < result.shape[1]):
        raise IndexError("drop coordinate outside height field")
    neighbors: list[tuple[int, int]] = []
    for delta_row in (-1, 0, 1):
        for delta_column in (-1, 0, 1):
            candidate = row + delta_row, column + delta_column
            if candidate == (row, column):
                continue
            if 0 <= candidate[0] < result.shape[0] and 0 <= candidate[1] < result.shape[1]:
                neighbors.append(candidate)
    if not neighbors:
        raise ValueError("a one-cell grid cannot contain a zero-volume drop")
    result[row, column] += float(amplitude)
    compensation = float(amplitude) / len(neighbors)
    for neighbor in neighbors:
        result[neighbor] -= compensation
    return result


def shallow_wave_step(
    current: np.ndarray,
    previous: np.ndarray,
    *,
    damping: float,
    rate: float,
) -> np.ndarray:
    current = np.asarray(current, dtype=float)
    previous = np.asarray(previous, dtype=float)
    if current.shape != previous.shape:
        raise ValueError("current and previous fields must have the same shape")
    return current + float(damping) * (current - previous) + float(rate) * _neumann_laplacian(current)


def _conjugate_gradient(
    apply_matrix,
    right_hand_side: np.ndarray,
    tolerance: float,
    maximum_iterations: int,
) -> tuple[np.ndarray, float]:
    solution = np.zeros_like(right_hand_side, dtype=float)
    residual = right_hand_side - apply_matrix(solution)
    direction = residual.copy()
    residual_squared = float(np.sum(residual * residual))
    target = max(float(tolerance), 1e-15)
    if np.sqrt(residual_squared) <= target:
        return solution, np.sqrt(residual_squared)
    for _ in range(maximum_iterations):
        matrix_direction = apply_matrix(direction)
        denominator = float(np.sum(direction * matrix_direction))
        if abs(denominator) <= 1e-30:
            break
        alpha = residual_squared / denominator
        solution += alpha * direction
        residual -= alpha * matrix_direction
        new_residual_squared = float(np.sum(residual * residual))
        if np.sqrt(new_residual_squared) <= target:
            residual_squared = new_residual_squared
            break
        beta = new_residual_squared / residual_squared
        direction = residual + beta * direction
        residual_squared = new_residual_squared
    final_residual = float(np.linalg.norm(right_hand_side - apply_matrix(solution)))
    return solution, final_residual


def one_way_coupling(
    new_height: np.ndarray,
    low_height: np.ndarray,
    mask: np.ndarray,
    *,
    rate: float,
    gamma: float,
    tolerance: float,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Apply the handout's masked-Poisson one-way water coupling."""

    new_height = np.asarray(new_height, dtype=float)
    low_height = np.asarray(low_height, dtype=float)
    mask = np.asarray(mask, dtype=bool)
    if new_height.shape != low_height.shape or mask.shape != new_height.shape:
        raise ValueError("height and mask shapes must agree")
    if rate <= 0.0:
        raise ValueError("rate must be positive")
    right_hand_side = np.where(
        mask,
        (new_height - low_height) / float(rate),
        0.0,
    )

    def apply(field: np.ndarray) -> np.ndarray:
        return _masked_positive_laplacian(field, mask)

    pressure, residual = _conjugate_gradient(
        apply,
        right_hand_side,
        tolerance=float(tolerance),
        maximum_iterations=max(64, new_height.size * 2),
    )
    pressure[~mask] = 0.0
    coupled = new_height + float(rate) * _zero_laplacian(float(gamma) * pressure)
    return coupled, pressure, residual
