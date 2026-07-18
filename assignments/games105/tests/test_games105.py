"""Fixed headless acceptance tests for the four public GAMES105 labs."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest
from scipy.spatial.transform import Rotation as R


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games105"
COMMIT = "442b13ad9c50544889236d6541358c9c752f8458"


def _load(path: Path, name: str):
    assert path.is_file(), f"missing solution module: {path}"
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _assert_quaternions_normalized(quaternions: np.ndarray, atol: float = 1e-7):
    assert np.isfinite(quaternions).all()
    assert np.allclose(np.linalg.norm(quaternions, axis=-1), 1.0, atol=atol)


def test_lab1_bvh_parser_fk_and_retarget_match_fixed_walk_frame():
    lab = COURSE / "lab1"
    answers = _load(lab / "Lab1_FK_answers.py", "games105_lab1_fk")
    walk = lab / "data" / "walk60.bvh"
    apose = lab / "data" / "A_pose_run.bvh"
    assert walk.is_file() and apose.is_file()

    names, parents, offsets = answers.part1_calculate_T_pose(str(walk))
    assert len(names) == len(parents) == len(offsets) == 25
    assert names[:6] == [
        "RootJoint",
        "lHip",
        "lKnee",
        "lAnkle",
        "lToeJoint",
        "lToeJoint_end",
    ]
    assert parents[0] == -1
    assert all(parent < child for child, parent in enumerate(parents) if child)
    assert np.allclose(offsets[2], [0.0, -0.41, 0.0])

    motion = answers.load_motion_data(str(walk))
    assert motion.shape == (182, 63)
    positions, orientations = answers.part2_forward_kinematics(
        names, parents, offsets, motion, 0
    )
    assert positions.shape == (25, 3)
    assert orientations.shape == (25, 4)
    _assert_quaternions_normalized(orientations)
    golden = {
        "RootJoint": [-0.001735, 0.855388, 0.315499],
        "lWrist": [0.18082806384447947, 0.7658663598550847, 0.5820401248710954],
        "lToeJoint_end": [0.024415764694373707, -0.008470140717150187, 0.21911426446991833],
        "torso_head_end": [0.006067623006204778, 1.5203940153555844, 0.38039342755127664],
    }
    for name, expected in golden.items():
        assert np.allclose(positions[names.index(name)], expected, atol=1e-9)
    for child in range(1, len(names)):
        distance = np.linalg.norm(positions[child] - positions[parents[child]])
        assert np.isclose(distance, np.linalg.norm(offsets[child]), atol=1e-8)

    retargeted = answers.part3_retarget_func(str(walk), str(apose))
    apose_motion = answers.load_motion_data(str(apose))
    assert retargeted.shape == apose_motion.shape
    assert np.isfinite(retargeted).all()
    assert np.allclose(retargeted[:, :6], apose_motion[:, :6])
    assert not np.allclose(retargeted, apose_motion)


class _IKMeta:
    def __init__(self):
        self.joint_name = ["root", "mid", "end"]
        self.joint_parent = [-1, 0, 1]
        self.joint_initial_position = np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]]
        )
        self.root_joint = "root"
        self.end_joint = "end"

    def get_path_from_root_to_end(self):
        return [0, 1, 2], self.joint_name, [], [0, 1, 2]


def test_lab1_ccd_ik_reaches_targets_and_preserves_chain_lengths():
    lab = COURSE / "lab1"
    answers = _load(lab / "Lab2_IK_answers.py", "games105_lab1_ik")
    meta = _IKMeta()
    initial_positions = meta.joint_initial_position.copy()
    initial_orientations = np.tile([0.0, 0.0, 0.0, 1.0], (3, 1))
    target = np.array([1.0, 1.0, 0.0])

    positions, orientations = answers.part1_inverse_kinematics(
        meta, initial_positions.copy(), initial_orientations.copy(), target
    )
    assert np.linalg.norm(positions[-1] - target) <= 0.01
    assert np.allclose(positions[0], initial_positions[0])
    assert np.allclose(np.linalg.norm(np.diff(positions, axis=0), axis=1), [1.0, 1.0])
    _assert_quaternions_normalized(orientations)

    positions2, orientations2 = answers.part2_inverse_kinematics(
        meta,
        initial_positions.copy(),
        initial_orientations.copy(),
        relative_x=1.0,
        relative_z=0.0,
        target_height=1.0,
    )
    assert np.linalg.norm(positions2[-1] - target) <= 0.01
    assert np.allclose(positions2[0], initial_positions[0])
    _assert_quaternions_normalized(orientations2)


def test_lab2_alignment_blending_and_concatenation_are_continuous():
    lab = COURSE / "lab2"
    answers = _load(lab / "answer_task1.py", "games105_lab2_motion")
    walk = answers.BVHMotion(str(lab / "motion_material" / "walk_forward.bvh"))
    run = answers.BVHMotion(str(lab / "motion_material" / "run_forward.bvh"))
    walk_before = walk.joint_position.copy(), walk.joint_rotation.copy()

    aligned = walk.translation_and_rotation(10, np.array([3.0, -2.0]), np.array([2.0, 2.0]))
    translations, orientations = aligned.batch_forward_kinematics()
    assert np.allclose(translations[10, 0, [0, 2]], [3.0, -2.0], atol=1e-8)
    forward = R.from_quat(orientations[10, 0]).apply([0.0, 0.0, 1.0])[[0, 2]]
    assert np.allclose(forward / np.linalg.norm(forward), [2**-0.5, 2**-0.5], atol=1e-7)
    assert np.array_equal(walk.joint_position, walk_before[0])
    assert np.array_equal(walk.joint_rotation, walk_before[1])

    alpha = np.linspace(0.0, 1.0, 37)
    blended = answers.blend_two_motions(walk, run, alpha)
    assert blended.motion_length == 37
    _assert_quaternions_normalized(blended.joint_rotation)
    assert np.allclose(blended.joint_position[0], walk.joint_position[0])
    run_copy = run.raw_copy()
    run_copy.adjust_joint_name(walk.joint_name)
    assert np.allclose(blended.joint_position[-1], run_copy.joint_position[-1])

    joined = answers.concatenate_two_motions(walk, run, mix_frame1=30, mix_time=20)
    _assert_quaternions_normalized(joined.joint_rotation)
    assert joined.motion_length >= 31
    seam_translation = np.linalg.norm(
        joined.joint_position[30, 0] - joined.joint_position[29, 0]
    )
    seam_rotation = (
        R.from_quat(joined.joint_rotation[29])
        .inv()
        * R.from_quat(joined.joint_rotation[30])
    ).magnitude()
    assert seam_translation < 0.15
    assert float(np.max(seam_rotation)) < np.deg2rad(35.0)


class _DummyController:
    move_speed = np.array([1.75, 1.5, 1.25])

    def set_pos(self, value):
        self.position = np.asarray(value)

    def set_rot(self, value):
        self.rotation = np.asarray(value)


def test_lab2_character_controller_tracks_requested_root_state(monkeypatch):
    lab = COURSE / "lab2"
    monkeypatch.chdir(lab)
    sys.modules.pop("answer_task1", None)
    controller_module = _load(lab / "answer_task2.py", "games105_lab2_controller")
    controller = controller_module.CharacterController(_DummyController())
    desired_positions = np.array([[5.0 + i, 0.0, -3.0 + i * 0.25] for i in range(6)])
    desired_rotation = R.from_euler("Y", 90.0, degrees=True).as_quat()
    desired_rotations = np.tile(desired_rotation, (6, 1))
    desired_velocities = np.tile([1.0, 0.0, 0.25], (6, 1))
    desired_angular = np.zeros((6, 3))
    names, translations, orientations = controller.update_state(
        desired_positions,
        desired_rotations,
        desired_velocities,
        desired_angular,
        current_gait=1,
    )
    assert len(names) == len(translations) == len(orientations)
    assert np.linalg.norm(translations[0, [0, 2]] - desired_positions[0, [0, 2]]) < 0.5
    facing = R.from_quat(orientations[0]).apply([0.0, 0.0, 1.0])[[0, 2]]
    desired_facing = R.from_quat(desired_rotation).apply([0.0, 0.0, 1.0])[[0, 2]]
    assert np.dot(facing, desired_facing) > 0.9
    _assert_quaternions_normalized(orientations)


def test_labs_linear_blend_skinning_matches_rigid_and_weighted_cases():
    lab = COURSE / "labs"
    answers = _load(lab / "answer_task1.py", "games105_labs_skinning")
    rest_joints = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    vertices = np.array([[0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [0.5, 1.0, 0.0]])
    indices = np.array([[0, 0, 0, 0], [1, 1, 1, 1], [0, 1, 0, 1]])
    weights = np.array([[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [0.25, 0.75, 0.0, 0.0]])
    current_joints = np.array([[1.0, 0.0, 0.0], [1.0, 1.0, 0.0]])
    orientations = np.tile([0.0, 0.0, 0.0, 1.0], (2, 1))
    skinned = answers.skinning(
        current_joints,
        orientations,
        rest_joints,
        vertices,
        indices,
        weights,
    )
    expected = np.array([[1.0, 1.0, 0.0], [1.0, 2.0, 0.0], [0.75, 1.75, 0.0]])
    assert np.allclose(skinned, expected)
    assert np.isfinite(skinned).all()

    rotated = answers.skinning(
        np.array([[0.0, 0.0, 0.0]]),
        R.from_euler("Z", [90.0], degrees=True).as_quat(),
        np.array([[0.0, 0.0, 0.0]]),
        np.array([[1.0, 0.0, 0.0]]),
        np.array([[0, 0, 0, 0]]),
        np.array([[1.0, 0.0, 0.0, 0.0]]),
    )
    assert np.allclose(rotated, [[0.0, 1.0, 0.0]], atol=1e-8)


class _PhysicsInfo:
    def __init__(self):
        self.parent_index = np.array([-1] + list(range(19)))
        self.joint_name = ["Root"] + [f"Joint{i}" for i in range(1, 20)]
        self.joint_name[9] = "lToeJoint"
        self.joint_name[10] = "rToeJoint"
        self.orientation = np.tile([0.0, 0.0, 0.0, 1.0], (20, 1))
        self.angular_velocity = np.zeros((20, 3))
        self.root_position = np.zeros(3)
        self.root_velocity = np.zeros(3)
        self.positions = np.zeros((20, 3))
        self.positions[:, 1] = np.linspace(1.0, 0.0, 20)
        self.positions[9] = [-0.1, 0.0, 0.1]
        self.positions[10] = [0.1, 0.0, 0.1]

    def get_joint_orientation(self):
        return self.orientation.copy()

    def get_body_angular_velocity(self):
        return self.angular_velocity.copy()

    def get_root_pos_and_vel(self):
        return self.root_position.copy(), self.root_velocity.copy()

    def get_joint_translation(self):
        return self.positions.copy()


def test_lab3_pd_root_and_static_balance_controllers_are_finite(monkeypatch):
    lab = COURSE / "lab3"
    monkeypatch.chdir(lab)
    answers = _load(lab / "answer_task1.py", "games105_lab3_control")
    physics = _PhysicsInfo()
    target_pose = physics.orientation.copy()
    assert np.allclose(answers.part1_cal_torque(target_pose, physics), 0.0)

    target_pose[1] = R.from_euler("Z", 45.0, degrees=True).as_quat()
    torque = answers.part1_cal_torque(target_pose, physics, kp=100.0, kd=10.0)
    assert torque.shape == (20, 3)
    assert np.isfinite(torque).all()
    assert torque[1, 2] > 0.0
    assert np.max(np.linalg.norm(torque, axis=1)) <= 1000.0

    physics.angular_velocity[1, 2] = 2.0
    damped = answers.part1_cal_torque(physics.orientation, physics, kp=100.0, kd=10.0)
    assert damped[1, 2] < 0.0

    force, root_torque = answers.part2_cal_float_base_torque(
        np.array([1.0, 2.0, 3.0]), target_pose, physics, root_kp=100.0, root_kd=10.0
    )
    assert np.all(force > 0.0)
    assert np.isfinite(root_torque).all()

    sys.modules.pop("answer_task1", None)
    walker = _load(lab / "answer_task2.py", "games105_lab3_walker")
    motion_value = walker.WalkingController.build_kargs()["motion"]
    assert "\\" not in str(motion_value)
    assert (lab / Path(motion_value)).is_file()

    metrics = json.loads((COURSE / "results" / "lab3" / "headless-metrics.json").read_text())
    assert metrics["source_commit"] == COMMIT
    assert metrics["steps"] >= 1920
    assert metrics["finite"] is True
    assert metrics["max_root_error"] < 0.25
    assert metrics["max_tilt_radians"] < 0.35


def test_results_are_reproducible_and_generator_preserves_occupied_dirs(tmp_path: Path):
    generator = COURSE / "tools" / "generate_results.py"
    assert generator.is_file(), f"missing result generator: {generator}"
    first, second = tmp_path / "first", tmp_path / "second"
    for output in (first, second):
        result = subprocess.run(
            [sys.executable, str(generator), "--output", str(output)],
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "PYTHONHASHSEED": "0"},
        )
        assert result.returncode == 0, result.stdout + result.stderr
    assert _tree_digest(first) == _tree_digest(second)
    expected = {
        "lab1/fk-frame.json",
        "lab1/ik-convergence.json",
        "lab2/motion-continuity.json",
        "labs/skinning.json",
        "lab3/headless-metrics.json",
    }
    assert {p.relative_to(first).as_posix() for p in first.rglob("*") if p.is_file()} == expected

    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "user-data"
    sentinel.write_text("keep", encoding="utf-8")
    rejected = subprocess.run(
        [sys.executable, str(generator), "--output", str(occupied)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rejected.returncode != 0
    assert sentinel.read_text(encoding="utf-8") == "keep"

