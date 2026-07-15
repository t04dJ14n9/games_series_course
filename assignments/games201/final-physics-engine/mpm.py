"""Deterministic two-dimensional MLS-MPM reference implementation.

The update follows the course's ``mpm88.py`` structure but stores a full deformation
gradient and uses corotated elasticity. It deliberately favors clarity and replayable
evidence over vectorized opacity.
"""

from __future__ import annotations

import numpy as np


def _weights_from_local(local: float) -> np.ndarray:
    """Weights for ``local = grid_position - base`` in [0.5, 1.5)."""

    return np.array(
        [
            0.5 * (1.5 - local) ** 2,
            0.75 - (local - 1.0) ** 2,
            0.5 * (local - 0.5) ** 2,
        ],
        dtype=np.float64,
    )


def quadratic_bspline_weights(fraction: float) -> np.ndarray:
    """Return the three cardinal quadratic B-spline weights for a cell fraction.

    The stencil base moves at half a cell. Converting the conventional fraction to
    that local coordinate preserves both nonnegativity and partition of unity.
    """

    if not 0.0 <= fraction < 1.0:
        raise ValueError("fraction must lie in [0, 1)")
    local = fraction + 1.0 if fraction < 0.5 else fraction
    weights = _weights_from_local(local)
    # The analytic polynomial sums to one; normalization absorbs the final ulp and
    # makes the invariant explicit to callers.
    return weights / weights.sum()


