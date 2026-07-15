"""Independent acceptance tests for the ten public GAMES101 artifacts.

Each copied C++ starter exposes a small, deterministic ``--probe`` surface in
addition to its original interactive/rendering entry point.  The probes make
the course algorithms testable without weakening the original executable.
"""

from __future__ import annotations

import json
import hashlib
import math
import os
import subprocess
from functools import lru_cache
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games101"
BUILD_ROOT = ROOT / "assignments" / "_verification" / "games101" / "build"


ARTIFACTS = {
    "hw0": ("hw0", "Transformation"),
    "hw1": ("hw1", "Rasterizer"),
    "hw2": ("hw2", "Rasterizer"),
    "hw3": ("hw3", "ShaderLab"),
    "hw4": ("hw4", "BezierCurve"),
    "hw5": ("hw5", "Raytracing"),
    "hw6": ("hw6", "Raytracing"),
    "hw7": ("hw7", "Raytracing"),
    "hw8": ("hw8", "RopeSim"),
    "final": (
        "final-authoritative-dedicated-server-visualizer",
        "ServerVisualizer",
    ),
}


def _run(command: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env.setdefault("CMAKE_BUILD_PARALLEL_LEVEL", "2")
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=240,
    )


@lru_cache(maxsize=None)
def _executable(key: str) -> Path:
    source_name, executable_name = ARTIFACTS[key]
    source = COURSE / source_name
    assert source.is_dir(), f"missing solution directory: {source}"
    assert (source / "CMakeLists.txt").is_file(), f"missing CMake project: {source}"
    assert (source / "README.md").is_file(), f"missing assignment explanation: {source}"

    build = BUILD_ROOT / key
    configured = _run(
        [
            "cmake",
            "-S",
            str(source),
            "-B",
            str(build),
            "-DCMAKE_BUILD_TYPE=Release",
            "-DGAMES101_HEADLESS=ON",
        ]
    )
    assert configured.returncode == 0, configured.stdout

    compiled = _run(["cmake", "--build", str(build)])
    assert compiled.returncode == 0, compiled.stdout

    tested = _run(["ctest", "--test-dir", str(build), "--output-on-failure"])
    assert tested.returncode == 0, tested.stdout

    executable = build / "bin" / executable_name
    assert executable.is_file(), f"CMake did not create {executable}"
    return executable


def _probe(key: str, *arguments: str) -> dict:
    completed = _run([str(_executable(key)), "--probe", *arguments])
    assert completed.returncode == 0, completed.stdout
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise AssertionError(f"probe did not return one JSON object:\n{completed.stdout}") from error
    assert isinstance(payload, dict)
    return payload


@lru_cache(maxsize=None)
def _native_build(key: str) -> Path:
    """Build copied starter sources and run their native CTest regressions."""

    source_name, _ = ARTIFACTS[key]
    source = COURSE / source_name
    build = BUILD_ROOT / f"native-{key}"
    command = [
        "cmake",
        "-S",
        str(source),
        "-B",
        str(build),
        "-G",
        "Ninja",
        "-DCMAKE_BUILD_TYPE=Release",
        "-DGAMES101_HEADLESS=OFF",
    ]
    if key in {"hw1", "hw2", "hw3", "hw4"}:
        command.append("-DOpenCV_DIR=/opt/homebrew/opt/opencv/lib/cmake/opencv5")
    configured = _run(command)
    assert configured.returncode == 0, configured.stdout
    compiled = _run(["cmake", "--build", str(build)])
    assert compiled.returncode == 0, compiled.stdout
    listed = _run(["ctest", "--test-dir", str(build), "-N"])
    assert listed.returncode == 0, listed.stdout
    expected_native_test = f"{key}_official_"
    assert expected_native_test in listed.stdout, (
        f"{key} does not register a CTest against the copied starter/application:\n"
        f"{listed.stdout}"
    )
    tested = _run(["ctest", "--test-dir", str(build), "--output-on-failure"])
    assert tested.returncode == 0, tested.stdout
    return build


def _assert_close(actual, expected, *, tolerance: float = 1e-5) -> None:
    if isinstance(expected, (list, tuple)):
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected, strict=True):
            _assert_close(left, right, tolerance=tolerance)
    else:
        assert math.isclose(float(actual), float(expected), rel_tol=tolerance, abs_tol=tolerance)


def _assert_render(path_value: str, *, minimum_bytes: int = 128) -> Path:
    path = Path(path_value)
    if not path.is_absolute():
        path = ROOT / path
    assert path.is_file(), f"missing render artifact: {path}"
    assert path.stat().st_size >= minimum_bytes, f"render artifact is empty: {path}"
    assert path.suffix.lower() in {".png", ".ppm"}
    return path


def _normalize(vector: list[float]) -> list[float]:
    length = math.sqrt(sum(component * component for component in vector))
    return [component / length for component in vector]


