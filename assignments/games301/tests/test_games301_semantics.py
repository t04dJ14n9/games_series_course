"""Prompt-level regressions omitted by the original fixed acceptance suite."""

from __future__ import annotations

import importlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games301"
ORACLES = COURSE / "headless-oracles"


def _module():
    sys.path.insert(0, str(ORACLES))
    try:
        sys.modules.pop("games301.parameterization", None)
        return importlib.import_module("games301.parameterization")
    finally:
        sys.path.pop(0)


def _disk_fixture(size: int = 5) -> tuple[np.ndarray, np.ndarray]:
    vertices = []
    for row in range(size):
        for column in range(size):
            x = column / (size - 1)
            y = row / (size - 1)
            if 0 < row < size - 1 and 0 < column < size - 1:
                x += 0.025 * math.sin(row * 1.7 + column * 0.3)
                y += 0.020 * math.cos(column * 1.4 - row * 0.2)
            z = 0.15 * math.sin(math.pi * x) * math.sin(math.pi * y)
            vertices.append((1.6 * x, y, z))
    faces = []
    for row in range(size - 1):
        for column in range(size - 1):
            lower = row * size + column
            if (row + column) % 2:
                faces.extend(
                    (
                        (lower, lower + 1, lower + size),
                        (lower + 1, lower + size + 1, lower + size),
                    )
                )
            else:
                faces.extend(
                    (
                        (lower, lower + 1, lower + size + 1),
                        (lower, lower + size + 1, lower + size),
                    )
                )
    return np.asarray(vertices, dtype=float), np.asarray(faces, dtype=int)


def _signed_areas(uv: np.ndarray, faces: np.ndarray) -> np.ndarray:
    first = uv[faces[:, 1]] - uv[faces[:, 0]]
    second = uv[faces[:, 2]] - uv[faces[:, 0]]
    return 0.5 * (first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0])


def test_hw2_uses_a_psd_projected_hessian_and_a_newton_direction() -> None:
    parameterization = _module()
    vertices, faces = _disk_fixture()
    initial = parameterization.tutte_parameterize(vertices, faces, weights="uniform")
    initial[12] += [0.21, -0.14]
    assert np.min(_signed_areas(initial, faces)) > 0.0

    hessian = np.asarray(
        parameterization.symmetric_dirichlet_projected_hessian(vertices, faces, initial)
    )
    assert hessian.shape == (2 * len(vertices), 2 * len(vertices))
    np.testing.assert_allclose(hessian, hessian.T, atol=1e-10)
    assert np.linalg.eigvalsh(hessian).min() >= -1e-9

    result = parameterization.optimize_symmetric_dirichlet(
        vertices, faces, initial, max_iterations=6, gradient_tolerance=1e-10
    )
    assert result["method"] == "projected_newton"
    assert int(result["newton_steps"]) >= 1
    cosines = np.asarray(result["direction_gradient_cosines"])
    assert len(cosines) >= 1 and np.min(cosines) < 0.999
    history = np.asarray(result["energy_history"])
    assert history[-1] < history[0]
    assert np.all(np.diff(history) <= 1e-10)
    assert np.min(_signed_areas(np.asarray(result["uv"]), faces)) > 1e-10


