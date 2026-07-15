"""Independent numerical and artifact oracles for GAMES103's four Unity labs."""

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
COURSE = ROOT / "assignments" / "games103"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"


def _module(name: str):
    assert ORACLES.is_dir(), f"missing headless oracle package: {ORACLES}"
    sys.path.insert(0, str(ORACLES))
    try:
        return importlib.import_module(f"games103.{name}")
    finally:
        sys.path.pop(0)


def _normalized_quaternion_product(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = left
    w2, x2, y2, z2 = right
    value = np.array(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ],
        dtype=float,
    )
    return value / np.linalg.norm(value)


def test_lab1_leapfrog_orientation_and_impulse_response() -> None:
    rigid = _module("rigid")
    position = np.array([0.0, 0.6, 0.0])
    orientation = np.array([1.0, 0.0, 0.0, 0.0])
    velocity = np.array([1.0, 2.0, 3.0])
    omega = np.array([0.0, 0.0, math.pi])

    updated = rigid.integrate(
        position,
        orientation,
        velocity,
        omega,
        dt=0.1,
        gravity=np.array([0.0, -9.81, 0.0]),
        linear_decay=1.0,
        angular_decay=1.0,
        launched=True,
    )
    new_position, new_orientation, new_velocity, new_omega = updated
    expected_velocity = velocity + np.array([0.0, -9.81, 0.0]) * 0.1
    np.testing.assert_allclose(new_velocity, expected_velocity, atol=1e-12)
    np.testing.assert_allclose(new_position, position + expected_velocity * 0.1, atol=1e-12)
    expected_rotation = np.array([math.cos(math.pi / 20.0), 0.0, 0.0, math.sin(math.pi / 20.0)])
    np.testing.assert_allclose(
        new_orientation,
        _normalized_quaternion_product(expected_rotation, orientation),
        atol=1e-10,
    )
    np.testing.assert_allclose(new_omega, omega, atol=1e-12)

    waiting = rigid.integrate(
        position,
        orientation,
        velocity,
        omega,
        dt=0.1,
        gravity=np.array([0.0, -9.81, 0.0]),
        linear_decay=0.99,
        angular_decay=1.0,
        launched=False,
    )
    np.testing.assert_allclose(waiting[0], position, atol=0.0)
    np.testing.assert_allclose(waiting[2], velocity, atol=0.0)
    assert not np.allclose(waiting[1], orientation)

    body_vertices = np.array([[0.5, -0.5, 0.0], [0.5, 0.5, 0.0]])
    response = rigid.resolve_plane_collision(
        body_vertices=body_vertices,
        position=np.array([0.0, 0.4, 0.0]),
        orientation=orientation,
        linear_velocity=np.array([0.0, -2.0, 0.0]),
        angular_velocity=np.zeros(3),
        mass=2.0,
        inertia_body=np.diag([0.5, 0.5, 0.5]),
        plane_normal=np.array([0.0, 1.0, 0.0]),
        plane_offset=0.0,
        restitution=0.5,
        friction=0.0,
    )
    assert response.contact_count == 1
    np.testing.assert_allclose(response.contact_point, [0.5, -0.1, 0.0], atol=1e-12)
    contact_arm = response.contact_point - np.array([0.0, 0.4, 0.0])
    contact_velocity = response.linear_velocity + np.cross(
        response.angular_velocity, contact_arm
    )
    assert contact_velocity[1] >= 0.999999
    assert abs(response.angular_velocity[2]) > 1e-6
    assert response.normal_impulse > 0.0


