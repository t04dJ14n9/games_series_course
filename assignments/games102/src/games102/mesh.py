"""Minimal surfaces, parameterization, and QEM simplification."""

from __future__ import annotations

from collections import Counter

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import spsolve


FloatArray = NDArray[np.float64]
IndexArray = NDArray[np.int64]


def _mesh(vertices: ArrayLike, faces: ArrayLike) -> tuple[FloatArray, IndexArray]:
    points = np.asarray(vertices, dtype=float)
    triangles = np.asarray(faces, dtype=np.int64)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) < 3:
        raise ValueError("vertices must be an (n, 3) array")
    if triangles.ndim != 2 or triangles.shape[1] != 3 or len(triangles) < 1:
        raise ValueError("faces must be an (m, 3) triangle array")
    if not np.isfinite(points).all():
        raise ValueError("vertices must be finite")
    if triangles.min() < 0 or triangles.max() >= len(points):
        raise ValueError("face indices are out of range")
    if np.any(
        (triangles[:, 0] == triangles[:, 1])
        | (triangles[:, 1] == triangles[:, 2])
        | (triangles[:, 2] == triangles[:, 0])
    ):
        raise ValueError("input contains degenerate index triangles")
    return points, triangles


def _edge_counter(faces: IndexArray) -> Counter[tuple[int, int]]:
    counts: Counter[tuple[int, int]] = Counter()
    for a, b, c in faces:
        counts.update(
            (
                tuple(sorted((int(a), int(b)))),
                tuple(sorted((int(b), int(c)))),
                tuple(sorted((int(c), int(a)))),
            )
        )
    return counts


def _adjacency(vertex_count: int, faces: IndexArray) -> list[set[int]]:
    neighbors = [set() for _ in range(vertex_count)]
    for triangle in faces:
        a, b, c = map(int, triangle)
        neighbors[a].update((b, c))
        neighbors[b].update((a, c))
        neighbors[c].update((a, b))
    return neighbors


def boundary_vertices(faces: ArrayLike) -> IndexArray:
    """Return sorted vertices incident to exactly one face edge."""

    triangles = np.asarray(faces, dtype=np.int64)
    if triangles.ndim != 2 or triangles.shape[1] != 3 or len(triangles) == 0:
        raise ValueError("faces must be a non-empty triangle array")
    boundary_edges = [edge for edge, count in _edge_counter(triangles).items() if count == 1]
    if not boundary_edges:
        return np.empty(0, dtype=np.int64)
    return np.asarray(sorted({vertex for edge in boundary_edges for vertex in edge}))


def laplacian_energy(vertices: ArrayLike, faces: ArrayLike) -> float:
    """Measure squared uniform-Laplacian residual over free vertices."""

    points, triangles = _mesh(vertices, faces)
    neighbors = _adjacency(len(points), triangles)
    boundary = set(map(int, boundary_vertices(triangles)))
    energy = 0.0
    for index, adjacent in enumerate(neighbors):
        if index in boundary or not adjacent:
            continue
        residual = points[index] - points[sorted(adjacent)].mean(axis=0)
        energy += float(residual @ residual)
    return energy


def local_minimal_surface(
    vertices: ArrayLike,
    faces: ArrayLike,
    iterations: int = 100,
    tolerance: float = 1e-10,
) -> tuple[FloatArray, list[float]]:
    """Relax interior vertices with Jacobi uniform-Laplacian iterations."""

    points, triangles = _mesh(vertices, faces)
    if iterations < 0 or tolerance < 0:
        raise ValueError("iterations and tolerance must be non-negative")
    result = points.copy()
    neighbors = _adjacency(len(result), triangles)
    boundary = set(map(int, boundary_vertices(triangles)))
    interior = [index for index in range(len(result)) if index not in boundary]
    history = [laplacian_energy(result, triangles)]
    for _ in range(iterations):
        updated = result.copy()
        for index in interior:
            adjacent = sorted(neighbors[index])
            if adjacent:
                updated[index] = result[adjacent].mean(axis=0)
        result = updated
        energy = laplacian_energy(result, triangles)
        history.append(energy)
        if energy <= tolerance:
            break
    return result, history


