"""Deterministic reference for the GAMES201 Taichi warm-up.

The native Taichi application lives in :mod:`taichi_app`; this NumPy lane makes the
elastic-wall dynamics independently testable and replayable on every platform.
"""

from __future__ import annotations

import numpy as np


def simulate_bouncing_particles(
    *, seed: int, n_particles: int, steps: int, dt: float
) -> dict[str, np.ndarray]:
    """Advance free particles inside a unit box with perfectly elastic walls.

    A fixed seed owns initialization, while the update contains no random state.
    With no forces and restitution one, reflection only changes a velocity sign, so
    kinetic energy is conserved to floating-point roundoff.
    """

    if n_particles <= 0 or steps < 0 or dt <= 0.0:
        raise ValueError("n_particles and dt must be positive; steps must be nonnegative")

    rng = np.random.default_rng(seed)
    position = rng.uniform(0.04, 0.96, size=(n_particles, 2)).astype(np.float64)
    direction = rng.uniform(0.0, 2.0 * np.pi, size=n_particles)
    speed = rng.uniform(0.35, 1.15, size=n_particles)
    velocity = np.column_stack((np.cos(direction), np.sin(direction))) * speed[:, None]

    positions = np.empty((steps + 1, n_particles, 2), dtype=np.float64)
    velocities = np.empty_like(positions)
    kinetic_energy = np.empty(steps + 1, dtype=np.float64)

    for frame in range(steps + 1):
        positions[frame] = position
        velocities[frame] = velocity
        kinetic_energy[frame] = 0.5 * np.sum(velocity * velocity)
        if frame == steps:
            break

        position = position + dt * velocity
        # The loop handles an intentionally extreme caller whose displacement crosses
        # more than one wall in a single fixed step.
        while np.any((position < 0.0) | (position > 1.0)):
            lower = position < 0.0
            position[lower] = -position[lower]
            velocity[lower] = -velocity[lower]
            upper = position > 1.0
            position[upper] = 2.0 - position[upper]
            velocity[upper] = -velocity[upper]

    return {
        "positions": positions,
        "velocities": velocities,
        "kinetic_energy": kinetic_energy,
    }
