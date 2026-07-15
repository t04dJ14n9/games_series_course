"""Regression probes for the exact GAMES103 handout iterations.

These tests are intentionally small enough to evaluate by hand.  They reject
numerically plausible substitutes that converge to a similar picture while
implementing a different update rule from the official assignments.
"""

from __future__ import annotations

import hashlib
import importlib
import os
from pathlib import Path
import subprocess
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games103"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"


def _module(name: str):
    sys.path.insert(0, str(ORACLES))
    try:
        return importlib.import_module(f"games103.{name}")
    finally:
        sys.path.pop(0)


def _tree_digest(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }


def test_hw2_pbd_uses_handout_endpoint_proposals_and_per_sweep_velocity_feedback() -> None:
    cloth = _module("cloth")
    positions = np.array([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]])
    result, velocity = cloth.pbd_step(
        positions,
        np.zeros_like(positions),
        np.array([[0, 1]]),
        np.array([1.0]),
        np.array([False, False]),
        dt=1.0,
        gravity=np.zeros(3),
        damping=1.0,
        iterations=1,
    )

    # Equations 5-6: proposals are (0.5, 1.5), then each is blended
    # against its old endpoint with the handout's self weight 0.2.
    expected = np.array([[5.0 / 12.0, 0.0, 0.0], [19.0 / 12.0, 0.0, 0.0]])
    np.testing.assert_allclose(result, expected, atol=1e-14)
    np.testing.assert_allclose(velocity, expected - positions, atol=1e-14)


def test_hw2_implicit_uses_prompt_diagonal_and_chebyshev_recurrence() -> None:
    cloth = _module("cloth")
    positions = np.array(
        [[0.0, 0.4, 0.0], [1.2, 0.1, 0.0], [2.0, 0.5, 0.0]], dtype=float
    )
    velocity = np.array(
        [[0.3, 0.0, 0.0], [-0.1, 0.2, 0.0], [7.0, 7.0, 7.0]], dtype=float
    )
    edges = np.array([[0, 1], [1, 2]], dtype=int)
    rest = np.array([1.0, 1.0])
    masses = np.array([1.0, 2.0, 1.5])
    pinned = np.array([False, False, True])
    dt = 0.2
    stiffness = 7.0
    gravity = np.array([0.0, -1.5, 0.0])
    damping = 0.8
    iterations = 3

    # Direct transcription of handout equations 1-3 plus the lecture's
    # Chebyshev recurrence used by the completed Unity starter.
    expected_velocity = damping * velocity
    expected_velocity[pinned] = 0.0
    predicted = positions + dt * expected_velocity
    predicted[pinned] = positions[pinned]
    expected_positions = predicted.copy()
    previous_iteration = expected_positions.copy()
    omega = 1.0
    rho = 0.995
    inverse_diagonal = 1.0 / (masses / (dt * dt) + 4.0 * stiffness)
    for iteration in range(iterations):
        gradient = cloth.objective_gradient(
            expected_positions,
            predicted,
            edges,
            rest,
            masses,
            dt,
            stiffness,
            gravity,
        )
        old_iteration = expected_positions.copy()
        if iteration == 1:
            omega = 2.0 / (2.0 - rho * rho)
        elif iteration > 1:
            omega = 4.0 / (4.0 - rho * rho * omega)
        candidate = expected_positions - inverse_diagonal[:, None] * gradient
        expected_positions[~pinned] = (
            candidate[~pinned]
            if iteration == 0
            else omega * candidate[~pinned]
            + (1.0 - omega) * previous_iteration[~pinned]
        )
        expected_positions[pinned] = positions[pinned]
        previous_iteration = old_iteration
    expected_velocity[~pinned] += (
        expected_positions[~pinned] - predicted[~pinned]
    ) / dt

    result_positions, result_velocity = cloth.implicit_step(
        positions,
        velocity,
        edges,
        rest,
        masses,
        pinned,
        dt=dt,
        stiffness=stiffness,
        gravity=gravity,
        damping=damping,
        iterations=iterations,
    )
    np.testing.assert_allclose(result_positions, expected_positions, rtol=0.0, atol=1e-13)
    np.testing.assert_allclose(result_velocity, expected_velocity, rtol=0.0, atol=1e-13)


def test_hw3_velocity_smoothing_never_couples_disconnected_tetrahedra() -> None:
    fem = _module("fem")
    first = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    )
    second = first + np.array([10.0, 0.0, 0.0])
    rest = np.vstack((first, second))
    velocity = np.zeros_like(rest)
    velocity[:4, 0] = 1.0
    velocity[4:, 0] = -1.0

    _, smoothed, _ = fem.explicit_step(
        rest,
        velocity,
        tetrahedra=np.array([[0, 1, 2, 3], [4, 5, 6, 7]]),
        rest_positions=rest,
        masses=np.ones(8),
        dt=0.01,
        lame_lambda=40.0,
        lame_mu=25.0,
        gravity=np.zeros(3),
        damping=1.0,
        floor_y=-100.0,
        smoothing=1.0,
    )
    np.testing.assert_allclose(smoothed[:4], velocity[:4], atol=1e-14)
    np.testing.assert_allclose(smoothed[4:], velocity[4:], atol=1e-14)


def test_hw4_single_cell_mask_has_exact_poisson_solution_and_no_pressure_leakage() -> None:
    waves = _module("waves")
    new_height = np.zeros((5, 5))
    low_height = np.zeros_like(new_height)
    mask = np.zeros_like(new_height, dtype=bool)
    mask[2, 2] = True
    low_height[2, 2] = -0.2

    coupled, pressure, residual = waves.one_way_coupling(
        new_height,
        low_height,
        mask,
        rate=0.005,
        gamma=0.004,
        tolerance=1e-12,
    )
    assert residual < 1e-12
    np.testing.assert_allclose(pressure[2, 2], 10.0, atol=1e-14)
    np.testing.assert_array_equal(pressure[~mask], 0.0)
    np.testing.assert_allclose(coupled[2, 2], -0.0008, atol=1e-15)
    # Equation 2 applies the virtual-pressure Laplacian to the water field;
    # adjacent water columns receive +gamma*pressure*rate.
    np.testing.assert_allclose(coupled[2, 1], 0.0002, atol=1e-15)


def test_checked_in_result_tree_matches_two_fresh_generations(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    generated = [tmp_path / "first", tmp_path / "second"]
    for output in generated:
        completed = subprocess.run(
            [sys.executable, "-m", "games103.generate", "--output", str(output)],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=180,
        )
        assert completed.returncode == 0, completed.stdout

    first_digest = _tree_digest(generated[0])
    assert first_digest == _tree_digest(generated[1])
    assert first_digest == _tree_digest(RESULTS)
    assert "lab1-metrics.json" in first_digest
    assert "lab2.png" in first_digest
