#!/usr/bin/env python3
"""Generate deterministic numerical evidence for all four GAMES105 labs."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation as R


COURSE = Path(__file__).resolve().parents[1]
SOURCE_COMMIT = '442b13ad9c50544889236d6541358c9c752f8458'


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def _fk_payload() -> dict:
    lab = COURSE / 'lab1'
    answer = _load(lab / 'Lab1_FK_answers.py', 'games105_result_fk')
    walk = lab / 'data' / 'walk60.bvh'
    names, parents, offsets = answer.part1_calculate_T_pose(str(walk))
    motion = answer.load_motion_data(str(walk))
    positions, orientations = answer.part2_forward_kinematics(
        names, parents, offsets, motion, 0
    )
    link_errors = [
        abs(
            np.linalg.norm(positions[joint] - positions[parent])
            - np.linalg.norm(offsets[joint])
        )
        for joint, parent in enumerate(parents)
        if parent >= 0
    ]
    selected = {
        name: positions[names.index(name)].tolist()
        for name in ('RootJoint', 'lWrist', 'lToeJoint_end', 'torso_head_end')
    }
    return {
        'source_commit': SOURCE_COMMIT,
        'frame': 0,
        'joint_count': len(names),
        'selected_global_positions': selected,
        'max_link_length_error': float(max(link_errors)),
        'max_quaternion_norm_error': float(
            np.max(np.abs(np.linalg.norm(orientations, axis=1) - 1.0))
        ),
    }


def _ik_payload() -> dict:
    lab = COURSE / 'lab1'
    answer = _load(lab / 'Lab2_IK_answers.py', 'games105_result_ik')

    class Meta:
        joint_name = ['root', 'mid', 'end']
        joint_parent = [-1, 0, 1]
        joint_initial_position = np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]]
        )
        root_joint = 'root'
        end_joint = 'end'

        @staticmethod
        def get_path_from_root_to_end():
            return [0, 1, 2], Meta.joint_name, [], [0, 1, 2]

    initial = Meta.joint_initial_position.copy()
    orientations = np.tile([0.0, 0.0, 0.0, 1.0], (3, 1))
    target = np.array([1.0, 1.0, 0.0])
    solved, solved_orientation = answer.part1_inverse_kinematics(
        Meta(), initial, orientations, target
    )
    return {
        'source_commit': SOURCE_COMMIT,
        'target': target.tolist(),
        'initial_endpoint_error': float(np.linalg.norm(initial[-1] - target)),
        'final_endpoint_error': float(np.linalg.norm(solved[-1] - target)),
        'link_lengths': np.linalg.norm(np.diff(solved, axis=0), axis=1).tolist(),
        'max_quaternion_norm_error': float(
            np.max(np.abs(np.linalg.norm(solved_orientation, axis=1) - 1.0))
        ),
    }


def _motion_payload() -> dict:
    lab = COURSE / 'lab2'
    answer = _load(lab / 'answer_task1.py', 'games105_result_motion')
    walk = answer.BVHMotion(str(lab / 'motion_material' / 'walk_forward.bvh'))
    run = answer.BVHMotion(str(lab / 'motion_material' / 'run_forward.bvh'))
    joined = answer.concatenate_two_motions(walk, run, 30, 20)
    translations, orientations = joined.batch_forward_kinematics()
    seam_translation = np.linalg.norm(
        translations[30, 0] - translations[29, 0]
    )
    seam_rotation = (
        R.from_quat(orientations[29]).inv()
        * R.from_quat(orientations[30])
    ).magnitude()
    aligned = walk.translation_and_rotation(
        10, np.array([3.0, -2.0]), np.array([2.0, 2.0])
    )
    aligned_translation, aligned_orientation = aligned.batch_forward_kinematics()
    facing = R.from_quat(aligned_orientation[10, 0]).apply([0.0, 0.0, 1.0])
    return {
        'source_commit': SOURCE_COMMIT,
        'joined_frames': joined.motion_length,
        'seam_translation': float(seam_translation),
        'max_seam_rotation_radians': float(np.max(seam_rotation)),
        'alignment_position_error': float(
            np.linalg.norm(aligned_translation[10, 0, [0, 2]] - [3.0, -2.0])
        ),
        'alignment_facing_xz': (
            facing[[0, 2]] / np.linalg.norm(facing[[0, 2]])
        ).tolist(),
        'max_quaternion_norm_error': float(
            np.max(np.abs(np.linalg.norm(joined.joint_rotation, axis=-1) - 1.0))
        ),
    }


def _skinning_payload() -> dict:
    lab = COURSE / 'labs'
    answer = _load(lab / 'answer_task1.py', 'games105_result_skinning')
    rest_joints = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    vertices = np.array(
        [[0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [0.5, 1.0, 0.0]]
    )
    indices = np.array([[0, 0, 0, 0], [1, 1, 1, 1], [0, 1, 0, 1]])
    weights = np.array(
        [[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [0.25, 0.75, 0.0, 0.0]]
    )
    result = answer.skinning(
        np.array([[1.0, 0.0, 0.0], [1.0, 1.0, 0.0]]),
        np.tile([0.0, 0.0, 0.0, 1.0], (2, 1)),
        rest_joints,
        vertices,
        indices,
        weights,
    )
    expected = np.array(
        [[1.0, 1.0, 0.0], [1.0, 2.0, 0.0], [0.75, 1.75, 0.0]]
    )
    return {
        'source_commit': SOURCE_COMMIT,
        'vertices': result.tolist(),
        'max_analytical_error': float(np.max(np.abs(result - expected))),
        'finite': bool(np.isfinite(result).all()),
        'non_collapsed_extent': float(np.linalg.norm(np.ptp(result, axis=0))),
    }


def _stability_payload() -> dict:
    module = _load(
        COURSE / 'lab3' / 'headless_stability.py', 'games105_result_stability'
    )
    payload = module.simulate_static_balance()
    payload.update(
        {
            'source_commit': SOURCE_COMMIT,
            'model': 'deterministic reduced-order static-balance integration',
        }
    )
    return payload


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + '\n',
        encoding='utf-8',
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        if not output.is_dir():
            parser.error(f'output exists and is not a directory: {output}')
        if any(output.iterdir()):
            parser.error(f'refusing to write into non-empty directory: {output}')
    else:
        output.mkdir(parents=True)

    payloads = {
        'lab1/fk-frame.json': _fk_payload(),
        'lab1/ik-convergence.json': _ik_payload(),
        'lab2/motion-continuity.json': _motion_payload(),
        'labs/skinning.json': _skinning_payload(),
        'lab3/headless-metrics.json': _stability_payload(),
    }
    for relative_path, payload in payloads.items():
        _write_json(output / relative_path, payload)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
