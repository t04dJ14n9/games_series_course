#!/usr/bin/env python3
"""Run bounded Panda3D smokes against the copied official GAMES105 viewers.

Each invocation handles one lab because Panda3D's ShowBase is process-global.
Use ``--window offscreen`` for CI/headless integration and ``onscreen`` for the
bounded visible lane.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import sys

import numpy as np


COURSE = Path(__file__).resolve().parents[1]
SOURCE_COMMIT = '442b13ad9c50544889236d6541358c9c752f8458'


def _configure(window: str) -> None:
    from panda3d.core import loadPrcFileData

    loadPrcFileData('', f'window-type {window}')
    loadPrcFileData('', 'audio-library-name null')
    loadPrcFileData('', 'sync-video false')
    loadPrcFileData('', 'win-size 800 600')
    loadPrcFileData('', 'show-frame-rate-meter false')
    loadPrcFileData('', 'notify-level warning')


def _step_and_capture(
    viewer, frames: int, screenshot: Path, frame_observer=None
) -> dict:
    from panda3d.core import Filename, PNMImage

    # Official viewers enable a live FPS overlay.  It is useful interactively
    # but makes an otherwise identical bounded frame hash wall-clock dependent.
    viewer.setFrameRateMeter(False)
    for _ in range(frames):
        viewer.taskMgr.step()
        viewer.graphicsEngine.renderFrame()
        if frame_observer is not None:
            frame_observer()
    image = PNMImage()
    if not viewer.win.getScreenshot(image):
        raise RuntimeError('Panda3D failed to capture the smoke frame')
    screenshot.parent.mkdir(parents=True, exist_ok=True)
    if not image.write(Filename.fromOsSpecific(str(screenshot))):
        raise RuntimeError(f'failed to write screenshot: {screenshot}')
    return {
        'screenshot': screenshot.name,
        'screenshot_sha256': hashlib.sha256(screenshot.read_bytes()).hexdigest(),
        'width': image.getXSize(),
        'height': image.getYSize(),
    }


def _lab1(window: str, frames: int, screenshot: Path) -> dict:
    from scipy.spatial.transform import Rotation as R
    from viewer import SimpleViewer
    from Lab1_FK_answers import (
        load_motion_data,
        part1_calculate_T_pose,
        part2_forward_kinematics,
    )
    from Lab2_IK_answers import part1_inverse_kinematics
    from task2_inverse_kinematics import MetaData

    viewer = SimpleViewer(windowType=window)
    try:
        names, parents, offsets = part1_calculate_T_pose('data/walk60.bvh')
        motion = load_motion_data('data/walk60.bvh')
        positions, orientations = part2_forward_kinematics(
            names, parents, offsets, motion, 0
        )
        end = names.index('lWrist')
        target = positions[end] + np.array([0.04, 0.04, -0.02])
        metadata = MetaData(
            names, parents, positions.copy(), 'RootJoint', 'lWrist'
        )
        solved_positions, solved_orientations = part1_inverse_kinematics(
            metadata, positions, orientations, target
        )
        viewer.show_pose(names, solved_positions, solved_orientations)
        capture = _step_and_capture(viewer, frames, screenshot)
        capture.update(
            {
                'fk_root': solved_positions[0].tolist(),
                'ik_target': target.tolist(),
                'ik_endpoint_error': float(
                    np.linalg.norm(solved_positions[end] - target)
                ),
                'max_quaternion_norm_error': float(
                    np.max(
                        np.abs(np.linalg.norm(solved_orientations, axis=1) - 1.0)
                    )
                ),
            }
        )
        return capture
    finally:
        viewer.destroy()


def _lab2(window: str, frames: int, screenshot: Path) -> dict:
    from Viewer.controller import Controller, SimpleViewer
    from answer_task2 import CharacterController
    from task2_interactive_character import InteractiveUpdate

    viewer = SimpleViewer(windowType=window)
    try:
        trajectory_controller = Controller(viewer)
        # Drive the official controller forward without relying on an attached
        # keyboard/gamepad.  Its own smoothing predicts the desired trajectory.
        trajectory_controller.input_device.input_vel[:] = [0.0, 0.0, 1.0]
        character = CharacterController(trajectory_controller)
        update = InteractiveUpdate(viewer, trajectory_controller, character)
        viewer.addTask(update.update)
        capture = _step_and_capture(viewer, frames, screenshot)
        capture.update(
            {
                'controller_state': character.current_state,
                'character_root': np.asarray(character.cur_root_pos).tolist(),
                'character_facing_quaternion': np.asarray(
                    character.cur_root_rot
                ).tolist(),
            }
        )
        return capture
    finally:
        viewer.destroy()


def _labs(window: str, frames: int, screenshot: Path) -> dict:
    from Viewer.mesh_viewer import MeshViewer
    from answer_task1 import skinning
    from bvh_utils import BVHMotion

    viewer = MeshViewer(windowType=window)
    try:
        _, names, indices, weights = viewer.get_skinning_matrix()
        motion = BVHMotion('motion_material/motion.bvh')
        motion.adjust_joint_name(names)
        translations, orientations = motion.batch_forward_kinematics()
        vertices = skinning(
            translations[0],
            orientations[0],
            motion.get_T_pose(),
            viewer.init_abs_position,
            indices,
            weights,
        )
        viewer.set_vertex_position(vertices)
        capture = _step_and_capture(viewer, frames, screenshot)
        capture.update(
            {
                'asset': 'material/test.bam',
                'vertex_count': len(vertices),
                'finite_vertices': bool(np.isfinite(vertices).all()),
                'vertex_extent': np.ptp(vertices, axis=0).tolist(),
            }
        )
        return capture
    finally:
        viewer.destroy()


def _lab3(window: str, frames: int, screenshot: Path) -> dict:
    from scipy.spatial.transform import Rotation as R
    from Viewer.viewer import SimpleViewer
    from task1_standing import part3_static_balance

    viewer = SimpleViewer(
        float_base=True, substep=32, windowType=window
    )
    try:
        part3_static_balance(viewer, 0)
        start_position = np.asarray(viewer.get_root_pos_vel()[0]).copy()
        min_root_height = float('inf')
        max_root_tilt = 0.0
        max_root_displacement = 0.0
        finite_state = True

        def observe_state() -> None:
            nonlocal min_root_height
            nonlocal max_root_tilt
            nonlocal max_root_displacement
            nonlocal finite_state
            root_position = np.asarray(viewer.get_root_pos_vel()[0])
            root_quaternion = np.asarray(
                viewer.get_physics_joint_orientations()[0]
            )
            state = np.concatenate((root_position, root_quaternion))
            finite_state = finite_state and bool(np.isfinite(state).all())
            if not finite_state:
                return
            up = R.from_quat(root_quaternion).apply([0.0, 1.0, 0.0])
            tilt = np.arccos(
                np.clip(np.dot(up, [0.0, 1.0, 0.0]), -1.0, 1.0)
            )
            min_root_height = min(min_root_height, float(root_position[1]))
            max_root_tilt = max(max_root_tilt, float(tilt))
            max_root_displacement = max(
                max_root_displacement,
                float(np.linalg.norm(root_position - start_position)),
            )

        observe_state()
        capture = _step_and_capture(
            viewer, frames, screenshot, frame_observer=observe_state
        )
        end_position = np.asarray(viewer.get_root_pos_vel()[0]).copy()
        root_quaternion = np.asarray(
            viewer.get_physics_joint_orientations()[0]
        )
        up = R.from_quat(root_quaternion).apply([0.0, 1.0, 0.0])
        tilt = np.arccos(np.clip(np.dot(up, [0.0, 1.0, 0.0]), -1.0, 1.0))
        capture.update(
            {
                'ode_substeps': frames * viewer.substep,
                'root_start': start_position.tolist(),
                'root_end': end_position.tolist(),
                'root_displacement': float(
                    np.linalg.norm(end_position - start_position)
                ),
                'root_tilt_radians': float(tilt),
                'finite_state': finite_state,
                'min_root_height': min_root_height,
                'max_root_tilt_radians': max_root_tilt,
                'max_root_displacement': max_root_displacement,
            }
        )
        return capture
    finally:
        viewer.destroy()


def _assert_semantic_success(lab: str, detail: dict) -> None:
    """Reject rendered runs whose numerical outcome fails the lab objective."""

    if lab != 'lab3':
        return
    required = (
        'finite_state',
        'min_root_height',
        'max_root_tilt_radians',
        'max_root_displacement',
    )
    missing = [name for name in required if name not in detail]
    if missing:
        raise RuntimeError(
            f'lab3 static-standing smoke is missing metrics: {missing}'
        )
    violations = []
    if detail['finite_state'] is not True:
        violations.append('state is non-finite')
    if not np.isfinite(detail['min_root_height']) or detail['min_root_height'] < 0.75:
        violations.append(f"min root height {detail['min_root_height']!r} < 0.75")
    if (
        not np.isfinite(detail['max_root_tilt_radians'])
        or detail['max_root_tilt_radians'] > 0.35
    ):
        violations.append(
            f"max root tilt {detail['max_root_tilt_radians']!r} > 0.35 rad"
        )
    if (
        not np.isfinite(detail['max_root_displacement'])
        or detail['max_root_displacement'] > 0.35
    ):
        violations.append(
            f"max root displacement {detail['max_root_displacement']!r} > 0.35"
        )
    if violations:
        raise RuntimeError(
            'lab3 static-standing semantic check failed: ' + '; '.join(violations)
        )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--lab', required=True, choices=['lab1', 'lab2', 'labs', 'lab3'])
    parser.add_argument('--window', choices=['offscreen', 'onscreen'], default='offscreen')
    parser.add_argument('--frames', type=int, default=12)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error('--frames must be positive')

    # Resolve before changing into the lab; callers may supply a repo-relative
    # evidence directory.
    output_directory = args.output_dir.resolve()
    _configure(args.window)
    lab_directory = COURSE / args.lab
    os.chdir(lab_directory)
    sys.path.insert(0, str(lab_directory))
    # Panda seeds model-path from the executing script directory (tools/), not
    # from a later chdir.  Make the official lab-relative material paths visible.
    from panda3d.core import Filename, getModelPath
    getModelPath().prependDirectory(Filename.fromOsSpecific(str(lab_directory)))
    screenshot = output_directory / f'{args.lab}-{args.window}.png'
    runner = {
        'lab1': _lab1,
        'lab2': _lab2,
        'labs': _labs,
        'lab3': _lab3,
    }[args.lab]
    detail = runner(args.window, args.frames, screenshot)
    _assert_semantic_success(args.lab, detail)

    from panda3d.core import PandaSystem
    import scipy

    payload = {
        'lab': args.lab,
        'window': args.window,
        'frames': args.frames,
        'source_commit': SOURCE_COMMIT,
        'machine': platform.machine(),
        'python': platform.python_version(),
        'numpy': np.__version__,
        'scipy': scipy.__version__,
        'panda3d': PandaSystem.getVersionString(),
        **detail,
    }
    result_path = output_directory / f'{args.lab}-{args.window}.json'
    result_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + '\n',
        encoding='utf-8',
    )
    print(json.dumps(payload, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