def _solve_fixed_boundary(
    vertex_count: int,
    faces: IndexArray,
    boundary_indices: IndexArray,
    boundary_values: FloatArray,
) -> FloatArray:
    neighbors = _adjacency(vertex_count, faces)
    boundary_map = {
        int(index): boundary_values[row] for row, index in enumerate(boundary_indices)
    }
    interior = [index for index in range(vertex_count) if index not in boundary_map]
    dimensions = boundary_values.shape[1]
    output = np.zeros((vertex_count, dimensions), dtype=float)
    output[boundary_indices] = boundary_values
    if not interior:
        return output

    rows: list[int] = []
    columns: list[int] = []
    values: list[float] = []
    rhs = np.zeros((len(interior), dimensions), dtype=float)
    interior_lookup = {vertex: row for row, vertex in enumerate(interior)}
    for row, vertex in enumerate(interior):
        adjacent = sorted(neighbors[vertex])
        if not adjacent:
            raise ValueError("mesh contains an isolated interior vertex")
        rows.append(row)
        columns.append(row)
        values.append(float(len(adjacent)))
        for neighbor in adjacent:
            if neighbor in boundary_map:
                rhs[row] += boundary_map[neighbor]
            else:
                rows.append(row)
                columns.append(interior_lookup[neighbor])
                values.append(-1.0)
    matrix = csr_matrix((values, (rows, columns)), shape=(len(interior), len(interior)))
    solved = np.asarray(spsolve(matrix, rhs), dtype=float)
    if solved.ndim == 1:
        solved = solved[:, None]
    output[interior] = solved
    return output


def global_minimal_surface(vertices: ArrayLike, faces: ArrayLike) -> FloatArray:
    """Solve the fixed-boundary uniform-Laplacian minimal-surface system."""

    points, triangles = _mesh(vertices, faces)
    boundary = boundary_vertices(triangles)
    if len(boundary) == 0:
        raise ValueError("global minimal surfaces require a boundary")
    return _solve_fixed_boundary(len(points), triangles, boundary, points[boundary])


def _boundary_loop(faces: IndexArray) -> IndexArray:
    boundary_edges = [edge for edge, count in _edge_counter(faces).items() if count == 1]
    graph: dict[int, list[int]] = {}
    for left, right in boundary_edges:
        graph.setdefault(left, []).append(right)
        graph.setdefault(right, []).append(left)
    if not graph or any(len(neighbors) != 2 for neighbors in graph.values()):
        raise ValueError("parameterization requires one simple manifold boundary")
    start = min(graph)
    previous: int | None = None
    current = start
    loop: list[int] = []
    while True:
        loop.append(current)
        choices = sorted(neighbor for neighbor in graph[current] if neighbor != previous)
        if not choices:
            raise ValueError("boundary traversal terminated unexpectedly")
        following = choices[0]
        if following == start:
            if len(loop) != len(graph):
                raise ValueError("mesh has multiple boundary loops")
            break
        if following in loop:
            raise ValueError("boundary is not a simple loop")
        previous, current = current, following
    return np.asarray(loop, dtype=np.int64)


def harmonic_parameterization(vertices: ArrayLike, faces: ArrayLike) -> FloatArray:
    """Compute a Tutte embedding with a chord-length circular boundary."""

    points, triangles = _mesh(vertices, faces)
    loop = _boundary_loop(triangles)
    closed = np.concatenate((loop, loop[:1]))
    edge_lengths = np.linalg.norm(np.diff(points[closed], axis=0), axis=1)
    if np.any(edge_lengths <= np.finfo(float).eps):
        raise ValueError("boundary has a zero-length edge")
    angles = 2.0 * np.pi * np.concatenate(([0.0], np.cumsum(edge_lengths[:-1]))) / edge_lengths.sum()
    circle = np.column_stack((np.cos(angles), np.sin(angles)))
    return _solve_fixed_boundary(len(points), triangles, loop, circle)


def _vertex_quadrics(vertices: FloatArray, faces: IndexArray) -> list[FloatArray]:
    quadrics = [np.zeros((4, 4), dtype=float) for _ in range(len(vertices))]
    normals: list[FloatArray] = []
    for triangle in faces:
        a, b, c = map(int, triangle)
        normal = np.cross(vertices[b] - vertices[a], vertices[c] - vertices[a])
        length = np.linalg.norm(normal)
        if length <= 1e-14:
            normals.append(np.zeros(3))
            continue
        normal /= length
        normals.append(normal)
        plane = np.append(normal, -normal @ vertices[a])
        quadric = np.outer(plane, plane)
        for vertex in (a, b, c):
            quadrics[vertex] += quadric

    # Preserve an open mesh's silhouette with planes through each boundary edge
    # and perpendicular to its incident face.
    edge_faces: dict[tuple[int, int], list[int]] = {}
    for face_index, (a, b, c) in enumerate(faces):
        for edge in ((a, b), (b, c), (c, a)):
            edge_faces.setdefault(tuple(sorted(map(int, edge))), []).append(face_index)
    for (left, right), incident in edge_faces.items():
        if len(incident) != 1:
            continue
        direction = vertices[right] - vertices[left]
        direction /= np.linalg.norm(direction)
        constraint_normal = np.cross(direction, normals[incident[0]])
        length = np.linalg.norm(constraint_normal)
        if length <= 1e-14:
            continue
        constraint_normal /= length
        plane = np.append(constraint_normal, -constraint_normal @ vertices[left])
        constraint = 100.0 * np.outer(plane, plane)
        quadrics[left] += constraint
        quadrics[right] += constraint
    return quadrics


