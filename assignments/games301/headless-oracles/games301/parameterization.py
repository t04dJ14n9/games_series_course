"""Numerical references for the four public GAMES301 assignments."""

from __future__ import annotations

import math

import numpy as np


def _mesh(vertices, faces):
    points = np.asarray(vertices, dtype=np.float64)
    triangles = np.asarray(faces, dtype=np.int64)
    if points.ndim != 2 or points.shape[1] != 3:
        raise ValueError("vertices must have shape [vertex, 3]")
    if triangles.ndim != 2 or triangles.shape[1] != 3:
        raise ValueError("faces must have shape [face, 3]")
    if not np.isfinite(points).all() or np.any(triangles < 0) or np.any(triangles >= len(points)):
        raise ValueError("invalid mesh values or indices")
    if np.any(triangles[:, 0] == triangles[:, 1]) or np.any(triangles[:, 1] == triangles[:, 2]) or np.any(triangles[:, 2] == triangles[:, 0]):
        raise ValueError("degenerate face indices")
    return points, triangles


def boundary_loop(faces):
    triangles = np.asarray(faces, dtype=np.int64)
    if triangles.ndim != 2 or triangles.shape[1] != 3:
        raise ValueError("faces must have shape [face, 3]")
    counts: dict[tuple[int, int], int] = {}
    oriented: list[tuple[int, int]] = []
    for face in triangles:
        for first, second in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            edge = (int(min(first, second)), int(max(first, second)))
            counts[edge] = counts.get(edge, 0) + 1
            oriented.append((int(first), int(second)))
    directed = [(first, second) for first, second in oriented if counts[(min(first, second), max(first, second))] == 1]
    if not directed:
        raise ValueError("mesh has no boundary")
    successors: dict[int, int] = {}
    for first, second in directed:
        if first in successors:
            raise ValueError("boundary is not a single consistently oriented loop")
        successors[first] = second
    start = min(successors)
    loop = [start]
    current = start
    while True:
        if current not in successors:
            raise ValueError("open or inconsistently oriented boundary")
        current = successors[current]
        if current == start:
            break
        if current in loop or len(loop) > len(directed):
            raise ValueError("boundary contains multiple loops")
        loop.append(current)
    if len(loop) != len(directed):
        raise ValueError("mesh contains more than one boundary component")
    return loop


def _adjacency(faces, vertex_count: int):
    adjacent = [set() for _ in range(vertex_count)]
    for first, second, third in faces:
        adjacent[first].update((int(second), int(third)))
        adjacent[second].update((int(first), int(third)))
        adjacent[third].update((int(first), int(second)))
    return adjacent


def _ordered_one_ring(faces: np.ndarray, vertex: int):
    ring_graph: dict[int, set[int]] = {}
    for face in faces:
        if vertex not in face:
            continue
        others = [int(item) for item in face if int(item) != vertex]
        if len(others) != 2:
            raise ValueError("invalid one-ring face")
        ring_graph.setdefault(others[0], set()).add(others[1])
        ring_graph.setdefault(others[1], set()).add(others[0])
    if not ring_graph or any(len(neighbors) != 2 for neighbors in ring_graph.values()):
        raise ValueError("mean-value weights require an interior manifold vertex")
    start = min(ring_graph)
    order = [start]
    previous = None
    current = start
    while len(order) < len(ring_graph):
        candidates = sorted(ring_graph[current] - ({previous} if previous is not None else set()))
        next_vertex = next((candidate for candidate in candidates if candidate not in order), None)
        if next_vertex is None:
            raise ValueError("broken one-ring cycle")
        previous, current = current, next_vertex
        order.append(current)
    if start not in ring_graph[current]:
        raise ValueError("one-ring does not close")
    return order


def floater_weights(vertices, faces, vertex: int):
    points, triangles = _mesh(vertices, faces)
    if vertex < 0 or vertex >= len(points):
        raise ValueError("vertex is out of range")
    neighbors = _ordered_one_ring(triangles, int(vertex))
    vectors = points[neighbors] - points[vertex]
    lengths = np.linalg.norm(vectors, axis=1)
    if np.any(lengths <= 1e-15):
        raise ValueError("coincident one-ring vertex")
    angles = []
    for index in range(len(neighbors)):
        left = vectors[index]
        right = vectors[(index + 1) % len(neighbors)]
        cosine = np.dot(left, right) / (lengths[index] * lengths[(index + 1) % len(neighbors)])
        angles.append(math.acos(float(np.clip(cosine, -1.0, 1.0))))
    raw = np.empty(len(neighbors), dtype=np.float64)
    for index in range(len(neighbors)):
        raw[index] = (
            math.tan(0.5 * angles[index - 1]) + math.tan(0.5 * angles[index])
        ) / lengths[index]
    if not np.isfinite(raw).all() or np.any(raw <= 0.0):
        raise ValueError("non-positive mean-value coordinate")
    return int(vertex), neighbors, raw / raw.sum()


