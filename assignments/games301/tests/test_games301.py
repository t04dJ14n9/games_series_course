"""Fixed numerical acceptance tests for GAMES301 HW1–HW4."""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games301"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"


def _module():
    assert ORACLES.is_dir(), f"missing headless oracle package: {ORACLES}"
    sys.path.insert(0, str(ORACLES))
    try:
        sys.modules.pop("games301.parameterization", None)
        return importlib.import_module("games301.parameterization")
    finally:
        sys.path.pop(0)


def _disk_fixture(size: int = 7) -> tuple[np.ndarray, np.ndarray]:
    """Irregular triangulated topological disk with a mildly curved embedding."""
    vertices = []
    for row in range(size):
        for column in range(size):
            x = column / (size - 1)
            y = row / (size - 1)
            if 0 < row < size - 1 and 0 < column < size - 1:
                x += 0.025 * math.sin(row * 1.7 + column * 0.3)
                y += 0.020 * math.cos(column * 1.4 - row * 0.2)
            z = 0.18 * math.sin(math.pi * x) * math.sin(math.pi * y)
            vertices.append((1.6 * x, y, z))
    faces = []
    for row in range(size - 1):
        for column in range(size - 1):
            lower = row * size + column
            if (row + column) % 2:
                faces.extend(((lower, lower + 1, lower + size), (lower + 1, lower + size + 1, lower + size)))
            else:
                faces.extend(((lower, lower + 1, lower + size + 1), (lower, lower + size + 1, lower + size)))
    return np.asarray(vertices, dtype=float), np.asarray(faces, dtype=int)


def _signed_areas(uv: np.ndarray, faces: np.ndarray) -> np.ndarray:
    first = uv[faces[:, 1]] - uv[faces[:, 0]]
    second = uv[faces[:, 2]] - uv[faces[:, 0]]
    return 0.5 * (first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0])


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def test_hw1_tutte_uniform_and_floater_are_injective_harmonic_maps() -> None:
    parameterization = _module()
    vertices, faces = _disk_fixture()
    boundary = np.asarray(parameterization.boundary_loop(faces), dtype=int)
    assert len(boundary) == 4 * (7 - 1)
    assert len(np.unique(boundary)) == len(boundary)

    uniform = np.asarray(
        parameterization.tutte_parameterize(vertices, faces, weights="uniform", boundary_shape="circle")
    )
    floater = np.asarray(
        parameterization.tutte_parameterize(vertices, faces, weights="floater", boundary_shape="circle")
    )
    for uv in (uniform, floater):
        assert uv.shape == (len(vertices), 2) and np.isfinite(uv).all()
        np.testing.assert_allclose(np.linalg.norm(uv[boundary], axis=1), 1.0, atol=1e-9)
        assert np.min(_signed_areas(uv, faces)) > 1e-10
        residual = parameterization.harmonic_residual(vertices, faces, uv, boundary)
        assert float(residual) < 1e-9
        interior = np.setdiff1d(np.arange(len(vertices)), boundary)
        assert np.max(np.linalg.norm(uv[interior], axis=1)) < 1.0
    assert np.linalg.norm(uniform - floater) > 1e-3

    center, neighbors, weights = parameterization.floater_weights(vertices, faces, vertex=24)
    assert center == 24
    assert len(neighbors) == len(weights) >= 5
    assert np.all(np.asarray(weights) > 0.0)
    assert math.isclose(float(np.sum(weights)), 1.0, abs_tol=1e-12)


