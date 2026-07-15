"""Implicit energy descent and position-based cloth constraints."""

from __future__ import annotations

import numpy as np


def _validate(
    positions: np.ndarray,
    edges: np.ndarray,
    rest_lengths: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(positions, dtype=float)
    e = np.asarray(edges, dtype=int)
    rest = np.asarray(rest_lengths, dtype=float)
    if x.ndim != 2 or x.shape[1] != 3:
        raise ValueError("positions must have shape (n, 3)")
    if e.ndim != 2 or e.shape[1] != 2 or len(e) != len(rest):
        raise ValueError("edges/rest_lengths shape mismatch")
    if np.any(rest <= 0.0):
        raise ValueError("rest lengths must be positive")
    return x, e, rest


def objective(
    positions: np.ndarray,
    predicted_positions: np.ndarray,
    edges: np.ndarray,
    rest_lengths: np.ndarray,
    masses: np.ndarray,
    dt: float,
    stiffness: float,
    gravity: np.ndarray,
) -> float:
    x, edges, rest = _validate(positions, edges, rest_lengths)
    predicted = np.asarray(predicted_positions, dtype=float)
    masses = np.asarray(masses, dtype=float)
    gravity = np.asarray(gravity, dtype=float)
    inertial = 0.5 * np.sum(masses[:, None] * (x - predicted) ** 2) / (dt * dt)
    potential = -np.sum(masses[:, None] * x * gravity[None, :])
    lengths = np.linalg.norm(x[edges[:, 0]] - x[edges[:, 1]], axis=1)
    elastic = 0.5 * float(stiffness) * np.sum((lengths - rest) ** 2)
    return float(inertial + potential + elastic)


def objective_gradient(
    positions: np.ndarray,
    predicted_positions: np.ndarray,
    edges: np.ndarray,
    rest_lengths: np.ndarray,
    masses: np.ndarray,
    dt: float,
    stiffness: float,
    gravity: np.ndarray,
) -> np.ndarray:
    x, edges, rest = _validate(positions, edges, rest_lengths)
    predicted = np.asarray(predicted_positions, dtype=float)
    masses = np.asarray(masses, dtype=float)
    gravity = np.asarray(gravity, dtype=float)
    gradient = masses[:, None] * (x - predicted) / (dt * dt)
    gradient -= masses[:, None] * gravity[None, :]
    for (left, right), rest_length in zip(edges, rest):
        delta = x[left] - x[right]
        length = float(np.linalg.norm(delta))
        if length <= 1e-15:
            continue
        spring_gradient = float(stiffness) * (length - rest_length) * delta / length
        gradient[left] += spring_gradient
        gradient[right] -= spring_gradient
    return gradient


def implicit_step(
    positions: np.ndarray,
    velocities: np.ndarray,
    edges: np.ndarray,
    rest_lengths: np.ndarray,
    masses: np.ndarray,
    pinned: np.ndarray,
    *,
    dt: float,
    stiffness: float,
    gravity: np.ndarray,
    damping: float,
    iterations: int,
    chebyshev_rho: float = 0.995,
) -> tuple[np.ndarray, np.ndarray]:
    """Advance cloth with the handout's diagonal implicit iteration.

    This deliberately follows lab 2 equations 1-3 instead of substituting a
    generic gradient-descent convergence method.  The initial velocity is
    damped before ``x_tilde`` is formed, every vertex uses the prescribed
    ``m/dt^2 + 4k`` diagonal, and successive candidates use the lecture's
    Chebyshev recurrence.
    """

    x0, edges, rest = _validate(positions, edges, rest_lengths)
    x0 = x0.copy()
    velocity = np.asarray(velocities, dtype=float).copy()
    masses = np.asarray(masses, dtype=float)
    pinned = np.asarray(pinned, dtype=bool)
    if velocity.shape != x0.shape or masses.shape != (len(x0),):
        raise ValueError("velocity/mass shapes must match positions")
    if pinned.shape != (len(x0),):
        raise ValueError("pinned shape must match positions")
    if dt <= 0.0 or np.any(masses <= 0.0):
        raise ValueError("dt and masses must be positive")
    if not 0.0 <= chebyshev_rho < 1.0:
        raise ValueError("Chebyshev rho must be in [0, 1)")

    velocity *= float(damping)
    velocity[pinned] = 0.0
    predicted = x0 + float(dt) * velocity
    predicted[pinned] = x0[pinned]
    x = predicted.copy()
    x[pinned] = x0[pinned]
    inverse_diagonal = 1.0 / (
        masses / (float(dt) * float(dt)) + 4.0 * float(stiffness)
    )
    previous_iteration = x.copy()
    omega = 1.0
    for iteration in range(int(iterations)):
        gradient = objective_gradient(
            x, predicted, edges, rest, masses, dt, stiffness, gravity
        )
        old_iteration = x.copy()
        if iteration == 1:
            omega = 2.0 / (2.0 - float(chebyshev_rho) ** 2)
        elif iteration > 1:
            omega = 4.0 / (
                4.0 - float(chebyshev_rho) ** 2 * omega
            )
        candidate = x - inverse_diagonal[:, None] * gradient
        if iteration == 0:
            x[~pinned] = candidate[~pinned]
        else:
            x[~pinned] = (
                omega * candidate[~pinned]
                + (1.0 - omega) * previous_iteration[~pinned]
            )
        x[pinned] = x0[pinned]
        previous_iteration = old_iteration

    velocity[~pinned] += (x[~pinned] - predicted[~pinned]) / float(dt)
    velocity[pinned] = 0.0
    return x, velocity


def pbd_step(
    positions: np.ndarray,
    velocities: np.ndarray,
    edges: np.ndarray,
    rest_lengths: np.ndarray,
    pinned: np.ndarray,
    *,
    dt: float,
    gravity: np.ndarray,
    damping: float,
    iterations: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Advance cloth with lab 2 equations 5-6 in Jacobi form."""

    x0, edges, rest = _validate(positions, edges, rest_lengths)
    x0 = x0.copy()
    velocity = np.asarray(velocities, dtype=float).copy()
    pinned = np.asarray(pinned, dtype=bool)
    if velocity.shape != x0.shape or pinned.shape != (len(x0),):
        raise ValueError("velocity/pinned shapes must match positions")
    if dt <= 0.0:
        raise ValueError("dt must be positive")

    velocity *= float(damping)
    velocity[~pinned] += float(dt) * np.asarray(gravity, dtype=float)
    velocity[pinned] = 0.0
    x = x0 + float(dt) * velocity
    x[pinned] = x0[pinned]
    for _ in range(int(iterations)):
        proposal_sum = np.zeros_like(x)
        counts = np.zeros(len(x), dtype=int)
        for (left, right), rest_length in zip(edges, rest):
            delta = x[left] - x[right]
            length = float(np.linalg.norm(delta))
            if length <= 1e-15:
                continue
            midpoint = 0.5 * (x[left] + x[right])
            half_rest = 0.5 * float(rest_length) * delta / length
            proposal_sum[left] += midpoint + half_rest
            proposal_sum[right] += midpoint - half_rest
            counts[left] += 1
            counts[right] += 1

        old_positions = x.copy()
        movable = (~pinned) & (counts > 0)
        projected = (
            0.2 * old_positions[movable] + proposal_sum[movable]
        ) / (0.2 + counts[movable, None])
        x[movable] = projected
        velocity[movable] += (
            projected - old_positions[movable]
        ) / float(dt)
        x[pinned] = x0[pinned]
        velocity[pinned] = 0.0
    return x, velocity


def project_sphere(
    positions: np.ndarray,
    velocities: np.ndarray,
    *,
    center: np.ndarray,
    radius: float,
    dt: float,
    pinned: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    original = np.asarray(positions, dtype=float)
    projected = original.copy()
    velocity = np.asarray(velocities, dtype=float).copy()
    center = np.asarray(center, dtype=float)
    pinned = np.asarray(pinned, dtype=bool)
    for index in range(len(projected)):
        if pinned[index]:
            continue
        delta = projected[index] - center
        distance = float(np.linalg.norm(delta))
        if distance < radius:
            direction = delta / distance if distance > 1e-15 else np.array([0.0, 1.0, 0.0])
            projected[index] = center + float(radius) * direction
            velocity[index] += (projected[index] - original[index]) / dt
    return projected, velocity
