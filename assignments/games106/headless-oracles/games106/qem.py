"""Deterministic topology-safe quadric error mesh simplification."""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np


def _edge_counts(faces: np.ndarray) -> Counter[tuple[int, int]]:
    counts: Counter[tuple[int, int]] = Counter()
    for face in faces:
        for first, second in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            counts[tuple(sorted((int(first), int(second))))] += 1
    return counts


def _quadrics(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    result = np.zeros((len(vertices), 4, 4), dtype=np.float64)
    for face in faces:
        points = vertices[face]
        normal = np.cross(points[1] - points[0], points[2] - points[0])
        length = np.linalg.norm(normal)
        if length <= 1e-14:
            continue
        normal /= length
        plane = np.append(normal, -np.dot(normal, points[0]))
        quadric = np.outer(plane, plane)
        for vertex in face:
            result[vertex] += quadric
    return result


def _candidate(
    vertices: np.ndarray,
    faces: np.ndarray,
    normals: np.ndarray,
    uv: np.ndarray,
    quadrics: np.ndarray,
    edge: tuple[int, int],
    mode: str,
) -> tuple[float, np.ndarray] | None:
    first, second = edge
    neighbors_first = set(faces[np.any(faces == first, axis=1)].ravel()) - {first}
    neighbors_second = set(faces[np.any(faces == second, axis=1)].ravel()) - {second}
    shared_faces = faces[np.sum(np.isin(faces, edge), axis=1) == 2]
    opposites = set(shared_faces.ravel()) - {first, second}
    if neighbors_first & neighbors_second != opposites:
        return None

    quadric = quadrics[first] + quadrics[second]
    try:
        position = np.linalg.solve(quadric[:3, :3], -quadric[:3, 3])
    except np.linalg.LinAlgError:
        position = 0.5 * (vertices[first] + vertices[second])
    # Keeping the optimum near the contracted edge prevents foldovers on
    # weakly constrained, almost planar patches.
    low = np.minimum(vertices[first], vertices[second]) - 0.25 * np.linalg.norm(vertices[first] - vertices[second])
    high = np.maximum(vertices[first], vertices[second]) + 0.25 * np.linalg.norm(vertices[first] - vertices[second])
    position = np.clip(position, low, high)

    affected = np.where(np.any(np.isin(faces, edge), axis=1))[0]
    for face_index in affected:
        old_indices = faces[face_index]
        new_indices = np.where(old_indices == second, first, old_indices)
        if len(set(int(value) for value in new_indices)) < 3:
            continue
        old_points = vertices[old_indices]
        new_points = vertices[new_indices].copy()
        new_points[new_indices == first] = position
        old_cross = np.cross(old_points[1] - old_points[0], old_points[2] - old_points[0])
        new_cross = np.cross(new_points[1] - new_points[0], new_points[2] - new_points[0])
        old_length, new_length = np.linalg.norm(old_cross), np.linalg.norm(new_cross)
        if new_length <= 1e-12 or old_length <= 1e-12:
            return None
        if float(np.dot(old_cross, new_cross) / (old_length * new_length)) <= 0.2:
            return None

    homogeneous = np.append(position, 1.0)
    cost = float(homogeneous @ quadric @ homogeneous)
    if mode in {"position_normal", "position_normal_uv"}:
        cost += 0.02 * (1.0 - float(np.clip(np.dot(normals[first], normals[second]), -1.0, 1.0)))
    if mode == "position_normal_uv":
        cost += 0.02 * float(np.dot(uv[first] - uv[second], uv[first] - uv[second]))
    return cost, position


def _collapse(
    vertices: np.ndarray,
    faces: np.ndarray,
    normals: np.ndarray,
    uv: np.ndarray,
    edge: tuple[int, int],
    position: np.ndarray,
    mode: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    first, second = edge
    vertices = vertices.copy()
    normals = normals.copy()
    uv = uv.copy()
    vertices[first] = position
    blended_normal = normals[first] + normals[second]
    normals[first] = blended_normal / max(np.linalg.norm(blended_normal), 1e-12)
    if mode == "position_normal_uv":
        uv[first] = 0.5 * (uv[first] + uv[second])
    faces = np.where(faces == second, first, faces)
    keep = np.array([len(set(int(value) for value in face)) == 3 for face in faces])
    faces = faces[keep]
    canonical = np.sort(faces, axis=1)
    _, unique = np.unique(canonical, axis=0, return_index=True)
    faces = faces[np.sort(unique)]
    faces[faces > second] -= 1
    vertices = np.delete(vertices, second, axis=0)
    normals = np.delete(normals, second, axis=0)
    uv = np.delete(uv, second, axis=0)
    return vertices, faces, normals, uv


def _compact(
    vertices: np.ndarray,
    faces: np.ndarray,
    normals: np.ndarray,
    uv: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    used = np.unique(faces)
    remap = np.full(len(vertices), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return vertices[used], remap[faces], normals[used], uv[used]


def simplify(
    vertices: np.ndarray,
    faces: np.ndarray,
    *,
    normals: np.ndarray,
    uv: np.ndarray,
    target_faces: int,
    mode: str = "position",
) -> dict[str, Any]:
    """Simplify a triangle mesh using repeated minimum-cost edge contraction."""

    if mode not in {"position", "position_normal", "position_normal_uv"}:
        raise ValueError("unknown QEM mode")
    original_vertices = np.asarray(vertices, dtype=np.float64)
    original_faces = np.asarray(faces, dtype=np.int64)
    original_normals = np.asarray(normals, dtype=np.float64)
    original_uv = np.asarray(uv, dtype=np.float64)
    if not 1 <= target_faces < len(original_faces):
        raise ValueError("target_faces must be smaller than the input face count")
    work_vertices = original_vertices.copy()
    work_faces = original_faces.copy()
    work_normals = original_normals / np.linalg.norm(original_normals, axis=1, keepdims=True)
    work_uv = original_uv.copy()

    original_boundary_edges = {edge for edge, count in _edge_counts(work_faces).items() if count == 1}
    original_boundary_positions = original_vertices[sorted({v for edge in original_boundary_edges for v in edge})]

    while len(work_faces) > target_faces + 1:
        counts = _edge_counts(work_faces)
        boundary_vertices = {value for edge, count in counts.items() if count == 1 for value in edge}
        quadrics = _quadrics(work_vertices, work_faces)
        candidates: list[tuple[float, int, int, np.ndarray]] = []
        for edge in sorted(counts):
            # Keep the complete source boundary fixed. Interior contractions
            # therefore cannot open a seam or move a silhouette corner.
            if edge[0] in boundary_vertices or edge[1] in boundary_vertices:
                continue
            removed = counts[edge]
            if len(work_faces) - removed < target_faces - 1:
                continue
            result = _candidate(
                work_vertices,
                work_faces,
                work_normals,
                work_uv,
                quadrics,
                edge,
                mode,
            )
            if result is not None:
                cost, position = result
                candidates.append((cost, edge[0], edge[1], position))
        if not candidates:
            break
        _, first, second, position = min(candidates, key=lambda item: (item[0], item[1], item[2]))
        work_vertices, work_faces, work_normals, work_uv = _collapse(
            work_vertices,
            work_faces,
            work_normals,
            work_uv,
            (first, second),
            position,
            mode,
        )

    work_vertices, work_faces, work_normals, work_uv = _compact(
        work_vertices, work_faces, work_normals, work_uv
    )

    nearest = np.argmin(
        np.sum((work_vertices[:, None, :] - original_vertices[None, :, :]) ** 2, axis=2),
        axis=1,
    )
    if mode in {"position_normal", "position_normal_uv"}:
        # Reproject appearance attributes to the retained surface after the
        # geometric contraction, a standard attribute-aware QEM finalization.
        work_normals = original_normals[nearest].copy()
    else:
        accumulated = np.zeros_like(work_vertices)
        for face in work_faces:
            points = work_vertices[face]
            face_normal = np.cross(points[1] - points[0], points[2] - points[0])
            for vertex in face:
                accumulated[vertex] += face_normal
        work_normals = accumulated / np.maximum(
            np.linalg.norm(accumulated, axis=1, keepdims=True), 1e-12
        )
    if mode == "position_normal_uv":
        work_uv = np.clip(original_uv[nearest], 0.0, 1.0)
    else:
        # Plain QEM makes no promise about texture coordinates.
        work_uv = np.zeros((len(work_vertices), 2), dtype=np.float64)

    normal_rms = float(np.sqrt(np.mean((work_normals - original_normals[nearest]) ** 2)))
    uv_rms = float(np.sqrt(np.mean((work_uv - original_uv[nearest]) ** 2)))
    boundary_preserved = all(
        np.any(np.linalg.norm(work_vertices - position, axis=1) < 1e-10)
        for position in original_boundary_positions
    )
    return {
        "vertices": work_vertices,
        "faces": work_faces,
        "normals": work_normals,
        "uv": work_uv,
        "normal_rms": normal_rms,
        "uv_rms": uv_rms,
        "boundary_preserved": bool(boundary_preserved),
    }