def test_hw2_symmetric_dirichlet_gradient_and_optimization_lower_energy_without_flips() -> None:
    parameterization = _module()
    vertices, faces = _disk_fixture()
    initial = np.asarray(
        parameterization.tutte_parameterize(vertices, faces, weights="uniform", boundary_shape="circle")
    )
    initial[24] += [0.24, -0.18]
    assert np.min(_signed_areas(initial, faces)) > 0.0

    energy, gradient = parameterization.symmetric_dirichlet_energy_gradient(vertices, faces, initial)
    assert np.isfinite(energy) and energy > 0.0
    assert gradient.shape == initial.shape and np.isfinite(gradient).all()
    epsilon = 1e-6
    for vertex, axis in ((24, 0), (24, 1), (17, 0), (31, 1)):
        plus = initial.copy()
        minus = initial.copy()
        plus[vertex, axis] += epsilon
        minus[vertex, axis] -= epsilon
        derivative = (
            parameterization.symmetric_dirichlet_energy(vertices, faces, plus)
            - parameterization.symmetric_dirichlet_energy(vertices, faces, minus)
        ) / (2.0 * epsilon)
        assert math.isclose(gradient[vertex, axis], derivative, rel_tol=3e-4, abs_tol=3e-4)

    result = parameterization.optimize_symmetric_dirichlet(
        vertices, faces, initial, max_iterations=80, gradient_tolerance=1e-8
    )
    optimized = np.asarray(result["uv"])
    history = np.asarray(result["energy_history"])
    assert np.isfinite(optimized).all() and np.isfinite(history).all()
    assert len(history) >= 2 and history[-1] < 0.8 * history[0]
    assert np.all(np.diff(history) <= 1e-9)
    assert np.min(_signed_areas(optimized, faces)) > 1e-10


def test_hw3_free_boundary_lscm_mvc_is_unpinned_injective_and_more_conformal() -> None:
    parameterization = _module()
    vertices, faces = _disk_fixture()
    result = parameterization.free_boundary_parameterize(vertices, faces)
    uv = np.asarray(result["uv"])
    boundary = np.asarray(parameterization.boundary_loop(faces), dtype=int)
    assert uv.shape == (len(vertices), 2) and np.isfinite(uv).all()
    assert np.min(_signed_areas(uv, faces)) > 1e-10
    assert int(result["pinned_vertex_count"]) == 2
    assert float(result["lscm_residual"]) < 1e-7
    assert float(result["mvc_residual"]) < 1e-8

    radii = np.linalg.norm(uv[boundary] - uv[boundary].mean(axis=0), axis=1)
    assert np.std(radii) > 0.02 * np.mean(radii), "free boundary was replaced by a circle"
    tutte = parameterization.tutte_parameterize(vertices, faces, weights="uniform", boundary_shape="circle")
    free_distortion = parameterization.conformal_distortion(vertices, faces, uv)
    tutte_distortion = parameterization.conformal_distortion(vertices, faces, tutte)
    assert np.isfinite(free_distortion).all()
    assert np.percentile(free_distortion, 90) < np.percentile(tutte_distortion, 90)


