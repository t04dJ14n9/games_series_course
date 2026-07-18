"""Portable reference implementation for the GAMES201 topology assignment.

The solver uses bilinear quadrilateral (Q4) finite elements, SIMP interpolation,
the assignment's density-weighted sensitivity filter, and optimality criteria.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve


def optimality_criteria(
    density: np.ndarray,
    sensitivity: np.ndarray,
    *,
    volume_fraction: float,
    minimum_density: float = 0.01,
    change_limit: float = 0.2,
) -> np.ndarray:
    """Apply the OC square-root update under bounds, move, and volume limits.

    ``sensitivity`` is the positive compliance benefit ``-dc/dx``. A larger value
    therefore receives more material, matching the supplied C++ assignment.
    """

    x = np.asarray(density, dtype=np.float64)
    benefit = np.asarray(sensitivity, dtype=np.float64)
    if x.shape != benefit.shape or x.ndim != 2:
        raise ValueError("density and sensitivity must be equally shaped 2-D arrays")
    if not (0.0 < minimum_density <= volume_fraction <= 1.0):
        raise ValueError("require 0 < minimum_density <= volume_fraction <= 1")
    if change_limit <= 0.0:
        raise ValueError("change_limit must be positive")
    benefit = np.maximum(benefit, np.finfo(np.float64).tiny)
    lower_bound = np.maximum(minimum_density, x - change_limit)
    upper_bound = np.minimum(1.0, x + change_limit)
    target = volume_fraction * x.size
    if target < lower_bound.sum() - 1e-12 or target > upper_bound.sum() + 1e-12:
        raise ValueError("requested volume is infeasible under the move limit")

    def candidate(multiplier: float) -> np.ndarray:
        return np.clip(x * np.sqrt(benefit / multiplier), lower_bound, upper_bound)

    low = np.finfo(np.float64).tiny
    high = max(float(np.max(benefit)), 1.0)
    while candidate(high).sum() > target:
        high *= 2.0
    for _ in range(160):
        middle = 0.5 * (low + high)
        trial = candidate(middle)
        if trial.sum() > target:
            low = middle
        else:
            high = middle
    updated = candidate(0.5 * (low + high))

    # The bisection already reaches machine precision. Correct its final summation
    # residue without violating ranking or move bounds so volume is an observable
    # invariant rather than a tolerance accident.
    residue = target - float(updated.sum())
    if abs(residue) > 2e-14:
        room = upper_bound - updated if residue > 0.0 else updated - lower_bound
        eligible = room > 1e-14
        if np.any(eligible):
            correction = min(1.0, abs(residue) / float(room[eligible].sum()))
            updated[eligible] += np.sign(residue) * correction * room[eligible]
    return updated


def sensitivity_filter(
    sensitivity: np.ndarray, density: np.ndarray, radius: float
) -> np.ndarray:
    """Density-weighted cone filter from the supplied assignment handout."""

    values = np.asarray(sensitivity, dtype=np.float64)
    x = np.asarray(density, dtype=np.float64)
    if values.shape != x.shape or values.ndim != 2:
        raise ValueError("sensitivity and density must be equally shaped 2-D arrays")
    if radius <= 0.0:
        return values.copy()
    ny, nx = values.shape
    reach = int(np.ceil(radius))
    filtered = np.empty_like(values)
    for y in range(ny):
        for column in range(nx):
            numerator = 0.0
            denominator = 0.0
            for dy in range(-reach, reach + 1):
                yy = y + dy
                if yy < 0 or yy >= ny:
                    continue
                for dx in range(-reach, reach + 1):
                    xx = column + dx
                    if xx < 0 or xx >= nx:
                        continue
                    weight = max(0.0, radius - float(np.hypot(dx, dy)))
                    if weight == 0.0:
                        continue
                    weighted_density = weight * x[yy, xx]
                    numerator += weighted_density * values[yy, xx]
                    denominator += weighted_density
            filtered[y, column] = numerator / denominator if denominator > 0.0 else values[y, column]
    return filtered


def boundary_conditions(nx: int, ny: int, boundary: str) -> dict[str, np.ndarray]:
    """Return the exact MBB, cantilever, or bridge constraints from the handout."""

    if nx <= 0 or ny <= 0:
        raise ValueError("mesh dimensions must be positive")
    fixed = np.zeros((nx + 1, ny + 1, 2), dtype=bool)
    loads = np.zeros((nx + 1, ny + 1, 2), dtype=np.float64)
    mode = boundary.lower()
    if mode == "mbb":
        fixed[0, :, 0] = True
        fixed[nx, 0, 1] = True
        loads[0, ny, 1] = -1.0
    elif mode == "cantilever":
        fixed[0, 0, :] = True
        fixed[0, ny, :] = True
        loads[nx, ny // 2, 1] = -1.0
    elif mode == "bridge":
        fixed[0, 0, :] = True
        fixed[nx, 0, :] = True
        loads[:, ny, 1] = -1.0
    else:
        raise ValueError("boundary must be 'mbb', 'cantilever', or 'bridge'")
    return {"fixed": fixed, "loads": loads}


@lru_cache(maxsize=1)
def _element_stiffness_cached() -> np.ndarray:
    """Integrate a unit-square Q4 plane-stress element with 2x2 Gauss points."""

    poisson = 0.3
    constitutive = np.array(
        [[1.0, poisson, 0.0], [poisson, 1.0, 0.0], [0.0, 0.0, (1.0 - poisson) / 2.0]],
        dtype=np.float64,
    ) / (1.0 - poisson * poisson)
    stiffness = np.zeros((8, 8), dtype=np.float64)
    coordinates = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    point = 1.0 / np.sqrt(3.0)
    for xi in (-point, point):
        for eta in (-point, point):
            derivatives = 0.25 * np.array(
                [
                    [-(1.0 - eta), -(1.0 - xi)],
                    [+(1.0 - eta), -(1.0 + xi)],
                    [+(1.0 + eta), +(1.0 + xi)],
                    [-(1.0 + eta), +(1.0 - xi)],
                ]
            )
            jacobian = derivatives.T @ coordinates
            spatial = derivatives @ np.linalg.inv(jacobian)
            strain = np.zeros((3, 8), dtype=np.float64)
            for node in range(4):
                strain[0, 2 * node] = spatial[node, 0]
                strain[1, 2 * node + 1] = spatial[node, 1]
                strain[2, 2 * node] = spatial[node, 1]
                strain[2, 2 * node + 1] = spatial[node, 0]
            stiffness += strain.T @ constitutive @ strain * np.linalg.det(jacobian)
    return 0.5 * (stiffness + stiffness.T)


def element_stiffness() -> np.ndarray:
    """Return a defensive copy of the symmetric Q4 element matrix."""

    return _element_stiffness_cached().copy()


def _element_dofs(nx: int, ny: int) -> np.ndarray:
    rows: list[list[int]] = []
    node_stride = ny + 1
    for y in range(ny):
        for x in range(nx):
            nodes = (
                x * node_stride + y,
                (x + 1) * node_stride + y,
                (x + 1) * node_stride + y + 1,
                x * node_stride + y + 1,
            )
            rows.append([degree for node in nodes for degree in (2 * node, 2 * node + 1)])
    return np.asarray(rows, dtype=np.int64)


def solve_topology(
    *,
    nx: int,
    ny: int,
    volume_fraction: float,
    penalty: float,
    filter_radius: float,
    iterations: int,
    boundary: str,
) -> dict[str, np.ndarray]:
    """Run deterministic compliance minimization on a structured Q4 mesh."""

    if nx <= 1 or ny <= 1 or iterations <= 0 or penalty <= 0.0:
        raise ValueError("mesh, iterations, and penalty must be positive")
    if not 0.01 <= volume_fraction <= 1.0:
        raise ValueError("volume_fraction must be in [0.01, 1]")

    density = np.full((ny, nx), volume_fraction, dtype=np.float64)
    ke = element_stiffness()
    edof = _element_dofs(nx, ny)
    dof_count = 2 * (nx + 1) * (ny + 1)
    row_indices = np.repeat(edof, 8, axis=1).ravel()
    column_indices = np.tile(edof, (1, 8)).ravel()
    conditions = boundary_conditions(nx, ny, boundary)

    force = np.zeros(dof_count, dtype=np.float64)
    for x, y, axis in np.argwhere(conditions["loads"] != 0.0):
        node = int(x) * (ny + 1) + int(y)
        force[2 * node + int(axis)] = conditions["loads"][x, y, axis]
    fixed_dofs = []
    for x, y, axis in np.argwhere(conditions["fixed"]):
        fixed_dofs.append(2 * (int(x) * (ny + 1) + int(y)) + int(axis))
    free = np.setdiff1d(np.arange(dof_count), np.asarray(fixed_dofs, dtype=np.int64))

    objective_history = np.empty(iterations, dtype=np.float64)
    volume_history = np.empty(iterations, dtype=np.float64)
    e_min, e_max = 1e-9, 1.0
    displacement = np.zeros(dof_count, dtype=np.float64)

    for iteration in range(iterations):
        modulus = e_min + density.ravel() ** penalty * (e_max - e_min)
        coefficients = (modulus[:, None] * ke.ravel()[None, :]).ravel()
        global_stiffness = coo_matrix(
            (coefficients, (row_indices, column_indices)),
            shape=(dof_count, dof_count),
        ).tocsc()
        global_stiffness = 0.5 * (global_stiffness + global_stiffness.T)
        displacement.fill(0.0)
        displacement[free] = spsolve(global_stiffness[free][:, free], force[free])

        element_u = displacement[edof]
        element_energy = np.einsum("ei,ij,ej->e", element_u, ke, element_u).reshape(ny, nx)
        objective_history[iteration] = float(np.sum((e_min + density**penalty * (e_max - e_min)) * element_energy))
        benefit = penalty * (e_max - e_min) * density ** (penalty - 1.0) * element_energy
        filtered = sensitivity_filter(benefit, density, filter_radius)
        density = optimality_criteria(
            density,
            filtered,
            volume_fraction=volume_fraction,
            minimum_density=0.01,
            change_limit=0.2,
        )
        volume_history[iteration] = float(np.mean(density))

    return {
        "density": density,
        "objective_history": objective_history,
        "volume_history": volume_history,
        "displacement": displacement,
    }