def test_hw4_executes_weighted_closure_and_the_paper_extension_lanes() -> None:
    parameterization = _module()
    angles = 0.31 + 2.0 * math.pi * np.arange(8) / 8.0
    directions = np.column_stack((np.cos(angles), np.sin(angles)))
    original = np.asarray([0.7, 1.2, 0.9, 1.4, 0.8, 1.1, 1.3, 0.95])
    target = np.asarray([1.02, 0.96, 1.05, 0.94, 1.01, 0.98, 1.04, 0.97])
    closed = np.asarray(
        parameterization.close_boundary_lengths(
            target, directions, original_lengths=original
        )
    )
    constraint = directions.T
    gram = (constraint * original[None, :]) @ constraint.T
    expected = target - original * (
        constraint.T @ np.linalg.solve(gram, constraint @ target)
    )
    assert np.min(expected) > 0.0
    np.testing.assert_allclose(closed, expected, atol=1e-11)
    np.testing.assert_allclose(constraint @ closed, 0.0, atol=1e-11)

    vertices, faces = _disk_fixture(size=7)
    boundary = np.asarray(parameterization.boundary_loop(faces), dtype=int)
    for shape in ("circle", "rectangle"):
        result = parameterization.boundary_first_flattening(
            vertices, faces, boundary_shape=shape
        )
        uv = np.asarray(result["uv"])
        closed_lengths = np.asarray(result["closed_edge_lengths"])
        tangents = np.asarray(result["target_tangents"])
        target_boundary = np.asarray(result["target_boundary_uv"])
        integrated_lengths = np.linalg.norm(
            np.roll(target_boundary, -1, axis=0) - target_boundary, axis=1
        )
        np.testing.assert_allclose(integrated_lengths, closed_lengths, atol=1e-9)
        assert np.linalg.norm(tangents.T @ closed_lengths) < 1e-9
        assert math.isclose(
            float(result["closure_residual"]),
            float(np.linalg.norm(tangents.T @ closed_lengths)),
            abs_tol=1e-12,
        )
        assert np.min(_signed_areas(uv, faces)) > 1e-10
        if shape == "circle":
            assert result["extension_method"] == "bff_hilbert_conjugate"
            assert float(result["hilbert_neumann_residual"]) < 1e-8
            assert np.isfinite(float(result["conjugate_energy"]))
        else:
            assert result["extension_method"] == "harmonic_sharp_corners"
            np.testing.assert_allclose(uv[boundary], target_boundary, atol=1e-10)


def test_recovered_cathead_has_a_deterministic_official_mesh_runner(tmp_path: Path) -> None:
    sample = COURSE / "samples" / "cathead.obj"
    checked_in = COURSE / "sample-results" / "cathead-metrics.json"
    assert sample.is_file() and checked_in.is_file()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    outputs = [tmp_path / "first", tmp_path / "second"]
    for output in outputs:
        completed = subprocess.run(
            [
                sys.executable,
                "-m",
                "games301.sample_runner",
                "--mesh",
                str(sample),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=240,
        )
        assert completed.returncode == 0, completed.stdout
    first = outputs[0] / "cathead-metrics.json"
    second = outputs[1] / "cathead-metrics.json"
    assert first.read_bytes() == second.read_bytes() == checked_in.read_bytes()
    metrics = json.loads(first.read_text(encoding="utf-8"))
    assert metrics["mesh"] == {"boundary_vertices": 12, "faces": 248, "vertices": 131}
    assert metrics["hw1"]["uniform_min_area"] > 0.0
    assert metrics["hw1"]["floater_min_area"] > 0.0
    assert metrics["hw2"]["method"] == "projected_newton"
    assert metrics["hw2"]["final_energy"] < metrics["hw2"]["initial_energy"]
    assert metrics["hw3"]["minimum_area"] > 0.0
    for shape in ("circle", "rectangle"):
        assert metrics["hw4"][shape]["minimum_area"] > 0.0
        assert metrics["hw4"][shape]["closure_residual"] < 1e-8


def test_supplemental_cpp_target_is_narrowed_to_a_truthful_formula_smoke() -> None:
    source = (COURSE / "original" / "src" / "Games301Assignments.cpp").read_text(
        encoding="utf-8"
    )
    cmake = (COURSE / "original" / "CMakeLists.txt").read_text(encoding="utf-8")
    assert "Eigen::MatrixXd free_boundary_parameterize(" not in source
    assert "Eigen::MatrixXd boundary_first_flattening(" not in source
    assert "supplemental formula smoke" in source.lower()
    assert "games301_formula_smoke" in cmake
    assert "games301_original_smoke" not in cmake


def test_checked_in_metrics_identify_projected_newton_and_bff_extensions() -> None:
    metrics = json.loads(
        (COURSE / "results" / "metrics.json").read_text(encoding="utf-8")
    )
    assert metrics["hw2"]["method"] == "projected_newton"
    assert metrics["hw2"]["newton_steps"] >= 1
    assert metrics["hw4"]["circle_extension"] == "bff_hilbert_conjugate"
    assert metrics["hw4"]["rectangle_extension"] == "harmonic_sharp_corners"
    assert metrics["hw4"]["circle_conjugate_energy"] > 0.0