def _cloth_fixture() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    positions = np.array(
        [[0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [0.0, 0.0, 0.0], [1.0, 0.0, 0.0]],
        dtype=float,
    )
    edges = np.array([[0, 1], [0, 2], [1, 3], [2, 3], [0, 3], [1, 2]], dtype=int)
    rest = np.linalg.norm(positions[edges[:, 0]] - positions[edges[:, 1]], axis=1)
    masses = np.ones(4)
    pinned = np.array([True, True, False, False])
    return positions, edges, rest, masses, pinned


def test_lab2_implicit_gradient_pbd_pins_and_sphere_collision() -> None:
    cloth = _module("cloth")
    positions, edges, rest, masses, pinned = _cloth_fixture()
    x_tilde = positions.copy()
    x_tilde[2:, 1] -= 0.03
    displaced = x_tilde.copy()
    displaced[3] += [0.04, -0.02, 0.03]
    dt = 0.02
    stiffness = 80.0
    gravity = np.array([0.0, -9.81, 0.0])
    gradient = cloth.objective_gradient(
        displaced, x_tilde, edges, rest, masses, dt, stiffness, gravity
    )
    epsilon = 1e-6
    numerical = np.zeros_like(displaced)
    for vertex in range(len(displaced)):
        for axis in range(3):
            plus = displaced.copy()
            minus = displaced.copy()
            plus[vertex, axis] += epsilon
            minus[vertex, axis] -= epsilon
            numerical[vertex, axis] = (
                cloth.objective(plus, x_tilde, edges, rest, masses, dt, stiffness, gravity)
                - cloth.objective(minus, x_tilde, edges, rest, masses, dt, stiffness, gravity)
            ) / (2.0 * epsilon)
    np.testing.assert_allclose(gradient, numerical, rtol=2e-5, atol=2e-5)

    velocities = np.zeros_like(positions)
    implicit_x, implicit_v = cloth.implicit_step(
        positions,
        velocities,
        edges,
        rest,
        masses,
        pinned,
        dt=dt,
        stiffness=stiffness,
        gravity=gravity,
        damping=0.995,
        iterations=64,
    )
    pbd_x, pbd_v = cloth.pbd_step(
        positions,
        velocities,
        edges,
        rest,
        pinned,
        dt=dt,
        gravity=gravity,
        damping=0.995,
        iterations=64,
    )
    for result_x, result_v in ((implicit_x, implicit_v), (pbd_x, pbd_v)):
        np.testing.assert_allclose(result_x[pinned], positions[pinned], atol=1e-12)
        np.testing.assert_allclose(result_v[pinned], 0.0, atol=1e-12)
        stretch = np.linalg.norm(result_x[edges[:, 0]] - result_x[edges[:, 1]], axis=1) / rest
        assert np.max(stretch) < 1.08
        assert np.all(np.isfinite(result_x)) and np.all(np.isfinite(result_v))

    colliding = pbd_x.copy()
    colliding[2] = [0.0, 0.0, 0.0]
    projected, projected_velocity = cloth.project_sphere(
        colliding,
        pbd_v,
        center=np.zeros(3),
        radius=0.75,
        dt=dt,
        pinned=pinned,
    )
    assert np.linalg.norm(projected[2]) >= 0.75 - 1e-12
    np.testing.assert_allclose(projected[pinned], colliding[pinned], atol=0.0)
    assert np.all(np.isfinite(projected_velocity))


def test_lab3_stvk_rest_rotation_gradient_and_stable_step() -> None:
    fem = _module("fem")
    rest = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        dtype=float,
    )
    expected_edge = np.eye(3)
    np.testing.assert_allclose(fem.edge_matrix(rest), expected_edge, atol=0.0)

    rest_energy, rest_forces = fem.stvk_energy_forces(rest, rest, lame_lambda=40.0, lame_mu=25.0)
    assert abs(rest_energy) < 1e-12
    np.testing.assert_allclose(rest_forces, 0.0, atol=1e-11)

    theta = 0.61
    rotation = np.array(
        [[math.cos(theta), -math.sin(theta), 0.0], [math.sin(theta), math.cos(theta), 0.0], [0.0, 0.0, 1.0]]
    )
    rigid = rest @ rotation.T + np.array([2.0, -1.0, 0.5])
    rigid_energy, rigid_forces = fem.stvk_energy_forces(
        rigid, rest, lame_lambda=40.0, lame_mu=25.0
    )
    assert abs(rigid_energy) < 1e-10
    np.testing.assert_allclose(rigid_forces, 0.0, atol=2e-9)

    deformed = rest.copy()
    deformed[1] += [0.12, 0.03, -0.02]
    energy, forces = fem.stvk_energy_forces(deformed, rest, lame_lambda=40.0, lame_mu=25.0)
    assert energy > 0.0
    np.testing.assert_allclose(np.sum(forces, axis=0), 0.0, atol=1e-10)
    epsilon = 1e-6
    plus = deformed.copy()
    minus = deformed.copy()
    plus[1, 0] += epsilon
    minus[1, 0] -= epsilon
    derivative = (
        fem.stvk_energy_forces(plus, rest, 40.0, 25.0)[0]
        - fem.stvk_energy_forces(minus, rest, 40.0, 25.0)[0]
    ) / (2.0 * epsilon)
    assert math.isclose(forces[1, 0], -derivative, rel_tol=2e-5, abs_tol=2e-5)

    positions = deformed.copy()
    velocities = np.zeros_like(positions)
    initial_energy = energy
    for _ in range(300):
        positions, velocities, metrics = fem.explicit_step(
            positions,
            velocities,
            tetrahedra=np.array([[0, 1, 2, 3]], dtype=int),
            rest_positions=rest,
            masses=np.ones(4),
            dt=2e-4,
            lame_lambda=40.0,
            lame_mu=25.0,
            gravity=np.zeros(3),
            damping=0.9995,
            floor_y=-10.0,
            smoothing=0.03,
        )
    assert np.all(np.isfinite(positions)) and np.all(np.isfinite(velocities))
    assert metrics["elastic_energy"] < initial_energy * 1.1


