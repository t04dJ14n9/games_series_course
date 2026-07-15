"""Tetrahedral Saint Venant--Kirchhoff elasticity reference."""

from __future__ import annotations

import numpy as np


def edge_matrix(vertices: np.ndarray) -> np.ndarray:
    vertices = np.asarray(vertices, dtype=float)
    if vertices.shape != (4, 3):
        raise ValueError("one tetrahedron requires four 3D vertices")
    return np.column_stack(
        (vertices[1] - vertices[0], vertices[2] - vertices[0], vertices[3] - vertices[0])
    )


def stvk_energy_forces(
    positions: np.ndarray,
    rest_positions: np.ndarray,
    lame_lambda: float,
    lame_mu: float,
) -> tuple[float, np.ndarray]:
    positions = np.asarray(positions, dtype=float)
    rest_positions = np.asarray(rest_positions, dtype=float)
    deformation = edge_matrix(positions)
    rest_matrix = edge_matrix(rest_positions)
    determinant = float(np.linalg.det(rest_matrix))
    if abs(determinant) <= 1e-14:
        raise ValueError("degenerate rest tetrahedron")
    inverse_rest = np.linalg.inv(rest_matrix)
    gradient = deformation @ inverse_rest
    strain = 0.5 * (gradient.T @ gradient - np.eye(3))
    trace = float(np.trace(strain))
    density = float(lame_mu) * float(np.sum(strain * strain)) + 0.5 * float(
        lame_lambda
    ) * trace * trace
    volume = abs(determinant) / 6.0
    energy = volume * density
    stress = gradient @ (2.0 * float(lame_mu) * strain + float(lame_lambda) * trace * np.eye(3))
    shape_gradient = volume * stress @ inverse_rest.T
    forces = np.zeros((4, 3), dtype=float)
    forces[1] = -shape_gradient[:, 0]
    forces[2] = -shape_gradient[:, 1]
    forces[3] = -shape_gradient[:, 2]
    forces[0] = -(forces[1] + forces[2] + forces[3])
    return float(energy), forces


def explicit_step(
    positions: np.ndarray,
    velocities: np.ndarray,
    *,
    tetrahedra: np.ndarray,
    rest_positions: np.ndarray,
    masses: np.ndarray,
    dt: float,
    lame_lambda: float,
    lame_mu: float,
    gravity: np.ndarray,
    damping: float,
    floor_y: float,
    smoothing: float,
) -> tuple[np.ndarray, np.ndarray, dict[str, float]]:
    positions = np.asarray(positions, dtype=float).copy()
    velocities = np.asarray(velocities, dtype=float).copy()
    tetrahedra = np.asarray(tetrahedra, dtype=int)
    rest_positions = np.asarray(rest_positions, dtype=float)
    masses = np.asarray(masses, dtype=float)
    if np.any(masses <= 0.0):
        raise ValueError("all masses must be positive")
    forces = masses[:, None] * np.asarray(gravity, dtype=float)[None, :]
    elastic_energy = 0.0
    for tetrahedron in tetrahedra:
        energy, local_forces = stvk_energy_forces(
            positions[tetrahedron],
            rest_positions[tetrahedron],
            lame_lambda,
            lame_mu,
        )
        elastic_energy += energy
        np.add.at(forces, tetrahedron, local_forces)
    velocities += dt * forces / masses[:, None]
    velocities *= float(damping)
    if smoothing > 0.0:
        # Lab 3 asks for topology-free *neighbor* smoothing: recover the
        # neighborhood directly from each tetrahedron rather than blending all
        # vertices toward a global mean.  Accumulate from an immutable snapshot
        # so the update is Jacobi and independent of tetrahedron traversal order.
        source_velocity = velocities.copy()
        neighbor_sum = np.zeros_like(source_velocity)
        neighbor_count = np.zeros(len(source_velocity), dtype=int)
        for tetrahedron in tetrahedra:
            for local, vertex in enumerate(tetrahedron):
                for neighbor_local, neighbor in enumerate(tetrahedron):
                    if neighbor_local == local:
                        continue
                    neighbor_sum[vertex] += source_velocity[neighbor]
                    neighbor_count[vertex] += 1
        connected = neighbor_count > 0
        velocities[connected] = (
            (1.0 - float(smoothing)) * source_velocity[connected]
            + float(smoothing)
            * neighbor_sum[connected]
            / neighbor_count[connected, None]
        )
    positions += dt * velocities
    below = positions[:, 1] < float(floor_y)
    if np.any(below):
        positions[below, 1] = float(floor_y)
        velocities[below, 1] = np.maximum(velocities[below, 1], 0.0)
        velocities[below, [0, 2]] *= 0.8
    kinetic = 0.5 * float(np.sum(masses[:, None] * velocities * velocities))
    metrics = {
        "elastic_energy": float(elastic_energy),
        "kinetic_energy": kinetic,
        "total_energy": float(elastic_energy + kinetic),
    }
    return positions, velocities, metrics
