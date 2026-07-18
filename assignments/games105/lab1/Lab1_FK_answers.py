"""GAMES105 Lab 1: BVH hierarchy parsing, FK, and A-to-T retargeting.

Quaternions use SciPy's ``(x, y, z, w)`` convention throughout.  BVH Euler
channels in the supplied material are intrinsic ``XYZ`` rotations; the upper
case sequence below is intentional.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R


@dataclass(frozen=True)
class _BVHHierarchy:
    names: list[str]
    parents: list[int]
    offsets: np.ndarray
    channels: list[tuple[str, ...]]


def _parse_hierarchy(bvh_file_path: str) -> _BVHHierarchy:
    """Parse a BVH hierarchy in file order, including every End Site."""

    names: list[str] = []
    parents: list[int] = []
    offsets: list[np.ndarray] = []
    channels: list[tuple[str, ...]] = []
    stack: list[int] = []
    pending_joint: int | None = None

    with Path(bvh_file_path).open("r", encoding="utf-8") as source:
        for raw_line in source:
            line = raw_line.strip()
            if line == "MOTION":
                break
            if not line or line == "HIERARCHY":
                continue

            tokens = line.split()
            if tokens[0] in {"ROOT", "JOINT"}:
                parent = stack[-1] if stack else -1
                names.append(tokens[1])
                parents.append(parent)
                offsets.append(np.zeros(3, dtype=float))
                channels.append(())
                pending_joint = len(names) - 1
            elif line == "End Site":
                if not stack:
                    raise ValueError("End Site outside a joint")
                parent = stack[-1]
                names.append(f"{names[parent]}_end")
                parents.append(parent)
                offsets.append(np.zeros(3, dtype=float))
                channels.append(())
                pending_joint = len(names) - 1
            elif line == "{":
                if pending_joint is None:
                    raise ValueError("opening brace without a joint")
                stack.append(pending_joint)
                pending_joint = None
            elif line == "}":
                if not stack:
                    raise ValueError("unbalanced closing brace")
                stack.pop()
            elif tokens[0] == "OFFSET":
                if not stack:
                    raise ValueError("OFFSET outside a joint")
                offsets[stack[-1]] = np.asarray(tokens[1:4], dtype=float)
            elif tokens[0] == "CHANNELS":
                if not stack:
                    raise ValueError("CHANNELS outside a joint")
                count = int(tokens[1])
                joint_channels = tuple(tokens[2 : 2 + count])
                if len(joint_channels) != count:
                    raise ValueError("truncated CHANNELS declaration")
                channels[stack[-1]] = joint_channels

    if not names or parents[0] != -1 or stack:
        raise ValueError(f"invalid BVH hierarchy: {bvh_file_path}")
    return _BVHHierarchy(names, parents, np.asarray(offsets), channels)


def load_motion_data(bvh_file_path: str) -> np.ndarray:
    """Load the numeric motion matrix following ``Frame Time``."""

    rows: list[list[float]] = []
    in_motion = False
    with Path(bvh_file_path).open("r", encoding="utf-8") as source:
        for raw_line in source:
            line = raw_line.strip()
            if line.startswith("Frame Time"):
                in_motion = True
                continue
            if in_motion and line:
                rows.append([float(value) for value in line.split()])
    if not rows:
        raise ValueError(f"BVH has no motion frames: {bvh_file_path}")
    motion = np.asarray(rows, dtype=float)
    if motion.ndim != 2:
        raise ValueError("BVH motion matrix must be rectangular")
    return motion


def part1_calculate_T_pose(bvh_file_path: str):
    """Return joint names, parent indices, and local rest offsets."""

    hierarchy = _parse_hierarchy(bvh_file_path)
    return hierarchy.names, hierarchy.parents, hierarchy.offsets.copy()


def _local_transforms(
    hierarchy: _BVHHierarchy, frame: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Decode one BVH frame into local translations and rotations."""

    translations = hierarchy.offsets.copy()
    rotations = np.tile(np.array([0.0, 0.0, 0.0, 1.0]), (len(hierarchy.names), 1))
    cursor = 0
    for joint, channel_names in enumerate(hierarchy.channels):
        channel_values = frame[cursor : cursor + len(channel_names)]
        cursor += len(channel_names)
        euler_axes: list[str] = []
        euler_values: list[float] = []
        for name, value in zip(channel_names, channel_values):
            if name.endswith("position"):
                translations[joint, "XYZ".index(name[0].upper())] = value
            elif name.endswith("rotation"):
                euler_axes.append(name[0].upper())
                euler_values.append(value)
        if euler_axes:
            rotations[joint] = R.from_euler(
                "".join(euler_axes), euler_values, degrees=True
            ).as_quat()
    if cursor != len(frame):
        raise ValueError(f"frame has {len(frame)} values but hierarchy consumes {cursor}")
    return translations, rotations


