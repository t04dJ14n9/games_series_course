"""GAMES105 Lab 3 joint-space PD and static-balance controllers."""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

from bvh_loader import BVHMotion
from physics_warpper import PhysicsInfo


def _per_joint_gain(value, count: int, name: str) -> np.ndarray:
    gain = np.asarray(value, dtype=float)
    if gain.ndim == 0:
        return np.full((count, 1), float(gain))
    if gain.shape == (count,):
        return gain[:, None]
    if gain.shape == (count, 1):
        return gain
    raise ValueError(f'{name} must be scalar or have one value per joint')


def _bounded_rows(values: np.ndarray, limit: float) -> np.ndarray:
    if limit <= 0:
        raise ValueError('torque/force limit must be positive')
    norms = np.linalg.norm(values, axis=-1, keepdims=True)
    scale = np.minimum(1.0, limit / np.maximum(norms, 1e-12))
    return values * scale


def part1_cal_torque(pose, physics_info: PhysicsInfo, **kargs):
    """Compute damped global-space joint torques for a local target pose.

    For each non-root joint the desired global orientation is formed from the
    *current* parent orientation and the target parent-relative quaternion.
    Damping uses child-minus-parent angular velocity, so common rigid-body spin
    does not incorrectly damp an already satisfied joint.
    """

    target_local = np.asarray(pose, dtype=float).copy()
    parent_index = np.asarray(physics_info.parent_index, dtype=int)
    current_quat = np.asarray(physics_info.get_joint_orientation(), dtype=float)
    angular_velocity = np.asarray(
        physics_info.get_body_angular_velocity(), dtype=float
    )
    count = len(parent_index)
    if target_local.shape != (count, 4):
        raise ValueError('pose must have shape (joint_count, 4)')
    if current_quat.shape != (count, 4) or angular_velocity.shape != (count, 3):
        raise ValueError('physics orientation/velocity arrays have invalid shape')
    if not all(
        np.isfinite(value).all()
        for value in (target_local, current_quat, angular_velocity)
    ):
        raise ValueError('PD controller inputs must be finite')

    target_local /= np.linalg.norm(target_local, axis=1, keepdims=True)
    current_quat /= np.linalg.norm(current_quat, axis=1, keepdims=True)
    current_rotation = R.from_quat(current_quat)
    target_rotation = R.from_quat(target_local)
    kp = _per_joint_gain(kargs.get('kp', 500.0), count, 'kp')
    kd = _per_joint_gain(kargs.get('kd', 20.0), count, 'kd')

    global_torque = np.zeros((count, 3), dtype=float)
    for joint, parent in enumerate(parent_index):
        if parent < 0:
            desired_global = target_rotation[joint]
            relative_avel = angular_velocity[joint]
        else:
            desired_global = current_rotation[parent] * target_rotation[joint]
            relative_avel = angular_velocity[joint] - angular_velocity[parent]
        orientation_error = (
            desired_global * current_rotation[joint].inv()
        ).as_rotvec()
        global_torque[joint] = (
            kp[joint, 0] * orientation_error
            - kd[joint, 0] * relative_avel
        )

    return _bounded_rows(global_torque, float(kargs.get('max_torque', 1000.0)))


def part2_cal_float_base_torque(target_position, pose, physics_info, **kargs):
    """Add a bounded global PD force that tracks the floating root position."""

    torque_args = {
        key: value for key, value in kargs.items()
        if key in {'kp', 'kd', 'max_torque'}
    }
    global_torque = part1_cal_torque(pose, physics_info, **torque_args)
    root_position, root_velocity = physics_info.get_root_pos_and_vel()
    target_position = np.asarray(target_position, dtype=float).reshape(3)
    root_position = np.asarray(root_position, dtype=float).reshape(3)
    root_velocity = np.asarray(root_velocity, dtype=float).reshape(3)
    root_kp = float(kargs.get('root_kp', 4000.0))
    root_kd = float(kargs.get('root_kd', 20.0))
    global_root_force = (
        root_kp * (target_position - root_position) - root_kd * root_velocity
    )
    global_root_force = _bounded_rows(
        global_root_force[None, :], float(kargs.get('max_root_force', 10000.0))
    )[0]
    return global_root_force, global_torque


def _add_static_balance(
    torque: np.ndarray,
    target_root: np.ndarray,
    physics_info,
    *,
    balance_kp: float = 4000.0,
    balance_kd: float = 80.0,
) -> np.ndarray:
    """Map a virtual horizontal root correction to support-joint torques."""

    result = np.asarray(torque, dtype=float).copy()
    names = list(physics_info.joint_name)
    parents = np.asarray(physics_info.parent_index, dtype=int)
    positions = np.asarray(physics_info.get_joint_translation(), dtype=float)
    root_position, root_velocity = physics_info.get_root_pos_and_vel()
    root_position = np.asarray(root_position, dtype=float)
    root_velocity = np.asarray(root_velocity, dtype=float)
    target_root = np.asarray(target_root, dtype=float)

    virtual_force = balance_kp * (target_root - root_position) - balance_kd * root_velocity
    virtual_force[1] = 0.0  # no fictitious lift; contacts only correct balance
    toe_indices = [
        i for i, name in enumerate(names)
        if 'toejoint' in name.lower()
    ]
    if not toe_indices:
        return result
    share = virtual_force / len(toe_indices)
    for toe in toe_indices:
        actuator = int(parents[toe])
        if actuator >= 0:
            lever = root_position - positions[toe]
            # ``Viewer.set_torque`` applies +tau to the child foot body and
            # -tau to its parent.  Jacobian transpose gives the desired parent
            # reaction, so the generalized ankle command has the opposite sign.
            result[actuator] -= np.cross(lever, share)
        # Toe contacts are passive in this controller.
        result[toe] = 0.0
    result[0] = 0.0
    return _bounded_rows(result, 1000.0)


def part3_cal_static_standing_torque(bvh: BVHMotion, physics_info):
    """Track the first BVH pose and balance through support-joint torques only."""

    target_root = np.asarray(bvh.joint_position[0][0], dtype=float).copy()
    target_pose = np.asarray(bvh.joint_rotation[0], dtype=float)
    joint_positions = np.asarray(physics_info.get_joint_translation(), dtype=float)
    names = list(physics_info.joint_name)
    feet = [
        joint_positions[i]
        for i, name in enumerate(names)
        if 'toejoint' in name.lower()
    ]
    if feet:
        support_center = np.mean(feet, axis=0)
        target_root[[0, 2]] = (
            0.8 * target_root[[0, 2]] + 0.2 * support_center[[0, 2]]
        )

    pose_torque = part1_cal_torque(
        target_pose,
        physics_info,
        kp=600.0,
        kd=35.0,
        max_torque=1000.0,
    )
    return _add_static_balance(pose_torque, target_root, physics_info)