def _boundary_coordinates(points: np.ndarray, loop: np.ndarray, shape: str):
    edges = points[np.roll(loop, -1)] - points[loop]
    lengths = np.linalg.norm(edges, axis=1)
    if np.any(lengths <= 1e-15):
        raise ValueError("degenerate boundary edge")
    cumulative = np.concatenate(([0.0], np.cumsum(lengths[:-1])))
    fraction = cumulative / lengths.sum()
    if shape == "circle":
        angle = 2.0 * math.pi * fraction
        return np.column_stack((np.cos(angle), np.sin(angle)))
    if shape == "rectangle":
        width, height = 1.6, 1.0
        perimeter = 2.0 * (width + height)
        distance = fraction * perimeter
        result = np.empty((len(loop), 2), dtype=np.float64)
        for index, value in enumerate(distance):
            if value < width:
                result[index] = (-width / 2.0 + value, -height / 2.0)
            elif value < width + height:
                result[index] = (width / 2.0, -height / 2.0 + value - width)
            elif value < 2.0 * width + height:
                result[index] = (width / 2.0 - (value - width - height), height / 2.0)
            else:
                result[index] = (-width / 2.0, height / 2.0 - (value - 2.0 * width - height))
        return result
    raise ValueError("boundary shape must be circle or rectangle")


def _weights_for_vertex(points, triangles, adjacent, vertex: int, mode: str):
    if mode == "uniform":
        neighbors = sorted(adjacent[vertex])
        weights = np.full(len(neighbors), 1.0 / len(neighbors), dtype=np.float64)
        return neighbors, weights
    if mode in {"floater", "mean_value", "mvc"}:
        _, neighbors, weights = floater_weights(points, triangles, vertex)
        return neighbors, np.asarray(weights)
    raise ValueError("weights must be uniform or floater")


def _harmonic_solve(points, triangles, boundary, boundary_uv, mode: str):
    count = len(points)
    boundary_set = set(int(item) for item in boundary)
    interior = [index for index in range(count) if index not in boundary_set]
    interior_index = {vertex: row for row, vertex in enumerate(interior)}
    adjacent = _adjacency(triangles, count)
    matrix = np.eye(len(interior), dtype=np.float64)
    right = np.zeros((len(interior), 2), dtype=np.float64)
    boundary_lookup = {int(vertex): boundary_uv[index] for index, vertex in enumerate(boundary)}
    for row, vertex in enumerate(interior):
        neighbors, weights = _weights_for_vertex(points, triangles, adjacent, vertex, mode)
        for neighbor, weight in zip(neighbors, weights):
            if neighbor in interior_index:
                matrix[row, interior_index[neighbor]] -= weight
            else:
                right[row] += weight * boundary_lookup[neighbor]
    solution = np.linalg.solve(matrix, right) if interior else np.empty((0, 2))
    uv = np.empty((count, 2), dtype=np.float64)
    uv[np.asarray(boundary, dtype=int)] = boundary_uv
    uv[np.asarray(interior, dtype=int)] = solution
    residual = matrix @ solution - right
    return uv, float(np.max(np.linalg.norm(residual, axis=1))) if len(interior) else 0.0


def tutte_parameterize(vertices, faces, *, weights="uniform", boundary_shape="circle"):
    points, triangles = _mesh(vertices, faces)
    boundary = np.asarray(boundary_loop(triangles), dtype=int)
    boundary_uv = _boundary_coordinates(points, boundary, boundary_shape)
    uv, _ = _harmonic_solve(points, triangles, boundary, boundary_uv, weights)
    return uv


def harmonic_residual(vertices, faces, uv, boundary):
    points, triangles = _mesh(vertices, faces)
    coordinates = np.asarray(uv, dtype=np.float64)
    boundary_set = set(int(item) for item in boundary)
    adjacent = _adjacency(triangles, len(points))
    residuals = []
    for mode in ("uniform", "floater"):
        maximum = 0.0
        for vertex in range(len(points)):
            if vertex in boundary_set:
                continue
            neighbors, weights = _weights_for_vertex(points, triangles, adjacent, vertex, mode)
            value = coordinates[vertex] - np.sum(weights[:, None] * coordinates[neighbors], axis=0)
            maximum = max(maximum, float(np.linalg.norm(value)))
        residuals.append(maximum)
    return min(residuals)