def test_hw4_yamabe_system_boundary_closure_and_bff_circle_rectangle() -> None:
    parameterization = _module()
    vertices, faces = _disk_fixture()
    laplacian = np.asarray(parameterization.cotangent_laplacian(vertices, faces))
    assert laplacian.shape == (len(vertices), len(vertices))
    np.testing.assert_allclose(laplacian, laplacian.T, atol=1e-12)
    np.testing.assert_allclose(laplacian.sum(axis=1), 0.0, atol=1e-10)
    assert np.linalg.eigvalsh(laplacian).min() >= -1e-9

    boundary = np.asarray(parameterization.boundary_loop(faces), dtype=int)
    current_curvature = np.zeros(len(vertices))
    current_curvature[boundary] = 2.0 * math.pi / len(boundary)
    target_curvature = current_curvature.copy()
    target_curvature[boundary] += 0.03 * np.sin(np.arange(len(boundary)) * 2.0 * math.pi / len(boundary))
    yamabe = parameterization.solve_yamabe(
        laplacian, current_curvature, target_curvature, anchor=int(boundary[0])
    )
    assert np.isfinite(yamabe["scale_factors"]).all()
    assert float(yamabe["residual"]) < 1e-8

    target_lengths = 0.8 + 0.3 * np.sin(np.arange(len(boundary)) * 1.7) ** 2
    directions = np.column_stack(
        (
            np.cos(np.arange(len(boundary)) * 2.0 * math.pi / len(boundary)),
            np.sin(np.arange(len(boundary)) * 2.0 * math.pi / len(boundary)),
        )
    )
    closed = np.asarray(parameterization.close_boundary_lengths(target_lengths, directions))
    assert np.all(closed > 0.0)
    assert np.linalg.norm(np.sum(closed[:, None] * directions, axis=0)) < 1e-8
    assert np.linalg.norm(closed - target_lengths) < np.linalg.norm(target_lengths)

    for shape in ("circle", "rectangle"):
        result = parameterization.boundary_first_flattening(vertices, faces, boundary_shape=shape)
        uv = np.asarray(result["uv"])
        assert uv.shape == (len(vertices), 2) and np.isfinite(uv).all()
        assert np.min(_signed_areas(uv, faces)) > 1e-10
        assert float(result["yamabe_residual"]) < 1e-7
        assert float(result["closure_residual"]) < 1e-7
        if shape == "circle":
            radii = np.linalg.norm(uv[boundary] - uv[boundary].mean(axis=0), axis=1)
            assert np.std(radii) < 0.03 * np.mean(radii)
        else:
            boundary_uv = uv[boundary]
            lo, hi = boundary_uv.min(axis=0), boundary_uv.max(axis=0)
            distance_to_side = np.min(
                np.column_stack(
                    (
                        np.abs(boundary_uv[:, 0] - lo[0]),
                        np.abs(boundary_uv[:, 0] - hi[0]),
                        np.abs(boundary_uv[:, 1] - lo[1]),
                        np.abs(boundary_uv[:, 1] - hi[1]),
                    )
                ),
                axis=1,
            )
            assert np.max(distance_to_side) < 1e-8


def test_original_framework_contains_all_four_algorithms_and_build_contract() -> None:
    original = COURSE / "original"
    cmake = original / "CMakeLists.txt"
    implementation = original / "src" / "Games301Assignments.cpp"
    assert cmake.is_file() and implementation.is_file()
    source = implementation.read_text(encoding="utf-8")
    for token in (
        "tutte_parameterize",
        "floater_weights",
        "symmetric_dirichlet",
        "free_boundary_parameterize",
        "boundary_first_flattening",
        "yamabe",
    ):
        assert token in source
    assert "TODO" not in source and "YOUR CODE" not in source
    for homework in range(1, 5):
        readme = COURSE / f"hw{homework}" / "README.md"
        assert readme.is_file()
        text = readme.read_text(encoding="utf-8")
        for heading in ("Algorithm", "Run", "Verification", "Limitations"):
            assert heading in text


def test_result_generator_is_deterministic_and_safe(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    first, second = tmp_path / "first", tmp_path / "second"
    for output in (first, second):
        completed = subprocess.run(
            [sys.executable, "-m", "games301.generate", "--output", str(output)],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=240,
        )
        assert completed.returncode == 0, completed.stdout
    expected = {f"hw{homework}.png" for homework in range(1, 5)} | {"metrics.json"}
    assert {path.name for path in first.iterdir()} == expected
    assert _tree_digest(first) == _tree_digest(second)
    metrics = json.loads((first / "metrics.json").read_text(encoding="utf-8"))
    assert set(metrics) == {f"hw{homework}" for homework in range(1, 5)}
    for homework in range(1, 5):
        path = first / f"hw{homework}.png"
        image = Image.open(path)
        image.verify()
        pixels = np.asarray(Image.open(path).convert("RGB"))
        assert pixels.shape[1] >= 192 and pixels.shape[0] >= 128
        assert np.std(pixels) > 10.0 and path.stat().st_size > 8_000

    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "keep.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    refused = subprocess.run(
        [sys.executable, "-m", "games301.generate", "--output", str(occupied)],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=30,
    )
    assert refused.returncode != 0
    assert sentinel.read_text(encoding="utf-8") == "preserve"
    assert list(occupied.iterdir()) == [sentinel]
    assert RESULTS.is_dir() and _tree_digest(RESULTS) == _tree_digest(first)