def _blinn_phong(kd: list[float]) -> list[float]:
    point = [0.0, 0.0, 0.0]
    normal = [0.0, 0.0, 1.0]
    eye = [0.0, 0.0, 10.0]
    view = _normalize([eye[i] - point[i] for i in range(3)])
    ka = [0.005, 0.005, 0.005]
    ks = [0.7937, 0.7937, 0.7937]
    result = [ka[i] * 10.0 for i in range(3)]

    for position in ([-10.0, 10.0, 10.0], [10.0, 10.0, 10.0]):
        offset = [position[i] - point[i] for i in range(3)]
        squared_distance = sum(component * component for component in offset)
        light = _normalize(offset)
        halfway = _normalize([light[i] + view[i] for i in range(3)])
        diffuse = max(0.0, sum(normal[i] * light[i] for i in range(3)))
        specular = max(0.0, sum(normal[i] * halfway[i] for i in range(3))) ** 150.0
        for channel in range(3):
            result[channel] += (
                kd[channel] * 500.0 / squared_distance * diffuse
                + ks[channel] * 500.0 / squared_distance * specular
            )
    return [value * 255.0 for value in result]


def test_hw0_homogeneous_rotation_then_translation() -> None:
    _native_build("hw0")
    payload = _probe("hw0")
    expected = [1.0 + 1.0 / math.sqrt(2.0), 2.0 + 3.0 / math.sqrt(2.0), 1.0]
    _assert_close(payload["transformed_point"], expected)
    matrix = payload["homogeneous_matrix"]
    assert len(matrix) == 3 and all(len(row) == 3 for row in matrix)
    assert payload["operation_order"] == ["rotate_ccw_45", "translate_1_2"]


def test_hw1_model_projection_and_arbitrary_axis_rotation() -> None:
    _native_build("hw1")
    payload = _probe("hw1")
    _assert_close(payload["z_rotation_90_of_x"], [0.0, 1.0, 0.0, 1.0])
    _assert_close(payload["axis_1_1_0_rotation_180_of_x"], [0.0, 1.0, 0.0, 1.0])
    _assert_close(payload["near_plane_ndc_z"], -1.0, tolerance=2e-4)
    _assert_close(payload["far_plane_ndc_z"], 1.0, tolerance=2e-4)
    assert payload["non_black_pixels"] > 100
    _assert_render(payload["render_path"])


def test_hw2_triangle_coverage_depth_and_supersampling() -> None:
    _native_build("hw2")
    payload = _probe("hw2")
    assert payload["inside_cases"] == [True, True, False]
    _assert_close(payload["front_overlap_rgb"], [255.0, 0.0, 0.0], tolerance=1e-6)
    assert payload["covered_pixels"] > 1000
    assert payload["finite_depth_pixels"] == payload["covered_pixels"]
    assert payload["fractional_edge_pixels"] > 0
    assert payload["supersampling_rate"] == 2
    _assert_render(payload["render_path"])


def test_hw3_interpolation_and_all_required_fragment_shaders() -> None:
    _native_build("hw3")
    payload = _probe("hw3")
    _assert_close(payload["interpolated_color"], [0.25, 0.25, 0.5], tolerance=2e-5)
    _assert_close(payload["phong_rgb"], _blinn_phong([0.5, 0.5, 0.5]), tolerance=2e-4)
    _assert_close(payload["texture_rgb"], _blinn_phong([0.2, 0.4, 0.6]), tolerance=2e-4)
    bump_normal = payload["bump_normal"]
    _assert_close(math.sqrt(sum(value * value for value in bump_normal)), 1.0)
    assert abs(bump_normal[0]) + abs(bump_normal[1]) > 1e-4
    assert payload["displaced_position"][2] > payload["original_position"][2]
    for key in ("normal_render_path", "phong_render_path", "texture_render_path", "bump_render_path", "displacement_render_path"):
        _assert_render(payload[key])


def test_hw4_de_casteljau_matches_polynomial_and_renders_antialiased_curve() -> None:
    _native_build("hw4")
    payload = _probe("hw4")
    _assert_close(payload["cubic_t_0_5"], [1.5, 1.5])
    _assert_close(payload["quadratic_t_0_25"], [0.5, 0.375])
    assert payload["maximum_polynomial_error"] < 1e-9
    assert payload["fractional_coverage_pixels"] > 0
    _assert_render(payload["render_path"])


def test_hw5_camera_rays_and_moller_trumbore_intersections() -> None:
    _native_build("hw5")
    payload = _probe("hw5")
    _assert_close(payload["center_ray_direction"], [0.0, 0.0, -1.0])
    assert payload["triangle_hit"] is True
    _assert_close(payload["triangle_t"], 5.0)
    barycentric = payload["triangle_barycentric"]
    _assert_close(sum(barycentric), 1.0)
    assert all(value >= -1e-8 for value in barycentric)
    assert payload["parallel_ray_hit"] is False
    assert payload["behind_ray_hit"] is False
    _assert_render(payload["render_path"])