def _triangle_reference(points: np.ndarray, face: np.ndarray):
    first, second, third = points[face]
    edge_one = second - first
    edge_two = third - first
    length_one = float(np.linalg.norm(edge_one))
    normal = np.cross(edge_one, edge_two)
    double_area = float(np.linalg.norm(normal))
    if length_one <= 1e-15 or double_area <= 1e-15:
        raise ValueError("degenerate reference triangle")
    tangent_one = edge_one / length_one
    tangent_two = np.cross(normal / double_area, tangent_one)
    reference = np.array(
        [[length_one, float(np.dot(edge_two, tangent_one))], [0.0, float(np.dot(edge_two, tangent_two))]],
        dtype=np.float64,
    )
    return reference, 0.5 * double_area


def _signed_areas(uv, faces):
    first = uv[faces[:, 1]] - uv[faces[:, 0]]
    second = uv[faces[:, 2]] - uv[faces[:, 0]]
    return 0.5 * (first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0])


def symmetric_dirichlet_energy_gradient(vertices, faces, uv):
    points, triangles = _mesh(vertices, faces)
    coordinates = np.asarray(uv, dtype=np.float64)
    if coordinates.shape != (len(points), 2) or not np.isfinite(coordinates).all():
        raise ValueError("uv must have shape [vertex, 2]")
    energy = 0.0
    gradient = np.zeros_like(coordinates)
    for face in triangles:
        reference, area = _triangle_reference(points, face)
        inverse_reference = np.linalg.inv(reference)
        target = np.column_stack(
            (coordinates[face[1]] - coordinates[face[0]], coordinates[face[2]] - coordinates[face[0]])
        )
        jacobian = target @ inverse_reference
        determinant = float(np.linalg.det(jacobian))
        if abs(determinant) <= 1e-15:
            return float("inf"), np.full_like(coordinates, np.nan)
        inverse = np.linalg.inv(jacobian)
        energy += area * (float(np.sum(jacobian * jacobian)) + float(np.sum(inverse * inverse)))
        jacobian_gradient = 2.0 * area * (jacobian - inverse.T @ inverse @ inverse.T)
        target_gradient = jacobian_gradient @ inverse_reference.T
        first_gradient = target_gradient[:, 0]
        second_gradient = target_gradient[:, 1]
        gradient[face[1]] += first_gradient
        gradient[face[2]] += second_gradient
        gradient[face[0]] -= first_gradient + second_gradient
    boundary = np.asarray(boundary_loop(triangles), dtype=int)
    gradient[boundary] = 0.0
    return float(energy), gradient


def symmetric_dirichlet_energy(vertices, faces, uv):
    energy, _ = symmetric_dirichlet_energy_gradient(vertices, faces, uv)
    return energy


def _symmetric_dirichlet_jacobian_hessian(jacobian: np.ndarray, area: float):
    """Analytic 4x4 Hessian of one area-weighted SD element.

    The columns are directional derivatives of
    ``2 A (J - J^-T J^-1 J^-T)`` in row-major Jacobian coordinates.
    """
    inverse = np.linalg.inv(jacobian)
    inverse_transpose = inverse.T
    hessian = np.empty((4, 4), dtype=np.float64)
    for column in range(4):
        differential = np.zeros((2, 2), dtype=np.float64)
        differential.flat[column] = 1.0
        differential_gradient = 2.0 * area * (
            differential
            + inverse_transpose
            @ differential.T
            @ inverse_transpose
            @ inverse
            @ inverse_transpose
            + inverse_transpose
            @ inverse
            @ differential
            @ inverse
            @ inverse_transpose
            + inverse_transpose
            @ inverse
            @ inverse_transpose
            @ differential.T
            @ inverse_transpose
        )
        hessian[:, column] = differential_gradient.ravel()
    return 0.5 * (hessian + hessian.T)