def _collapse_position(
    left: int, right: int, vertices: FloatArray, quadric: FloatArray
) -> tuple[float, FloatArray]:
    candidates = [vertices[left], vertices[right], 0.5 * (vertices[left] + vertices[right])]
    matrix = quadric[:3, :3]
    if np.linalg.matrix_rank(matrix) == 3:
        candidates.append(np.linalg.solve(matrix, -quadric[:3, 3]))
    costs = []
    for candidate in candidates:
        homogeneous = np.append(candidate, 1.0)
        costs.append(float(homogeneous @ quadric @ homogeneous))
    selected = int(np.argmin(costs))
    return costs[selected], np.asarray(candidates[selected], dtype=float)


def _valid_collapse(
    left: int,
    right: int,
    position: FloatArray,
    vertices: FloatArray,
    faces: IndexArray,
    edge_counts: Counter[tuple[int, int]],
    neighbors: list[set[int]],
) -> tuple[bool, IndexArray | None]:
    edge = tuple(sorted((left, right)))
    incident_count = edge_counts[edge]
    boundary_edges = {candidate for candidate, count in edge_counts.items() if count == 1}
    boundary = {vertex for candidate in boundary_edges for vertex in candidate}
    left_boundary = left in boundary
    right_boundary = right in boundary
    if left_boundary != right_boundary:
        return False, None
    if left_boundary and edge not in boundary_edges:
        return False, None
    if incident_count not in (1, 2):
        return False, None

    opposite = {
        int(vertex)
        for triangle in faces
        if left in triangle and right in triangle
        for vertex in triangle
        if vertex not in (left, right)
    }
    if neighbors[left].intersection(neighbors[right]) != opposite:
        return False, None

    changed: list[tuple[int, int, int]] = []
    seen: set[tuple[int, int, int]] = set()
    for triangle in faces:
        original = tuple(map(int, triangle))
        replaced = tuple(left if vertex == right else vertex for vertex in original)
        if len(set(replaced)) < 3:
            continue
        key = tuple(sorted(replaced))
        if key in seen:
            return False, None
        seen.add(key)
        if left in original or right in original:
            old_points = vertices[list(original)]
            new_points = np.asarray(
                [position if vertex == left else vertices[vertex] for vertex in replaced]
            )
            old_normal = np.cross(old_points[1] - old_points[0], old_points[2] - old_points[0])
            new_normal = np.cross(new_points[1] - new_points[0], new_points[2] - new_points[0])
            old_length = np.linalg.norm(old_normal)
            new_length = np.linalg.norm(new_normal)
            if new_length <= 1e-14 or old_length <= 1e-14:
                return False, None
            if float(old_normal @ new_normal) <= 0.05 * old_length * new_length:
                return False, None
        changed.append(replaced)
    candidate_faces = np.asarray(changed, dtype=np.int64)
    if any(count > 2 for count in _edge_counter(candidate_faces).values()):
        return False, None
    return True, candidate_faces


def qem_simplify(
    vertices: ArrayLike, faces: ArrayLike, target_faces: int
) -> tuple[FloatArray, IndexArray, list[float]]:
    """Simplify a manifold triangle mesh with topology-checked QEM collapses."""

    points, triangles = _mesh(vertices, faces)
    if target_faces < 1:
        raise ValueError("target_faces must be positive")
    if target_faces >= len(triangles):
        return points.copy(), triangles.copy(), []
    points = points.copy()
    triangles = triangles.copy()
    quadrics = _vertex_quadrics(points, triangles)
    history: list[float] = []

    while len(triangles) > target_faces:
        edge_counts = _edge_counter(triangles)
        neighbors = _adjacency(len(points), triangles)
        best: tuple[float, int, int, FloatArray, IndexArray] | None = None
        for left, right in sorted(edge_counts):
            combined = quadrics[left] + quadrics[right]
            cost, position = _collapse_position(left, right, points, combined)
            valid, candidate_faces = _valid_collapse(
                left, right, position, points, triangles, edge_counts, neighbors
            )
            if not valid or candidate_faces is None:
                continue
            proposal = (cost, left, right, position, candidate_faces)
            if best is None or proposal[:3] < best[:3]:
                best = proposal
        if best is None:
            break
        cost, left, right, position, triangles = best
        points[left] = position
        quadrics[left] += quadrics[right]
        quadrics[right] = np.zeros((4, 4))
        history.append(float(max(cost, 0.0)))

    used = np.unique(triangles)
    remap = np.full(len(points), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    compact_points = points[used]
    compact_faces = remap[triangles]
    return compact_points, compact_faces, history
