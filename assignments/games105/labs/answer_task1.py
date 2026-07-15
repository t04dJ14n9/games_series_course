"""GAMES105 Lab S linear-blend skinning."""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R


def skinning(
    joint_translation,
    joint_orientation,
    T_pose_joint_translation,
    T_pose_vertex_translation,
    skinning_idx,
    skinning_weight,
):
    """Apply global-transform linear-blend skinning to T-pose vertices.

    Each bone maps a rest vertex ``v`` by
    ``R_current @ (v - joint_rest) + joint_current``.  Up to four such points
    are combined with normalized non-negative weights.  Vertices without any
    positive influence remain at their rest location.
    """

    current_joints = np.asarray(joint_translation, dtype=float)
    orientations = np.asarray(joint_orientation, dtype=float)
    if orientations.shape == (4,) and len(current_joints) == 1:
        orientations = orientations.reshape(1, 4)
    rest_joints = np.asarray(T_pose_joint_translation, dtype=float)
    rest_vertices = np.asarray(T_pose_vertex_translation, dtype=float)
    indices = np.asarray(skinning_idx, dtype=int)
    weights = np.asarray(skinning_weight, dtype=float)

    if current_joints.ndim != 2 or current_joints.shape[1] != 3:
        raise ValueError('joint_translation must have shape (M, 3)')
    if orientations.shape != (len(current_joints), 4):
        raise ValueError('joint_orientation must have shape (M, 4)')
    if rest_joints.shape != current_joints.shape:
        raise ValueError('T-pose and current joint arrays must have equal shape')
    if rest_vertices.ndim != 2 or rest_vertices.shape[1] != 3:
        raise ValueError('T_pose_vertex_translation must have shape (N, 3)')
    if indices.shape != weights.shape or indices.ndim != 2:
        raise ValueError('skinning indices and weights must have equal (N, K) shape')
    if indices.shape[0] != len(rest_vertices) or indices.shape[1] > 4:
        raise ValueError('each vertex must have at most four influences')
    if np.any(weights < 0.0) or not np.isfinite(weights).all():
        raise ValueError('skinning weights must be finite and non-negative')
    if not all(
        np.isfinite(value).all()
        for value in (current_joints, orientations, rest_joints, rest_vertices)
    ):
        raise ValueError('skinning transforms and vertices must be finite')

    positive = weights > 0.0
    invalid = positive & ((indices < 0) | (indices >= len(current_joints)))
    if np.any(invalid):
        raise ValueError('positive skinning weight references an invalid joint')

    # Zero-weight slots may contain arbitrary packed bytes in historical BAM
    # assets.  Clamp them before gathering; their normalized contribution is 0.
    safe_indices = np.where(positive, indices, 0)
    quaternion_norm = np.linalg.norm(orientations, axis=1, keepdims=True)
    if np.any(quaternion_norm < 1e-12):
        raise ValueError('joint orientation contains a zero-length quaternion')
    orientations = orientations / quaternion_norm

    local_vertices = (
        rest_vertices[:, None, :] - rest_joints[safe_indices]
    )
    transformed = R.from_quat(orientations[safe_indices].reshape(-1, 4)).apply(
        local_vertices.reshape(-1, 3)
    ).reshape(local_vertices.shape)
    transformed += current_joints[safe_indices]

    totals = weights.sum(axis=1, keepdims=True)
    normalized = np.divide(
        weights,
        totals,
        out=np.zeros_like(weights),
        where=totals > 1e-12,
    )
    vertex_translation = np.sum(transformed * normalized[..., None], axis=1)
    uninfluenced = totals[:, 0] <= 1e-12
    vertex_translation[uninfluenced] = rest_vertices[uninfluenced]
    if not np.isfinite(vertex_translation).all():
        raise FloatingPointError('skinning produced a non-finite vertex')
    return vertex_translation