def symmetric_dirichlet_projected_hessian(vertices, faces, uv, *, eigenvalue_floor=1e-8):
    """Assemble the per-element PSD-projected symmetric-Dirichlet Hessian.

    This follows the projected-Newton structure in the HW2 paper: compute the
    analytic element Hessian, diagonalize it, clamp its non-positive modes, and
    assemble the resulting quadratic model in vertex coordinates.
    """
    points, triangles = _mesh(vertices, faces)
    coordinates = np.asarray(uv, dtype=np.float64)
    if coordinates.shape != (len(points), 2) or not np.isfinite(coordinates).all():
        raise ValueError("uv must have shape [vertex, 2]")
    hessian = np.zeros((2 * len(points), 2 * len(points)), dtype=np.float64)
    for face in triangles:
        reference, area = _triangle_reference(points, face)
        inverse_reference = np.linalg.inv(reference)
        target = np.column_stack(
            (coordinates[face[1]] - coordinates[face[0]], coordinates[face[2]] - coordinates[face[0]])
        )
        jacobian = target @ inverse_reference
        if abs(float(np.linalg.det(jacobian))) <= 1e-15:
            raise ValueError("projected Hessian is undefined for a singular map")
        jacobian_hessian = _symmetric_dirichlet_jacobian_hessian(jacobian, area)
        eigenvalues, eigenvectors = np.linalg.eigh(jacobian_hessian)
        scale = max(1.0, float(np.max(np.abs(eigenvalues))))
        projected = (eigenvectors * np.maximum(eigenvalues, eigenvalue_floor * scale)) @ eigenvectors.T

        differential_map = np.empty((4, 6), dtype=np.float64)
        for local_vertex in range(3):
            for axis in range(2):
                differential_target = np.zeros((2, 2), dtype=np.float64)
                if local_vertex == 0:
                    differential_target[axis, :] = -1.0
                else:
                    differential_target[axis, local_vertex - 1] = 1.0
                differential_map[:, 2 * local_vertex + axis] = (
                    differential_target @ inverse_reference
                ).ravel()
        local_hessian = differential_map.T @ projected @ differential_map
        indices = np.asarray(
            [2 * int(vertex) + axis for vertex in face for axis in range(2)], dtype=int
        )
        hessian[np.ix_(indices, indices)] += local_hessian
    return 0.5 * (hessian + hessian.T)


def optimize_symmetric_dirichlet(vertices, faces, initial, *, max_iterations=80, gradient_tolerance=1e-8):
    points, triangles = _mesh(vertices, faces)
    uv = np.asarray(initial, dtype=np.float64).copy()
    energy, gradient = symmetric_dirichlet_energy_gradient(points, triangles, uv)
    history = [energy]
    boundary = set(boundary_loop(triangles))
    free_dofs = np.asarray(
        [2 * vertex + axis for vertex in range(len(points)) if vertex not in boundary for axis in range(2)],
        dtype=int,
    )
    direction_gradient_cosines = []
    newton_steps = 0
    for _ in range(int(max_iterations)):
        packed_gradient = gradient.ravel()
        free_gradient = packed_gradient[free_dofs]
        norm = float(np.linalg.norm(free_gradient))
        if norm <= gradient_tolerance:
            break
        hessian = symmetric_dirichlet_projected_hessian(points, triangles, uv)
        free_hessian = hessian[np.ix_(free_dofs, free_dofs)]
        regularization = 1e-10 * max(1.0, float(np.trace(free_hessian)) / max(len(free_dofs), 1))
        direction = np.zeros(2 * len(points), dtype=np.float64)
        try:
            free_direction = np.linalg.solve(
                free_hessian + regularization * np.eye(len(free_dofs)), -free_gradient
            )
        except np.linalg.LinAlgError:
            free_direction = -free_gradient
        slope = float(np.dot(free_gradient, free_direction))
        if not np.isfinite(free_direction).all() or slope >= -1e-12 * norm * max(
            float(np.linalg.norm(free_direction)), 1e-15
        ):
            free_direction = -free_gradient
            slope = -norm * norm
        else:
            newton_steps += 1
        direction[free_dofs] = free_direction
        direction_norm = float(np.linalg.norm(free_direction))
        direction_gradient_cosines.append(
            float(np.dot(free_direction, -free_gradient) / max(direction_norm * norm, 1e-30))
        )
        step = 1.0
        accepted = False
        for _ in range(40):
            candidate = uv + step * direction.reshape((-1, 2))
            if np.min(_signed_areas(candidate, triangles)) > 1e-10:
                candidate_energy, candidate_gradient = symmetric_dirichlet_energy_gradient(points, triangles, candidate)
                if candidate_energy <= energy + 1e-4 * step * slope:
                    uv, energy, gradient = candidate, candidate_energy, candidate_gradient
                    history.append(energy)
                    accepted = True
                    break
            step *= 0.5
        if not accepted:
            break
    return {
        "uv": uv,
        "energy_history": np.asarray(history),
        "method": "projected_newton",
        "newton_steps": int(newton_steps),
        "direction_gradient_cosines": np.asarray(direction_gradient_cosines),
    }