def test_lab4_zero_volume_ripples_neumann_boundary_and_cg_coupling() -> None:
    waves = _module("waves")
    height = np.zeros((33, 33), dtype=float)
    disturbed = waves.add_zero_volume_drop(height, row=16, column=16, amplitude=1.0)
    assert math.isclose(float(np.sum(disturbed)), 0.0, abs_tol=1e-12)
    assert math.isclose(float(disturbed[16, 16]), 1.0, abs_tol=1e-12)

    old = np.zeros_like(disturbed)
    current = disturbed
    initial_peak = float(np.max(np.abs(current)))
    for _ in range(200):
        new = waves.shallow_wave_step(current, old, damping=0.996, rate=0.005)
        old, current = current, new
    assert np.all(np.isfinite(current))
    assert math.isclose(float(np.sum(current)), 0.0, abs_tol=2e-10)
    assert 0.0 < float(np.max(np.abs(current))) < initial_peak
    assert np.max(np.abs(current[12:21, 12:21])) > 1e-5
    constant = np.full((9, 9), 3.25)
    np.testing.assert_allclose(
        waves.shallow_wave_step(constant, constant, damping=0.996, rate=0.005),
        constant,
        atol=1e-12,
    )

    new_height = np.zeros((17, 17), dtype=float)
    low_height = np.zeros_like(new_height)
    mask = np.zeros_like(new_height, dtype=bool)
    mask[7:10, 7:10] = True
    low_height[mask] = -0.2
    coupled, pressure, residual = waves.one_way_coupling(
        new_height, low_height, mask, rate=0.005, gamma=0.004, tolerance=1e-10
    )
    assert residual < 1e-7
    assert np.all(np.isfinite(coupled)) and np.all(np.isfinite(pressure))
    assert np.max(np.abs(coupled)) > 0.0
    assert np.max(np.abs(coupled[~mask])) > 0.0


def test_portable_result_generator_is_deterministic_and_writes_real_artifacts(tmp_path: Path) -> None:
    assert (ORACLES / "games103" / "generate.py").is_file()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    first = tmp_path / "first"
    second = tmp_path / "second"
    for output in (first, second):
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
    for lab in range(1, 5):
        metrics_name = f"lab{lab}-metrics.json"
        image_name = f"lab{lab}.png"
        first_metrics = (first / metrics_name).read_bytes()
        assert first_metrics == (second / metrics_name).read_bytes()
        metrics = json.loads(first_metrics)
        assert metrics["finite"] is True
        first_image = (first / image_name).read_bytes()
        assert first_image == (second / image_name).read_bytes()
        assert first_image.startswith(b"\x89PNG\r\n\x1a\n")
        assert len(first_image) > 2_000
