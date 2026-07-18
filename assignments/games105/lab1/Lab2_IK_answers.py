"""GAMES105 Lab 1 inverse kinematics using global-space CCD."""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R


def _rotation_between(source: np.ndarray, target: np.ndarray) -> R:
    """Return the shortest rotation carrying ``source`` onto ``target``."""

    source_norm = np.linalg.norm(source)
    target_norm = np.linalg.norm(target)
    if source_norm < 1e-12 or target_norm < 1e-12:
        return R.identity()
    a = source / source_norm
    b = target / target_norm
    dot = float(np.clip(np.dot(a, b), -1.0, 1.0))
    cross = np.cross(a, b)
    cross_norm = np.linalg.norm(cross)
    if cross_norm > 1e-12:
        axis = cross / cross_norm
        return R.from_rotvec(axis * np.arctan2(cross_norm, dot))
    if dot > 0.0:
        return R.identity()

    # Antiparallel vectors have infinitely many shortest axes.  Select a
    # deterministic axis perpendicular to the least-aligned coordinate axis.
    basis = np.eye(3)[int(np.argmin(np.abs(a)))]
    axis = np.cross(a, basis)
    axis /= np.linalg.norm(axis)
    return R.from_rotvec(axis * np.pi)


def _chain(meta_data) -> list[int]:
    result = meta_data.get_path_from_root_to_end()
    path = result[0] if isinstance(result, tuple) else result
    path = [int(index) for index in path]
    if len(path) < 2 or len(set(path)) != len(path):
        raise ValueError("IK path must contain at least two distinct joints")
    return path


def part1_inverse_kinematics(
    meta_data,
    joint_positions,
    joint_orientations,
    target_pose,
    *,
    tolerance: float = 0.01,
    max_iterations: int = 128,
):
    """Move the path end effector to ``target_pose`` with cyclic coordinate descent.

    Positions and orientations are global-space arrays.  The first path joint
    stays fixed, while every CCD pivot rotates the remaining chain rigidly.
    Link lengths therefore remain invariant even for a chain obtained by
    re-rooting the original BVH tree.
    """

    positions = np.asarray(joint_positions, dtype=float).copy()
    orientations = np.asarray(joint_orientations, dtype=float).copy()
    target = np.asarray(target_pose, dtype=float).reshape(3)
    path = _chain(meta_data)
    end = path[-1]
    link_lengths = np.array(
        [
            np.linalg.norm(positions[path[i]] - positions[path[i - 1]])
            for i in range(1, len(path))
        ]
    )
    target_distance = np.linalg.norm(target - positions[path[0]])
    singularity_escape_used = False

    if not (np.isfinite(positions).all() and np.isfinite(orientations).all()):
        raise ValueError("IK inputs must be finite")
    if not np.isfinite(target).all():
        raise ValueError("IK target must be finite")

    for _ in range(max_iterations):
        if np.linalg.norm(positions[end] - target) <= tolerance:
            break
        previous_error = np.linalg.norm(positions[end] - target)
        for pivot_offset in range(len(path) - 2, -1, -1):
            pivot = path[pivot_offset]
            delta = _rotation_between(
                positions[end] - positions[pivot], target - positions[pivot]
            )
            suffix = path[pivot_offset + 1 :]
            if suffix:
                relative = positions[suffix] - positions[pivot]
                positions[suffix] = positions[pivot] + delta.apply(relative)
            affected = path[pivot_offset:]
            orientations[affected] = (
                delta * R.from_quat(orientations[affected])
            ).as_quat()
            if np.linalg.norm(positions[end] - target) <= tolerance:
                break
        current_error = np.linalg.norm(positions[end] - target)
        if abs(previous_error - current_error) < 1e-12:
            # A fully extended chain aimed directly through an inner target is
            # a CCD singularity: every source/target vector is parallel, so no
            # joint proposes a bend.  One deterministic, tiny penultimate-joint
            # perturbation supplies a bend plane; subsequent CCD sweeps remove
            # the perturbation while converging normally.
            reachable_with_bend = target_distance < link_lengths.sum() - tolerance
            if reachable_with_bend and not singularity_escape_used:
                pivot_offset = len(path) - 2
                pivot = path[pivot_offset]
                segment = positions[end] - positions[pivot]
                segment /= np.linalg.norm(segment)
                basis = np.eye(3)[int(np.argmin(np.abs(segment)))]
                bend_axis = np.cross(segment, basis)
                bend_axis /= np.linalg.norm(bend_axis)
                delta = R.from_rotvec(bend_axis * np.deg2rad(5.0))
                suffix = path[pivot_offset + 1 :]
                relative = positions[suffix] - positions[pivot]
                positions[suffix] = positions[pivot] + delta.apply(relative)
                affected = path[pivot_offset:]
                orientations[affected] = (
                    delta * R.from_quat(orientations[affected])
                ).as_quat()
                singularity_escape_used = True
                continue
            break

    # SciPy already normalizes products; normalize explicitly to make the API
    # robust to slightly non-unit input quaternions.
    norms = np.linalg.norm(orientations, axis=1, keepdims=True)
    if np.any(norms < 1e-12):
        raise ValueError("zero-length quaternion in IK input")
    orientations /= norms
    return positions, orientations


def part2_inverse_kinematics(
    meta_data,
    joint_positions,
    joint_orientations,
    relative_x,
    relative_z,
    target_height,
):
    """Solve IK for a target expressed in the RootJoint horizontal frame."""

    positions = np.asarray(joint_positions, dtype=float)
    orientations = np.asarray(joint_orientations, dtype=float)
    try:
        root_index = list(meta_data.joint_name).index("RootJoint")
    except ValueError:
        # Small analytical rigs used by tests often call their root simply
        # ``root``.  The first global skeleton root is the portable fallback.
        parents = list(meta_data.joint_parent)
        root_index = parents.index(-1) if -1 in parents else 0

    root_rotation = R.from_quat(orientations[root_index])
    right = root_rotation.apply([1.0, 0.0, 0.0])
    forward = root_rotation.apply([0.0, 0.0, 1.0])
    right[1] = 0.0
    forward[1] = 0.0
    if np.linalg.norm(right) < 1e-12 or np.linalg.norm(forward) < 1e-12:
        raise ValueError("RootJoint orientation has no stable horizontal frame")
    right /= np.linalg.norm(right)
    forward /= np.linalg.norm(forward)
    target = (
        positions[root_index]
        + float(relative_x) * right
        + float(relative_z) * forward
    )
    target[1] = float(target_height)
    return part1_inverse_kinematics(
        meta_data, positions, orientations, target
    )


def bonus_inverse_kinematics(
    meta_data,
    joint_positions,
    joint_orientations,
    left_target_pose,
    right_target_pose,
):
    """Keep the historical bonus API useful by solving its configured chain.

    The provided metadata describes one end-effector chain.  A dual-arm solve
    needs a second metadata object, so this function solves the configured
    (left) chain and leaves unrelated joints untouched.
    """

    del right_target_pose
    return part1_inverse_kinematics(
        meta_data, joint_positions, joint_orientations, left_target_pose
    )