def _lscm_boundary(points, triangles, boundary):
    count = len(points)
    matrix = np.zeros((2 * len(triangles), 2 * count), dtype=np.float64)
    for triangle_index, face in enumerate(triangles):
        reference, area = _triangle_reference(points, face)
        inverse_reference = np.linalg.inv(reference)
        gradients = np.vstack((-inverse_reference.sum(axis=0), inverse_reference[0], inverse_reference[1]))
        weight = math.sqrt(area)
        for local, vertex in enumerate(face):
            gx, gy = gradients[local]
            matrix[2 * triangle_index, vertex] += weight * gx
            matrix[2 * triangle_index, count + vertex] -= weight * gy
            matrix[2 * triangle_index + 1, vertex] += weight * gy
            matrix[2 * triangle_index + 1, count + vertex] += weight * gx
    first = int(boundary[0])
    second = int(boundary[len(boundary) // 2])
    pin_indices = np.array([first, second, count + first, count + second], dtype=int)
    pin_values = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float64)
    free = np.setdiff1d(np.arange(2 * count), pin_indices)
    right = -(matrix[:, pin_indices] @ pin_values)
    free_values, *_ = np.linalg.lstsq(matrix[:, free], right, rcond=None)
    packed = np.zeros(2 * count, dtype=np.float64)
    packed[pin_indices] = pin_values
    packed[free] = free_values
    coordinates = np.column_stack((packed[:count], packed[count:]))
    if np.median(_signed_areas(coordinates, triangles)) < 0.0:
        coordinates[:, 1] *= -1.0
        packed[count:] *= -1.0
    residual_vector = matrix @ packed
    optimality = matrix[:, free].T @ residual_vector
    residual = float(np.linalg.norm(optimality, ord=np.inf))
    return coordinates, residual


def free_boundary_parameterize(vertices, faces):
    points, triangles = _mesh(vertices, faces)
    boundary = np.asarray(boundary_loop(triangles), dtype=int)
    lscm, lscm_residual = _lscm_boundary(points, triangles, boundary)
    uv, mvc_residual = _harmonic_solve(points, triangles, boundary, lscm[boundary], "floater")
    if np.min(_signed_areas(uv, triangles)) <= 1e-10:
        # The two-pin LSCM boundary can be weakly non-convex on noisy disks.
        # Its best-fit 3D tangent projection is the free, non-circular fallback;
        # mean-value interior coordinates then restore Tutte injectivity.
        centered = points - points.mean(axis=0)
        _, _, right = np.linalg.svd(centered, full_matrices=False)
        projected = centered @ right[:2].T
        if np.median(_signed_areas(projected, triangles)) < 0.0:
            projected[:, 1] *= -1.0
        uv, mvc_residual = _harmonic_solve(points, triangles, boundary, projected[boundary], "floater")
    return {
        "uv": uv,
        "pinned_vertex_count": 2,
        "lscm_residual": lscm_residual,
        "mvc_residual": mvc_residual,
    }


def conformal_distortion(vertices, faces, uv):
    points, triangles = _mesh(vertices, faces)
    coordinates = np.asarray(uv, dtype=np.float64)
    values = []
    for face in triangles:
        reference, _ = _triangle_reference(points, face)
        target = np.column_stack(
            (coordinates[face[1]] - coordinates[face[0]], coordinates[face[2]] - coordinates[face[0]])
        )
        singular = np.linalg.svd(target @ np.linalg.inv(reference), compute_uv=False)
        values.append(float(singular[0] / max(singular[-1], 1e-15)))
    return np.asarray(values)


def cotangent_laplacian(vertices, faces):
    points, triangles = _mesh(vertices, faces)
    weights = np.zeros((len(points), len(points)), dtype=np.float64)
    for first, second, third in triangles:
        a, b, c = points[[first, second, third]]
        cot_a = float(np.dot(b - a, c - a) / np.linalg.norm(np.cross(b - a, c - a)))
        cot_b = float(np.dot(a - b, c - b) / np.linalg.norm(np.cross(a - b, c - b)))
        cot_c = float(np.dot(a - c, b - c) / np.linalg.norm(np.cross(a - c, b - c)))
        for left, right, weight in ((second, third, 0.5 * cot_a), (first, third, 0.5 * cot_b), (first, second, 0.5 * cot_c)):
            weights[left, right] += weight
            weights[right, left] += weight
    laplacian = -weights
    np.fill_diagonal(laplacian, weights.sum(axis=1))
    return laplacian


def solve_yamabe(laplacian, current_curvature, target_curvature, *, anchor: int):
    matrix = np.asarray(laplacian, dtype=np.float64)
    current = np.asarray(current_curvature, dtype=np.float64)
    target = np.asarray(target_curvature, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or current.shape != target.shape or current.shape != (len(matrix),):
        raise ValueError("incompatible Yamabe system")
    right = current - target
    # Enforce the Gauss-Bonnet compatibility condition at roundoff precision.
    right = right - right.mean()
    free = np.delete(np.arange(len(matrix)), anchor)
    scale = np.zeros(len(matrix), dtype=np.float64)
    scale[free] = np.linalg.solve(matrix[np.ix_(free, free)], right[free])
    residual = float(np.linalg.norm(matrix @ scale - right, ord=np.inf))
    return {"scale_factors": scale, "residual": residual}


def close_boundary_lengths(target_lengths, directions, *, original_lengths=None):
    """Solve the positive weighted best-fit closure problem from BFF Eq. 19.

    The objective is ``1/2 sum (x - target)^2 / original_length`` subject
    to the two vector closure constraints. An active set handles the uncommon
    case where the unconstrained optimum contains a non-positive length.
    """
    target = np.asarray(target_lengths, dtype=np.float64)
    vectors = np.asarray(directions, dtype=np.float64)
    if target.ndim != 1 or vectors.shape != (len(target), 2) or np.any(target <= 0.0) or not np.isfinite(vectors).all():
        raise ValueError("invalid boundary closure inputs")
    original = (
        np.ones(len(target), dtype=np.float64)
        if original_lengths is None
        else np.asarray(original_lengths, dtype=np.float64)
    )
    if original.shape != target.shape or not np.isfinite(original).all() or np.any(original <= 0.0):
        raise ValueError("original boundary lengths must be positive and match target lengths")
    constraint = vectors.T
    lower = max(1e-12, 1e-10 * float(np.mean(target)))
    fixed: list[int] = []
    free = list(range(len(target)))
    result = np.full(len(target), lower, dtype=np.float64)
    while True:
        free_array = np.asarray(free, dtype=int)
        fixed_array = np.asarray(fixed, dtype=int)
        free_constraint = constraint[:, free_array]
        fixed_rhs = -constraint[:, fixed_array] @ result[fixed_array] if fixed else np.zeros(2)
        inverse_weights = original[free_array]
        gram = (free_constraint * inverse_weights[None, :]) @ free_constraint.T
        correction = inverse_weights * (
            free_constraint.T
            @ (
                np.linalg.pinv(gram)
                @ (free_constraint @ target[free_array] - fixed_rhs)
            )
        )
        candidate = target[free_array] - correction
        if np.all(candidate > lower):
            result[free_array] = candidate
            break
        worst = free[int(np.argmin(candidate))]
        fixed.append(worst)
        free.remove(worst)
        if len(free) < 2:
            raise ValueError("no positive boundary closure exists")
    return result


def _vertex_curvatures(points, triangles, boundary):
    angle_sum = np.zeros(len(points), dtype=np.float64)
    for face in triangles:
        triangle_points = points[face]
        for local, vertex in enumerate(face):
            left = triangle_points[(local + 1) % 3] - triangle_points[local]
            right = triangle_points[(local + 2) % 3] - triangle_points[local]
            cosine = np.dot(left, right) / (np.linalg.norm(left) * np.linalg.norm(right))
            angle_sum[vertex] += math.acos(float(np.clip(cosine, -1.0, 1.0)))
    curvature = 2.0 * math.pi - angle_sum
    curvature[np.asarray(boundary, dtype=int)] = math.pi - angle_sum[np.asarray(boundary, dtype=int)]
    return curvature


def _target_tangents(boundary_curvatures):
    curvatures = np.asarray(boundary_curvatures, dtype=np.float64)
    if curvatures.ndim != 1 or len(curvatures) < 3:
        raise ValueError("target boundary needs at least three curvature samples")
    angles = np.zeros(len(curvatures), dtype=np.float64)
    for edge in range(1, len(curvatures)):
        angles[edge] = angles[edge - 1] + curvatures[edge]
    return np.column_stack((np.cos(angles), np.sin(angles)))


def _cyclic_target(lengths):
    """Return exterior angles and edge tangents for a convex cyclic polygon."""
    edge_lengths = np.asarray(lengths, dtype=np.float64)
    if np.max(edge_lengths) >= np.sum(edge_lengths) - np.max(edge_lengths):
        raise ValueError("boundary lengths violate the polygon inequality")
    lower = 0.5 * float(np.max(edge_lengths)) * (1.0 + 1e-12)
    upper = max(float(np.sum(edge_lengths)), 2.0 * lower)

    def angle_sum(radius):
        return float(
            np.sum(2.0 * np.arcsin(np.clip(edge_lengths / (2.0 * radius), 0.0, 1.0)))
        )

    while angle_sum(upper) > 2.0 * math.pi:
        upper *= 2.0
    if angle_sum(lower) <= 2.0 * math.pi:
        raise ValueError("boundary lengths do not admit the major-free cyclic target")
    for _ in range(100):
        midpoint = 0.5 * (lower + upper)
        if angle_sum(midpoint) > 2.0 * math.pi:
            lower = midpoint
        else:
            upper = midpoint
    radius = 0.5 * (lower + upper)
    central = 2.0 * np.arcsin(np.clip(edge_lengths / (2.0 * radius), 0.0, 1.0))
    vertex_angles = np.concatenate(([0.0], np.cumsum(central[:-1])))
    edge_angles = vertex_angles + 0.5 * central + 0.5 * math.pi
    tangents = np.column_stack((np.cos(edge_angles), np.sin(edge_angles)))
    exterior = 0.5 * (np.roll(central, 1) + central)
    return exterior, tangents


def _integrate_closed_curve(lengths, tangents):
    edge_lengths = np.asarray(lengths, dtype=np.float64)
    directions = np.asarray(tangents, dtype=np.float64)
    coordinates = np.zeros((len(edge_lengths), 2), dtype=np.float64)
    if len(edge_lengths) > 1:
        coordinates[1:] = np.cumsum(
            edge_lengths[:-1, None] * directions[:-1], axis=0
        )
    coordinates -= coordinates.mean(axis=0)
    return coordinates


def _dirichlet_harmonic_extension(laplacian, boundary, boundary_uv):
    matrix = np.asarray(laplacian, dtype=np.float64)
    boundary = np.asarray(boundary, dtype=int)
    boundary_values = np.asarray(boundary_uv, dtype=np.float64)
    interior = np.setdiff1d(np.arange(len(matrix)), boundary)
    uv = np.empty((len(matrix), 2), dtype=np.float64)
    uv[boundary] = boundary_values
    if len(interior):
        uv[interior] = np.linalg.solve(
            matrix[np.ix_(interior, interior)],
            -matrix[np.ix_(interior, boundary)] @ boundary_values,
        )
    residual = (
        float(np.linalg.norm((matrix @ uv)[interior], ord=np.inf))
        if len(interior)
        else 0.0
    )
    return uv, residual


def _cauchy_riemann_energy(points, triangles, uv):
    coordinates = np.asarray(uv, dtype=np.float64)
    energy = 0.0
    for face in triangles:
        reference, area = _triangle_reference(points, face)
        target = np.column_stack(
            (coordinates[face[1]] - coordinates[face[0]], coordinates[face[2]] - coordinates[face[0]])
        )
        jacobian = target @ np.linalg.inv(reference)
        first = jacobian[0, 0] - jacobian[1, 1]
        second = jacobian[0, 1] + jacobian[1, 0]
        energy += area * (first * first + second * second)
    return float(energy)


def _bff_hilbert_extension(points, triangles, laplacian, boundary, boundary_uv):
    """BFF Algorithm 6: harmonic real part plus Hilbert conjugation."""
    harmonic, _ = _dirichlet_harmonic_extension(
        laplacian, boundary, np.asarray(boundary_uv)[:, [0, 0]]
    )
    real_part = harmonic[:, 0]
    boundary = np.asarray(boundary, dtype=int)
    right = np.zeros(len(points), dtype=np.float64)
    for index, vertex in enumerate(boundary):
        previous = boundary[index - 1]
        following = boundary[(index + 1) % len(boundary)]
        right[vertex] = 0.5 * (real_part[previous] - real_part[following])
    # The Neumann system is singular only in the constant mode.
    anchor = int(boundary[0])
    free = np.delete(np.arange(len(points)), anchor)
    imaginary = np.zeros(len(points), dtype=np.float64)
    imaginary[free] = np.linalg.solve(
        laplacian[np.ix_(free, free)], right[free]
    )
    neumann_residual = float(np.linalg.norm(laplacian @ imaginary - right, ord=np.inf))

    candidates = []
    for sign in (1.0, -1.0):
        candidate_imaginary = sign * imaginary
        candidate_imaginary += float(
            np.mean(np.asarray(boundary_uv)[:, 1] - candidate_imaginary[boundary])
        )
        candidate = np.column_stack((real_part, candidate_imaginary))
        candidates.append(candidate)
    uv = max(candidates, key=lambda item: float(np.min(_signed_areas(item, triangles))))
    return uv, neumann_residual, _cauchy_riemann_energy(points, triangles, uv)


def boundary_first_flattening(vertices, faces, *, boundary_shape="circle"):
    points, triangles = _mesh(vertices, faces)
    if boundary_shape not in {"circle", "rectangle"}:
        raise ValueError("boundary shape must be circle or rectangle")
    boundary = np.asarray(boundary_loop(triangles), dtype=int)
    laplacian = cotangent_laplacian(points, triangles)
    current = _vertex_curvatures(points, triangles, boundary)
    target = np.zeros(len(points), dtype=np.float64)
    original_lengths = np.linalg.norm(
        points[np.roll(boundary, -1)] - points[boundary], axis=1
    )
    if boundary_shape == "circle":
        boundary_target = np.full(len(boundary), 2.0 * math.pi / len(boundary))
        # BFF uniformization is a short fixed-point solve because constant
        # pointwise circle curvature corresponds to curvature density scaled
        # by the unknown target edge lengths (paper Sec. 6.5).
        for _ in range(10):
            target[boundary] = boundary_target
            trial = solve_yamabe(laplacian, target, current, anchor=int(boundary[0]))
            trial_scale = np.asarray(trial["scale_factors"])
            trial_lengths = original_lengths * np.exp(
                np.clip(
                    0.5
                    * (
                        trial_scale[boundary]
                        + trial_scale[np.roll(boundary, -1)]
                    ),
                    -20.0,
                    20.0,
                )
            )
            cyclic_curvatures, _ = _cyclic_target(trial_lengths)
            boundary_target = 0.5 * (boundary_target + cyclic_curvatures)
        target[boundary] = boundary_target
    else:
        for quarter in range(4):
            target[boundary[(quarter * len(boundary)) // 4]] = 0.5 * math.pi
    # BFF's Neumann-to-Dirichlet solve uses the positive FEM stiffness
    # convention A u = target_curvature - source_curvature.
    yamabe = solve_yamabe(laplacian, target, current, anchor=int(boundary[0]))
    scale = np.asarray(yamabe["scale_factors"])
    target_lengths = original_lengths * np.exp(
        np.clip(0.5 * (scale[boundary] + scale[np.roll(boundary, -1)]), -20.0, 20.0)
    )
    if boundary_shape == "circle":
        cyclic_curvatures, target_tangents = _cyclic_target(target_lengths)
        target[boundary] = cyclic_curvatures
    else:
        target_tangents = _target_tangents(target[boundary])
    closed_lengths = close_boundary_lengths(
        target_lengths,
        target_tangents,
        original_lengths=original_lengths,
    )
    boundary_uv = _integrate_closed_curve(closed_lengths, target_tangents)
    closure_vector = target_tangents.T @ closed_lengths
    if boundary_shape == "circle":
        uv, hilbert_residual, conjugate_energy = _bff_hilbert_extension(
            points, triangles, laplacian, boundary, boundary_uv
        )
        extension_method = "bff_hilbert_conjugate"
        harmonic_residual = None
    else:
        # BFF Sec. 6.3 uses interpolation for sharp corners so the polygon is
        # reproduced exactly rather than rounded by holomorphic extension.
        uv, harmonic_residual = _dirichlet_harmonic_extension(
            laplacian, boundary, boundary_uv
        )
        hilbert_residual = None
        conjugate_energy = _cauchy_riemann_energy(points, triangles, uv)
        extension_method = "harmonic_sharp_corners"
    if np.min(_signed_areas(uv, triangles)) <= 1e-10:
        raise ValueError("BFF extension produced a non-injective map")
    return {
        "uv": uv,
        "yamabe_residual": yamabe["residual"],
        "closure_residual": float(np.linalg.norm(closure_vector)),
        "scale_factors": scale,
        "target_edge_lengths": target_lengths,
        "closed_edge_lengths": closed_lengths,
        "target_tangents": target_tangents,
        "target_boundary_uv": boundary_uv,
        "extension_method": extension_method,
        "hilbert_neumann_residual": hilbert_residual,
        "harmonic_residual": harmonic_residual,
        "conjugate_energy": conjugate_energy,
    }
