"""Fixed portable acceptance tests for the four public GAMES104 assignments."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
from PIL import Image
import pytest


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games104"
PICCOLO = COURSE / "piccolo"
ORACLES = COURSE / "headless" / "games104_oracles.py"

COMMITS = {
    "pa01": "ffa910856f9f9869d1d02bde7f22362d8a50b312",
    "pa02": "381c55486ccec3c50e1adca6cdeb08405fc2d816",
    "pa03": "b46af1a2b998b5976063b7a6b091cdd1bb62ccca",
    "pa04": "214542257eeda28b09495fe38910d42fa2ba48b4",
}


def _load_oracles():
    assert ORACLES.is_file(), f"missing portable implementation: {ORACLES}"
    spec = importlib.util.spec_from_file_location("games104_oracles", ORACLES)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _read(path: Path) -> str:
    assert path.is_file(), f"missing required source: {path}"
    return path.read_text(encoding="utf-8")


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def test_pa01_records_the_exact_branch_and_live_moltenvk_environment():
    readme = _read(PICCOLO / "pa01" / "README.md")
    assert COMMITS["pa01"] in readme
    for landmark in ("PiccoloEditor", "Editor Mode", "Game Mode", "save", "robot"):
        assert landmark.lower() in readme.lower()

    evidence_path = COURSE / "results" / "pa01" / "toolchain.json"
    evidence = json.loads(_read(evidence_path))
    assert evidence["source_commit"] == COMMITS["pa01"]
    assert evidence["cmake"]["configure_command"]
    assert evidence["cmake"]["build_command"]
    assert evidence["vulkan"]["driver_name"] == "MoltenVK"
    assert evidence["vulkan"]["validation_layer"] is True

    if sys.platform == "darwin":
        icd = Path(evidence["vulkan"]["icd_path"])
        layers = Path(evidence["vulkan"]["layer_path"])
        assert icd.is_file()
        assert layers.is_dir()
        env = os.environ.copy()
        env["VK_ICD_FILENAMES"] = str(icd)
        env["VK_LAYER_PATH"] = str(layers)
        completed = subprocess.run(
            ["vulkaninfo", "--summary"],
            capture_output=True,
            text=True,
            check=False,
            env=env,
            timeout=30,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        assert "driverName" in completed.stdout and "MoltenVK" in completed.stdout
        assert evidence["vulkan"]["device_name"] in completed.stdout


def test_pa02_flattened_lut_reference_is_identity_and_interpolates_slices():
    oracles = _load_oracles()
    size = 16
    identity = oracles.identity_lut(size)
    assert identity.shape == (size, size * size, 3)

    probes = np.array(
        [
            [0.0, 0.0, 0.0],
            [1.0, 1.0, 1.0],
            [0.17, 0.53, 0.91],
            [0.925, 0.125, 0.475],
        ],
        dtype=np.float64,
    )
    sampled = np.array(
        [oracles.sample_flattened_lut(identity, probe) for probe in probes]
    )
    assert np.allclose(sampled, probes, atol=1e-12)

    grid = np.linspace(0.0, 1.0, size)
    cube = np.empty((size, size, size, 3), dtype=np.float64)
    for blue_index, blue in enumerate(grid):
        for green_index, green in enumerate(grid):
            for red_index, red in enumerate(grid):
                cube[blue_index, green_index, red_index] = (
                    0.1 + 0.7 * red,
                    0.8 * green,
                    0.2 + 0.6 * blue,
                )
    flattened = oracles.flatten_lut(cube)
    probe = np.array([0.37, 0.42, 0.53])
    expected = np.array([0.1 + 0.7 * probe[0], 0.8 * probe[1], 0.2 + 0.6 * probe[2]])
    assert np.allclose(
        oracles.sample_flattened_lut(flattened, probe), expected, atol=1e-12
    )

    with pytest.raises(ValueError):
        oracles.sample_flattened_lut(np.zeros((4, 15, 3)), probe)


def test_pa02_shader_compiles_and_uses_the_personal_lut(tmp_path: Path):
    pa02 = PICCOLO / "pa02"
    shader = pa02 / "engine" / "shader" / "glsl" / "color_grading.frag"
    shader_text = _read(shader)
    assert "out_color = color;" not in shader_text
    assert shader_text.count("texture(") >= 2
    assert "mix(" in shader_text and "floor(" in shader_text

    spirv = tmp_path / "color-grading.spv"
    include = pa02 / "engine" / "shader" / "include"
    compiled = subprocess.run(
        [
            "glslangValidator",
            "-V",
            "--target-env",
            "vulkan1.1",
            "-S",
            "frag",
            f"-I{include}",
            "-o",
            str(spirv),
            str(shader),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    validated = subprocess.run(
        ["spirv-val", "--target-env", "vulkan1.1", str(spirv)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert validated.returncode == 0, validated.stdout + validated.stderr

    config_path = pa02 / "engine" / "asset" / "global" / "rendering.global.json"
    config = json.loads(_read(config_path))
    lut_reference = config["color_grading_map"]
    assert "custom" in lut_reference.lower()
    lut_path = pa02 / "engine" / lut_reference
    with Image.open(lut_path) as image:
        assert image.width == image.height * image.height
        assert image.mode in {"RGB", "RGBA"}
        pixels = np.asarray(image.convert("RGB"), dtype=np.float64) / 255.0
    assert np.isfinite(pixels).all()
    assert np.ptp(pixels) > 0.5

    report = _read(COURSE / "reports" / "pa02.md")
    for landmark in ("ColorGrading", "Vulkan", "LUT", "blue"):
        assert landmark.lower() in report.lower()


def test_pa03_pose_blending_and_fsm_cover_walk_and_both_jump_paths():
    oracles = _load_oracles()
    pose_a = [
        {
            "position": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "rotation": [1.0, 0.0, 0.0, 0.0],
        },
        {
            "position": [2.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "rotation": [1.0, 0.0, 0.0, 0.0],
        },
    ]
    pose_b = [
        {
            "position": [8.0, 4.0, 0.0],
            "scale": [2.0, 2.0, 2.0],
            "rotation": [-1.0, 0.0, 0.0, 0.0],
        },
        {
            "position": [10.0, 0.0, 0.0],
            "scale": [3.0, 3.0, 3.0],
            "rotation": [0.0, 0.0, 0.0, 1.0],
        },
    ]
    blended, weights = oracles.blend_pose(pose_a, [1.0, 0.0], pose_b, [3.0, 0.0])
    assert np.allclose(blended[0]["position"], [6.0, 3.0, 0.0])
    assert np.allclose(blended[0]["scale"], [1.75, 1.75, 1.75])
    assert math.isclose(np.linalg.norm(blended[0]["rotation"]), 1.0, abs_tol=1e-12)
    assert np.allclose(blended[1]["position"], pose_a[1]["position"])
    assert np.allclose(weights, [4.0, 0.0])

    fsm = oracles.AnimationFSM()
    assert fsm.state == "idle" and fsm.current_clip == "idle_walk_run"
    assert fsm.update({"speed": 1.0})
    assert fsm.state == "walk_start"
    assert fsm.update({"speed": 1.0, "clip_finish": True})
    assert fsm.state == "walk_run"
    assert fsm.update({"speed": 1.0, "jumping": True})
    assert fsm.state == "jump_start_from_walk_run"
    assert fsm.update({"speed": 1.0, "jumping": True, "clip_finish": True})
    assert fsm.state == "jump_loop_from_walk_run"
    assert fsm.update({"speed": 1.0, "jumping": False})
    assert fsm.state == "jump_end_from_walk_run"
    assert fsm.update({"speed": 1.0, "clip_finish": True})
    assert fsm.state == "walk_run"
    assert fsm.update({"speed": 0.0})
    assert fsm.state == "walk_stop"
    assert fsm.update({"speed": 0.0, "clip_finish": True})
    assert fsm.state == "idle"

    assert fsm.update({"jumping": True})
    assert fsm.state == "jump_start_from_idle"
    assert fsm.update({"jumping": True, "clip_finish": True})
    assert fsm.state == "jump_loop_from_idle"
    assert fsm.update({"jumping": False})
    assert fsm.state == "jump_end_from_idle"
    assert fsm.update({"clip_finish": True})
    assert fsm.state == "idle"


def test_pa03_sweep_and_slide_blocks_walls_without_losing_tangent_motion():
    oracles = _load_oracles()
    displacement = np.array([2.0, 1.0, 0.0])
    moved = oracles.sweep_and_slide(displacement, 0.5, [-1.0, 0.0, 0.0])
    assert 0.0 < moved[0] < displacement[0]
    assert math.isclose(moved[1], displacement[1], abs_tol=1e-12)
    assert np.isfinite(moved).all()

    ceiling = oracles.sweep_and_slide([0.0, 0.0, 2.0], 0.25, [0.0, 0.0, -1.0])
    assert np.allclose(ceiling, [0.0, 0.0, 0.25])
    assert np.allclose(
        oracles.sweep_and_slide(displacement, None, [-1.0, 0.0, 0.0]),
        displacement,
    )
    assert np.allclose(
        oracles.sweep_and_slide([0.0, 0.0, 0.0], 0.0, [1.0, 0.0, 0.0]),
        [0.0, 0.0, 0.0],
    )

    pa03 = PICCOLO / "pa03" / "engine" / "source" / "runtime" / "function"
    fsm_source = _read(pa03 / "animation" / "animation_FSM.cpp")
    pose_source = _read(pa03 / "animation" / "pose.cpp")
    controller_source = _read(pa03 / "controller" / "character_controller.cpp")
    combined = fsm_source + pose_source + controller_source
    assert not re.search(r"/\*\*\*\* \[\d+\] \*\*\*\*/", combined)
    assert "hit_normal" in controller_source
    assert "dotProduct" in controller_source
    assert controller_source.count("physics_scene->sweep(") >= 3

    report = _read(COURSE / "reports" / "pa03.md")
    for landmark in ("blend", "state machine", "sweep", "slide"):
        assert landmark.lower() in report.lower()


def test_pa04_reflected_jump_speed_round_trips_and_drives_runtime():
    oracles = _load_oracles()
    schema = oracles.motor_reflection_schema()
    reflected = schema["m_jump_initial_speed"]
    assert reflected["type"] == "float"
    assert reflected["editable"] is True
    assert reflected["serialized"] is True

    payload = {
        "m_move_speed": 4.0,
        "m_jump_initial_speed": 7.25,
        "m_move_acceleration": 12.0,
    }
    encoded = oracles.serialize_motor(payload)
    decoded = oracles.deserialize_motor(encoded)
    assert decoded == payload
    assert oracles.calculate_jump_speed(decoded, gravity=3.0) == 7.25
    assert oracles.calculate_jump_speed(decoded, gravity=30.0) == 7.25

    pa04 = PICCOLO / "pa04" / "engine" / "source"
    header = _read(
        pa04 / "runtime" / "resource" / "res_type" / "components" / "motor.h"
    )
    implementation = _read(
        pa04
        / "runtime"
        / "function"
        / "framework"
        / "component"
        / "motor"
        / "motor_component.cpp"
    )
    editor = _read(pa04 / "editor" / "source" / "editor_ui.cpp")
    assert "CLASS(MotorComponentRes, Fields)" in header
    assert "m_jump_initial_speed" in header
    assert "m_jump_initial_speed" in implementation
    assert "float" in editor and "DragFloat" in editor

    evidence = json.loads(_read(COURSE / "results" / "pa04" / "reflection.json"))
    assert evidence["source_commit"] == COMMITS["pa04"]
    assert "m_jump_initial_speed" in evidence["reflected_fields"]
    assert evidence["ui_widget"] == "DragFloat"

    report = _read(COURSE / "reports" / "pa04.md")
    for landmark in ("reflection", "Components Details", "jump", "serialization"):
        assert landmark.lower() in report.lower()


def test_result_generation_is_reproducible_and_refuses_occupied_output(
    tmp_path: Path,
):
    generator = COURSE / "tools" / "generate_results.py"
    assert generator.is_file(), f"missing result generator: {generator}"
    first = tmp_path / "first"
    second = tmp_path / "second"
    for output in (first, second):
        completed = subprocess.run(
            [sys.executable, str(generator), "--output", str(output)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr

    expected = {
        "pa01/toolchain.json",
        "pa02/identity-probes.json",
        "pa02/custom-warm-lut.png",
        "pa03/fsm-trace.json",
        "pa03/pose-blend.json",
        "pa03/sweep-slide.json",
        "pa04/reflection.json",
    }
    assert {
        path.relative_to(first).as_posix()
        for path in first.rglob("*")
        if path.is_file()
    } == expected
    assert _tree_digest(first) == _tree_digest(second)

    for path in first.rglob("*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert "NaN" not in json.dumps(payload)
        assert "Infinity" not in json.dumps(payload)

    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "user-data.txt"
    sentinel.write_text("preserve me", encoding="utf-8")
    rejected = subprocess.run(
        [sys.executable, str(generator), "--output", str(occupied)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert rejected.returncode != 0
    assert sentinel.read_text(encoding="utf-8") == "preserve me"