def part2_forward_kinematics(
    joint_name, joint_parent, joint_offset, motion_data, frame_id
):
    """Evaluate one frame of global-space forward kinematics."""

    # The public API predates explicit channel metadata.  The official files
    # have six root channels, three rotation channels for non-end joints, and
    # no channels for names ending in ``_end``.
    channels = []
    for index, name in enumerate(joint_name):
        if index == 0:
            channels.append(
                (
                    "Xposition",
                    "Yposition",
                    "Zposition",
                    "Xrotation",
                    "Yrotation",
                    "Zrotation",
                )
            )
        elif name.endswith("_end"):
            channels.append(())
        else:
            channels.append(("Xrotation", "Yrotation", "Zrotation"))
    hierarchy = _BVHHierarchy(
        list(joint_name),
        list(joint_parent),
        np.asarray(joint_offset, dtype=float),
        channels,
    )
    frame = np.asarray(motion_data, dtype=float)[frame_id]
    local_positions, local_rotations = _local_transforms(hierarchy, frame)

    joint_positions = np.zeros((len(joint_name), 3), dtype=float)
    joint_orientations = np.zeros((len(joint_name), 4), dtype=float)
    for joint, parent in enumerate(joint_parent):
        local_rotation = R.from_quat(local_rotations[joint])
        if parent == -1:
            joint_positions[joint] = local_positions[joint]
            joint_orientations[joint] = local_rotation.as_quat()
        else:
            parent_rotation = R.from_quat(joint_orientations[parent])
            joint_positions[joint] = (
                joint_positions[parent] + parent_rotation.apply(local_positions[joint])
            )
            joint_orientations[joint] = (parent_rotation * local_rotation).as_quat()
    return joint_positions, joint_orientations


def part3_retarget_func(T_pose_bvh_path: str, A_pose_bvh_path: str) -> np.ndarray:
    """Retarget the supplied A-pose motion onto the T-pose channel order.

    The source A-pose encodes its arm rest shape in offsets.  On the T-pose
    skeleton those same child directions are obtained by fixed shoulder-local
    rotations of -45 degrees (left) and +45 degrees (right).  All animated
    rotations are mapped by joint name so differing hierarchy order is safe.
    """

    target = _parse_hierarchy(T_pose_bvh_path)
    source = _parse_hierarchy(A_pose_bvh_path)
    source_motion = load_motion_data(A_pose_bvh_path)
    source_index = {name: i for i, name in enumerate(source.names)}
    if set(target.names) != set(source.names):
        missing = set(target.names).symmetric_difference(source.names)
        raise ValueError(f"incompatible skeleton joints: {sorted(missing)}")

    # Decode source channel spans once.  Output follows target channel order,
    # which is what part2_forward_kinematics expects with the T-pose hierarchy.
    source_slices: list[slice] = []
    cursor = 0
    for channel_names in source.channels:
        source_slices.append(slice(cursor, cursor + len(channel_names)))
        cursor += len(channel_names)

    output = np.zeros((source_motion.shape[0], sum(map(len, target.channels))))
    out_cursor = 0
    shoulder_basis = {
        "lShoulder": R.from_euler("Z", -45.0, degrees=True),
        "rShoulder": R.from_euler("Z", 45.0, degrees=True),
    }
    for target_joint, target_channels in enumerate(target.channels):
        count = len(target_channels)
        if not count:
            continue
        name = target.names[target_joint]
        source_joint = source_index[name]
        source_channels = source.channels[source_joint]
        if tuple(target_channels) != tuple(source_channels):
            raise ValueError(f"channel mismatch for {name}")
        values = source_motion[:, source_slices[source_joint]].copy()
        if name in shoulder_basis:
            rotation_start = next(
                i for i, channel in enumerate(source_channels) if channel.endswith("rotation")
            )
            source_rotation = R.from_euler(
                "XYZ", values[:, rotation_start : rotation_start + 3], degrees=True
            )
            values[:, rotation_start : rotation_start + 3] = (
                shoulder_basis[name] * source_rotation
            ).as_euler("XYZ", degrees=True)
        output[:, out_cursor : out_cursor + count] = values
        out_cursor += count
    return output