def test_hw6_slab_aabb_and_bvh_match_brute_force() -> None:
    _native_build("hw6")
    payload = _probe("hw6")
    assert payload["aabb_cases"] == [True, True, False, False]
    assert payload["bvh_hit_ids"] == payload["brute_force_hit_ids"]
    _assert_close(payload["bvh_distances"], payload["brute_force_distances"], tolerance=1e-6)
    assert payload["primitive_tests_bvh"] < payload["primitive_tests_brute_force"]
    assert payload["ray_count"] >= 256
    _assert_render(payload["render_path"])


def test_hw7_seeded_path_tracing_is_deterministic_and_convergent() -> None:
    native = _native_build("hw7")
    original_results = ROOT / "assignments" / "_verification" / "games101" / "original" / "hw7"
    original_results.mkdir(parents=True, exist_ok=True)
    original_hashes = []
    for name in ("seeded-a.ppm", "seeded-b.ppm"):
        output = original_results / name
        completed = _run(
            [
                str(native / "bin" / "RaytracingOfficial"),
                "--seed",
                "2026",
                "--width",
                "32",
                "--height",
                "32",
                "--spp",
                "4",
                "--output",
                str(output),
            ],
            cwd=COURSE / "hw7" / "models",
        )
        assert completed.returncode == 0, completed.stdout
        image = output.read_bytes()
        assert image.startswith(b"P6\n32 32\n255\n")
        original_hashes.append(hashlib.sha256(image).hexdigest())
    assert original_hashes[0] == original_hashes[1]
    first = _probe("hw7", "--seed", "101", "--samples", "4096")
    second = _probe("hw7", "--seed", "101", "--samples", "4096")
    _assert_close(first["radiance_rgb"], second["radiance_rgb"], tolerance=1e-12)
    assert all(math.isfinite(value) and value >= 0.0 for value in first["radiance_rgb"])
    assert sum(first["radiance_rgb"]) > 0.0
    assert sum(first["occluded_direct_rgb"]) < sum(first["visible_direct_rgb"])
    assert first["estimator_variance_4096"] < first["estimator_variance_1024"]
    assert first["russian_roulette_survival_probability"] > 0.0
    assert first["russian_roulette_survival_probability"] <= 1.0
    render = _assert_render(first["render_path"], minimum_bytes=1024)
    assert first["render_width"] >= 512 and first["render_height"] >= 512
    assert first["render_samples_per_pixel"] >= 8
    assert render.exists()


def test_hw8_rope_constraints_integrators_and_damping() -> None:
    native = _native_build("hw8")
    original_results = ROOT / "assignments" / "_verification" / "games101" / "original" / "hw8"
    original_results.mkdir(parents=True, exist_ok=True)
    screenshot = original_results / "viewer-smoke.ppm"
    viewer = _run(
        [
            str(native / "bin" / "RopeSimOfficial"),
            "--smoke-frames",
            "3",
            "--screenshot",
            str(screenshot),
        ]
    )
    assert viewer.returncode == 0, viewer.stdout
    image = screenshot.read_bytes()
    assert image.startswith(b"P6\n") and len(image) > 1024

    one_step = _probe("hw8", "--steps", "1")
    assert one_step["requested_steps"] == 1
    assert set(one_step["methods"]) == {"explicit_euler", "semi_implicit_euler", "verlet"}

    payload = _probe("hw8", "--steps", "2000")
    assert payload["mass_count"] >= 16
    assert payload["spring_count"] == payload["mass_count"] - 1
    assert set(payload["methods"]) == {"explicit_euler", "semi_implicit_euler", "verlet"}
    for method in payload["methods"]:
        metrics = payload["metrics"][method]
        assert metrics["pinned_displacement"] < 1e-10
        assert math.isfinite(metrics["final_energy"])
        assert metrics["maximum_stretch_ratio"] < 1.25
    assert payload["metrics"]["verlet"]["final_energy"] < payload["metrics"]["verlet"]["undamped_final_energy"]
    _assert_render(payload["render_path"])


def test_final_authoritative_server_snapshot_visualizer() -> None:
    _native_build("final")
    payload = _probe("final")
    assert payload["fixed_tick_hz"] > 0
    assert payload["snapshot_sequence_monotonic"] is True
    _assert_close(payload["interpolated_position_at_150ms"], [15.0, 0.0, 0.0])
    _assert_close(payload["extrapolated_position_at_250ms"], [25.0, 0.0, 0.0])
    assert payload["error_after_authoritative_correction"] < payload["error_before_authoritative_correction"]
    assert payload["late_snapshot_discarded"] is True
    assert payload["deterministic_replay_hash"] == payload["repeat_replay_hash"]
    _assert_render(payload["render_path"], minimum_bytes=1024)
