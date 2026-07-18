"""Additional regressions discovered while auditing the fixed GAMES105 gate."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest


COURSE = Path(__file__).resolve().parents[1]


def _load_ik():
    path = COURSE / 'lab1' / 'Lab2_IK_answers.py'
    spec = importlib.util.spec_from_file_location('games105_edge_ik', path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_lab3_answers():
    path = COURSE / 'lab3' / 'answer_task1.py'
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location('games105_edge_lab3', path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def _load_smoke_runner():
    path = COURSE / 'tools' / 'run_original_smokes.py'
    spec = importlib.util.spec_from_file_location('games105_edge_smoke_runner', path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _StraightChain:
    joint_name = ['root', 'mid', 'end']
    joint_parent = [-1, 0, 1]
    root_joint = 'root'
    end_joint = 'end'

    def get_path_from_root_to_end(self):
        return [0, 1, 2], self.joint_name, [], [0, 1, 2]


def test_ccd_escapes_collinear_singularity_for_reachable_inner_target():
    answers = _load_ik()
    positions = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [2.0, 0.0, 0.0]]
    )
    orientations = np.tile([0.0, 0.0, 0.0, 1.0], (3, 1))
    target = np.array([1.0, 0.0, 0.0])

    solved, solved_orientation = answers.part1_inverse_kinematics(
        _StraightChain(), positions, orientations, target
    )

    assert np.linalg.norm(solved[-1] - target) <= 0.01
    assert np.allclose(solved[0], positions[0])
    assert np.allclose(np.linalg.norm(np.diff(solved, axis=0), axis=1), [1.0, 1.0])
    assert np.allclose(np.linalg.norm(solved_orientation, axis=1), 1.0)


class _StaticBalancePhysics:
    joint_name = [
        'RootJoint',
        'pelvis_lowerback',
        'lowerback_torso',
        'rHip',
        'lHip',
        'rKnee',
        'lKnee',
        'rAnkle',
        'lAnkle',
        'rToeJoint',
        'lToeJoint',
    ]
    parent_index = np.array([-1, 0, 1, 0, 0, 3, 4, 5, 6, 7, 8])

    def __init__(self):
        self.positions = np.zeros((len(self.joint_name), 3))
        self.positions[9] = [0.1, 0.0, 0.1]
        self.positions[10] = [-0.1, 0.0, 0.1]

    def get_joint_translation(self):
        return self.positions.copy()

    @staticmethod
    def get_root_pos_and_vel():
        return np.array([0.0, 0.9, -0.1]), np.zeros(3)


def test_static_balance_applies_corrective_reaction_to_parent_bodies():
    answers = _load_lab3_answers()
    physics = _StaticBalancePhysics()
    torque = answers._add_static_balance(
        np.zeros((len(physics.joint_name), 3)),
        np.array([0.0, 0.9, 0.0]),
        physics,
    )

    # Viewer.set_torque applies +tau to the child foot and -tau to its parent.
    # A backward-displaced root needs a positive-X parent reaction, so the
    # generalized ankle torque passed to the viewer must be negative and large
    # enough to overcome the rig's weight-scale gravitational moment.
    assert torque[7, 0] < -100.0
    assert torque[8, 0] < -100.0
    assert np.allclose(torque[[0, 9, 10]], 0.0)


def test_lab3_genuine_ode_static_balance_stays_upright(tmp_path: Path):
    runner = COURSE / 'tools' / 'run_original_smokes.py'
    output = tmp_path / 'lab3-original'
    result = subprocess.run(
        [
            sys.executable,
            str(runner),
            '--lab',
            'lab3',
            '--window',
            'offscreen',
            '--frames',
            '180',
            '--output-dir',
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    metrics = json.loads((output / 'lab3-offscreen.json').read_text())
    assert metrics['ode_substeps'] == 5760
    assert metrics['root_end'][1] > 0.75
    assert metrics['root_tilt_radians'] < 0.35
    assert metrics['root_displacement'] < 0.35


def test_original_smoke_rejects_a_fallen_lab3_trajectory():
    runner = _load_smoke_runner()
    fallen = {
        'finite_state': True,
        'min_root_height': 0.03,
        'max_root_tilt_radians': 1.56,
        'max_root_displacement': 1.31,
    }
    with pytest.raises(RuntimeError, match='static-standing'):
        runner._assert_semantic_success('lab3', fallen)

    standing = {
        'finite_state': True,
        'min_root_height': 0.90,
        'max_root_tilt_radians': 0.06,
        'max_root_displacement': 0.04,
    }
    runner._assert_semantic_success('lab3', standing)


def test_publication_retains_license_and_excludes_oversized_bam():
    repository = COURSE.parents[1]
    published_license = COURSE / 'LICENSE'
    assert published_license.is_file()
    assert hashlib.sha256(published_license.read_bytes()).hexdigest() == (
        '9d0b6a06d1a26f91023a7128e2a4ea7096fb533761f5f6fca7a7ea0f02f173bc'
    )

    asset = COURSE / 'labs/material/test.bam'
    ignore_rule = '/assignments/games105/labs/material/test.bam'
    ignore_lines = {
        line.strip()
        for line in (repository / '.gitignore').read_text(encoding='utf-8').splitlines()
        if line.strip() and not line.lstrip().startswith('#')
    }
    assert ignore_rule in ignore_lines
    if asset.exists():
        assert asset.stat().st_size > 100 * 1024 * 1024