def _stencil(position: np.ndarray, inverse_dx: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    grid_position = position * inverse_dx
    base = np.floor(grid_position - 0.5).astype(np.int64)
    local = grid_position - base
    return base, _weights_from_local(float(local[0])), _weights_from_local(float(local[1]))


def simulate_mls_mpm(
    *, seed: int, n_particles: int, steps: int, dt: float, grid_resolution: int
) -> dict[str, np.ndarray]:
    """Simulate a compact elastic body with P2G, grid update, and APIC-style G2P."""

    if n_particles <= 0 or steps < 0 or dt <= 0.0 or grid_resolution < 16:
        raise ValueError("invalid particle, step, time-step, or grid count")

    rng = np.random.default_rng(seed)
    dx = 1.0 / grid_resolution
    inverse_dx = float(grid_resolution)
    particle_volume = (0.5 * dx) ** 2
    particle_density = 1.0
    particle_mass = particle_volume * particle_density

    position = rng.uniform(0.28, 0.72, size=(n_particles, 2)).astype(np.float64)
    relative = position - 0.5
    velocity = np.column_stack(
        (0.45 - 0.7 * relative[:, 1], -0.25 + 0.7 * relative[:, 0])
    )
    affine = np.zeros((n_particles, 2, 2), dtype=np.float64)
    deformation = np.repeat(np.eye(2, dtype=np.float64)[None, :, :], n_particles, axis=0)

    positions = np.empty((steps + 1, n_particles, 2), dtype=np.float64)
    velocities = np.empty_like(positions)
    deformation_history = np.empty((steps + 1, n_particles, 2, 2), dtype=np.float64)
    total_mass = np.empty(steps + 1, dtype=np.float64)
    kinetic_energy = np.empty(steps + 1, dtype=np.float64)
    expected_mass = n_particles * particle_mass

    youngs_modulus, poisson = 60.0, 0.2
    shear = youngs_modulus / (2.0 * (1.0 + poisson))
    lame = youngs_modulus * poisson / ((1.0 + poisson) * (1.0 - 2.0 * poisson))
    identity = np.eye(2, dtype=np.float64)

    for frame in range(steps + 1):
        positions[frame] = position
        velocities[frame] = velocity
        deformation_history[frame] = deformation
        if frame == 0:
            total_mass[frame] = expected_mass
        kinetic_energy[frame] = 0.5 * particle_mass * float(np.sum(velocity * velocity))
        if frame == steps:
            break

        grid_mass = np.zeros((grid_resolution, grid_resolution), dtype=np.float64)
        grid_momentum = np.zeros((grid_resolution, grid_resolution, 2), dtype=np.float64)

        # Particle-to-grid: transfer mass, linear momentum, elastic stress, and the
        # local affine velocity field C to a quadratic B-spline stencil.
        for particle in range(n_particles):
            base, wx, wy = _stencil(position[particle], inverse_dx)
            local = position[particle] * inverse_dx - base
            left, _, right_t = np.linalg.svd(deformation[particle])
            rotation = left @ right_t
            jacobian = float(np.linalg.det(deformation[particle]))
            stress = (
                2.0 * shear * (deformation[particle] - rotation) @ deformation[particle].T
                + lame * jacobian * (jacobian - 1.0) * identity
            )
            stress_term = -dt * particle_volume * 4.0 * inverse_dx * inverse_dx * stress
            apic = stress_term + particle_mass * affine[particle]
            for i in range(3):
                for j in range(3):
                    node = base + np.array([i, j])
                    if np.any(node < 0) or np.any(node >= grid_resolution):
                        continue
                    weight = wx[i] * wy[j]
                    displacement = (np.array([i, j], dtype=np.float64) - local) * dx
                    grid_mass[node[0], node[1]] += weight * particle_mass
                    grid_momentum[node[0], node[1]] += weight * (
                        particle_mass * velocity[particle] + apic @ displacement
                    )

        total_mass[frame + 1] = float(grid_mass.sum())
        grid_velocity = np.zeros_like(grid_momentum)
        active = grid_mass > 0.0
        grid_velocity[active] = grid_momentum[active] / grid_mass[active, None]
        vertical_velocity = grid_velocity[:, :, 1]
        vertical_velocity[active] -= dt * 9.81
        boundary_width = 3
        for i in range(grid_resolution):
            for j in range(grid_resolution):
                if not active[i, j]:
                    continue
                if i < boundary_width and grid_velocity[i, j, 0] < 0.0:
                    grid_velocity[i, j, 0] = 0.0
                if i >= grid_resolution - boundary_width and grid_velocity[i, j, 0] > 0.0:
                    grid_velocity[i, j, 0] = 0.0
                if j < boundary_width and grid_velocity[i, j, 1] < 0.0:
                    grid_velocity[i, j, 1] = 0.0
                if j >= grid_resolution - boundary_width and grid_velocity[i, j, 1] > 0.0:
                    grid_velocity[i, j, 1] = 0.0

        # Grid-to-particle: interpolate velocity and its affine gradient, then evolve
        # both position and the material deformation gradient F.
        for particle in range(n_particles):
            base, wx, wy = _stencil(position[particle], inverse_dx)
            local = position[particle] * inverse_dx - base
            new_velocity = np.zeros(2, dtype=np.float64)
            new_affine = np.zeros((2, 2), dtype=np.float64)
            for i in range(3):
                for j in range(3):
                    node = base + np.array([i, j])
                    if np.any(node < 0) or np.any(node >= grid_resolution):
                        continue
                    weight = wx[i] * wy[j]
                    node_velocity = grid_velocity[node[0], node[1]]
                    grid_offset = np.array([i, j], dtype=np.float64) - local
                    new_velocity += weight * node_velocity
                    new_affine += 4.0 * inverse_dx * weight * np.outer(node_velocity, grid_offset)
            velocity[particle] = new_velocity
            affine[particle] = new_affine
            deformation[particle] = (identity + dt * new_affine) @ deformation[particle]
            position[particle] += dt * new_velocity

        # This branch is inactive for the acceptance fixture, but prevents undefined
        # memory access for callers that start a body near the boundary.
        for axis in range(2):
            lower = position[:, axis] < 0.02
            upper = position[:, axis] > 0.98
            position[lower, axis] = 0.02
            position[upper, axis] = 0.98
            velocity[lower & (velocity[:, axis] < 0.0), axis] *= -0.2
            velocity[upper & (velocity[:, axis] > 0.0), axis] *= -0.2

    return {
        "positions": positions,
        "velocities": velocities,
        "deformation_gradients": deformation_history,
        "total_mass": total_mass,
        "kinetic_energy": kinetic_energy,
    }
