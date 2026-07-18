"""Fixed portable acceptance tests for the two public GAMES401 artifacts."""

from __future__ import annotations

import hashlib
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games401"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"


def _module(name: str):
    assert ORACLES.is_dir(), f"missing headless oracle package: {ORACLES}"
    sys.path.insert(0, str(ORACLES))
    try:
        sys.modules.pop(f"games401.{name}", None)
        return importlib.import_module(f"games401.{name}")
    finally:
        sys.path.pop(0)


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def test_homework1_remove_duplicates_matches_sorted_cuda_semantics_on_edge_cases() -> None:
    duplicate = _module("duplicates")
    fixtures = [
        [],
        [7],
        [4] * 400,
        list(range(20)),
        list(range(19, -1, -1)),
        [index % 20 for index in range(1_000_000)],
    ]
    rng = np.random.default_rng(401)
    for size in (0, 1, 2, 63, 64, 65, 127, 128, 129, 255, 256, 257, 1023, 1024, 1025):
        fixtures.append(rng.integers(0, max(1, size // 3 + 1), size=size, dtype=np.uint32))
    for values in fixtures:
        first = duplicate.remove_duplicates(np.asarray(values, dtype=np.uint32))
        second = duplicate.remove_duplicates(np.asarray(values, dtype=np.uint32))
        expected = np.asarray(sorted(set(int(value) for value in values)), dtype=np.uint32)
        assert first.dtype == np.uint32
        assert np.array_equal(first, expected)
        assert np.array_equal(first, second)

    extreme = np.array([2**32 - 1, 0, 2**32 - 1, 17, 0, 18], dtype=np.uint32)
    assert np.array_equal(
        duplicate.remove_duplicates(extreme),
        np.array([0, 17, 18, 2**32 - 1], dtype=np.uint32),
    )


def test_homework1_count_scan_scatter_contract_and_completed_cuda_source() -> None:
    duplicate = _module("duplicates")
    sorted_values = np.array([1, 1, 1, 3, 5, 5, 8, 8, 8, 9], dtype=np.uint32)
    flags = np.asarray(duplicate.count_unique_flags(sorted_values), dtype=np.uint32)
    np.testing.assert_array_equal(flags, [1, 0, 0, 1, 1, 0, 1, 0, 0, 1])
    radix = np.asarray(duplicate.exclusive_scan(flags), dtype=np.uint32)
    np.testing.assert_array_equal(radix, [0, 1, 1, 1, 2, 3, 3, 4, 4, 4])
    output = np.asarray(duplicate.scatter_unique(sorted_values, flags, radix), dtype=np.uint32)
    np.testing.assert_array_equal(output, [1, 3, 5, 8, 9])
    assert int(flags.sum()) == len(output)

    cuda = COURSE / "homework1" / "peridyno" / "tests" / "Cuda" / "Homework" / "RemoveDuplicates.cu"
    assert cuda.is_file()
    source = cuda.read_text(encoding="utf-8")
    for token in (
        "K_CountNumber",
        "K_RemoveDuplicates",
        "exclusive",
        "tId >=",
        "counter[tId]",
        "output[radix[tId]]",
    ):
        assert token in source
    assert "TODO: replace your algorithm" not in source and "YOUR CODE" not in source


def _elastic_fixture(simulation):
    positions = np.array(
        [
            [-0.5, 0.0, 0.0],
            [0.5, 0.0, 0.0],
            [-0.5, 1.0, 0.0],
            [0.5, 1.0, 0.0],
            [-0.5, 0.0, 1.0],
            [0.5, 0.0, 1.0],
            [-0.5, 1.0, 1.0],
            [0.5, 1.0, 1.0],
        ],
        dtype=float,
    )
    bonds = simulation.radius_bonds(positions, horizon=1.05)
    return positions, bonds


def test_final_peridynamic_pipeline_conserves_momentum_and_is_deterministic() -> None:
    simulation = _module("simulation")
    rest, bonds = _elastic_fixture(simulation)
    positions = rest.copy()
    positions[7] += [0.08, -0.03, 0.04]
    velocities = np.tile([0.35, -0.12, 0.08], (len(rest), 1))
    initial_center = positions.mean(axis=0)
    initial_momentum = velocities.sum(axis=0)
    first = simulation.simulate(
        positions,
        velocities,
        rest_positions=rest,
        bonds=bonds,
        steps=800,
        dt=2e-4,
        stiffness=80.0,
        damping=0.0,
        gravity=np.zeros(3),
        floor_y=-10.0,
    )
    second = simulation.simulate(
        positions,
        velocities,
        rest_positions=rest,
        bonds=bonds,
        steps=800,
        dt=2e-4,
        stiffness=80.0,
        damping=0.0,
        gravity=np.zeros(3),
        floor_y=-10.0,
    )
    for key in (
        "positions",
        "velocities",
        "kinetic_energy",
        "elastic_energy",
        "gravitational_energy",
        "center_of_mass",
    ):
        assert np.array_equal(np.asarray(first[key]), np.asarray(second[key]))
        assert np.isfinite(np.asarray(first[key])).all()
    final_momentum = np.asarray(first["velocities"])[-1].sum(axis=0)
    np.testing.assert_allclose(final_momentum, initial_momentum, atol=2e-9)
    elapsed = 800 * 2e-4
    expected_center = initial_center + initial_momentum / len(rest) * elapsed
    np.testing.assert_allclose(first["center_of_mass"][-1], expected_center, atol=2e-9)
    energy = np.asarray(first["kinetic_energy"]) + np.asarray(first["elastic_energy"])
    assert np.ptp(energy) < 0.01 * max(1e-12, energy[0])


def test_final_damping_collision_and_controller_controls_are_physical() -> None:
    simulation = _module("simulation")
    rest, bonds = _elastic_fixture(simulation)
    positions = rest + [0.0, 0.25, 0.0]
    positions[7] += [0.12, 0.0, 0.0]
    result = simulation.simulate(
        positions,
        np.zeros_like(positions),
        rest_positions=rest + [0.0, 0.25, 0.0],
        bonds=bonds,
        steps=2500,
        dt=5e-4,
        stiffness=55.0,
        damping=0.8,
        gravity=np.array([0.0, -9.81, 0.0]),
        floor_y=0.0,
        restitution=0.25,
        friction=0.2,
    )
    out_positions = np.asarray(result["positions"])
    out_velocities = np.asarray(result["velocities"])
    assert np.min(out_positions[..., 1]) >= -1e-10
    assert np.isfinite(out_positions).all() and np.isfinite(out_velocities).all()
    gravitational = np.asarray(result["gravitational_energy"])
    np.testing.assert_allclose(
        gravitational,
        -np.sum(out_positions * np.array([0.0, -9.81, 0.0]), axis=(1, 2)),
        atol=1e-12,
    )
    mechanical = (
        np.asarray(result["kinetic_energy"])
        + np.asarray(result["elastic_energy"])
        + gravitational
    )
    assert mechanical[-1] < mechanical[0]
    assert np.max(np.linalg.norm(out_positions[-1] - out_positions[-1].mean(axis=0), axis=1)) < 2.0

    controller = simulation.SimulationController(seed=401)
    initial = controller.snapshot()
    controller.set_paused(True)
    controller.step(frame_dt=1.0 / 60.0)
    assert controller.snapshot() == initial
    controller.set_paused(False)
    controller.set_time_scale(0.5)
    controller.step(frame_dt=1.0 / 60.0)
    assert controller.time > 0.0
    controller.reset()
    assert controller.snapshot() == initial

    main = COURSE / "final-simulation" / "peridyno" / "main.cpp"
    assert main.is_file()
    source = main.read_text(encoding="utf-8")
    for token in ("SceneGraph", "ElasticBody", "StaticBoundary", "setPaused", "reset", "timeScale"):
        assert token in source
    assert "YOUR CODE" not in source


def test_final_floor_contact_never_finishes_with_inward_normal_velocity() -> None:
    simulation = _module("simulation")
    particle = np.zeros((1, 3), dtype=float)
    empty_bonds = np.empty((0, 3), dtype=float)

    for restitution in (0.0, 0.25, 0.5, 1.0):
        result = simulation.simulate(
            particle,
            particle,
            rest_positions=particle,
            bonds=empty_bonds,
            steps=1,
            dt=0.01,
            stiffness=0.0,
            damping=0.0,
            gravity=np.array([0.0, -9.81, 0.0]),
            floor_y=0.0,
            restitution=restitution,
            friction=0.0,
        )
        final_position = np.asarray(result["positions"])[-1, 0]
        final_velocity = np.asarray(result["velocities"])[-1, 0]
        assert final_position[1] >= -1e-12
        if np.isclose(final_position[1], 0.0, atol=1e-12):
            assert final_velocity[1] >= -1e-12

    settled = simulation.simulate(
        particle,
        particle,
        rest_positions=particle,
        bonds=empty_bonds,
        steps=200,
        dt=0.01,
        stiffness=0.0,
        damping=0.0,
        gravity=np.array([0.0, -9.81, 0.0]),
        floor_y=0.0,
        restitution=0.0,
        friction=0.0,
    )
    settled_positions = np.asarray(settled["positions"])
    settled_velocities = np.asarray(settled["velocities"])
    floor_snapshots = np.isclose(settled_positions[:, 0, 1], 0.0, atol=1e-12)
    assert np.all(settled_positions[:, 0, 1] >= -1e-12)
    assert np.all(settled_velocities[floor_snapshots, 0, 1] >= -1e-12)


def test_final_floor_contact_handles_exact_endpoint_once_without_pinning_separation() -> None:
    simulation = _module("simulation")
    particle = np.zeros((1, 3), dtype=float)
    empty_bonds = np.empty((0, 3), dtype=float)
    gravity = np.array([0.0, -9.81, 0.0])
    dt = 0.01
    impact_speed = 0.5 * 9.81 * dt
    exact_endpoint_velocity = np.array([[1.0, impact_speed, -2.0]])

    for restitution in (0.0, 0.25, 0.5, 1.0):
        one_step = simulation.simulate(
            particle,
            exact_endpoint_velocity,
            rest_positions=particle,
            bonds=empty_bonds,
            steps=1,
            dt=dt,
            stiffness=0.0,
            damping=0.0,
            gravity=gravity,
            floor_y=0.0,
            restitution=restitution,
            friction=0.2,
        )
        final_position = np.asarray(one_step["positions"])[-1, 0]
        final_velocity = np.asarray(one_step["velocities"])[-1, 0]
        np.testing.assert_allclose(final_position[1], 0.0, atol=1e-15)
        np.testing.assert_allclose(final_velocity[1], restitution * impact_speed, atol=1e-15)
        # The newly inferred endpoint impact receives tangential friction once.
        np.testing.assert_allclose(final_velocity[[0, 2]], [0.8, -1.6], atol=1e-15)

        many_steps = simulation.simulate(
            particle,
            np.array([[0.0, impact_speed, 0.0]]),
            rest_positions=particle,
            bonds=empty_bonds,
            steps=200,
            dt=dt,
            stiffness=0.0,
            damping=0.0,
            gravity=gravity,
            floor_y=0.0,
            restitution=restitution,
            friction=0.0,
        )
        positions = np.asarray(many_steps["positions"])[:, 0, 1]
        velocities = np.asarray(many_steps["velocities"])[:, 0, 1]
        floor_snapshots = np.isclose(positions, 0.0, atol=1e-12)
        assert np.all(positions >= -1e-12)
        assert np.all(velocities[floor_snapshots] >= -1e-12)

    projected_once = simulation.simulate(
        np.array([[0.0, 0.001, 0.0]]),
        np.array([[1.0, -0.2, -2.0]]),
        rest_positions=np.array([[0.0, 0.001, 0.0]]),
        bonds=empty_bonds,
        steps=1,
        dt=dt,
        stiffness=0.0,
        damping=0.0,
        gravity=np.zeros(3),
        floor_y=0.0,
        restitution=0.5,
        friction=0.2,
    )
    np.testing.assert_allclose(
        np.asarray(projected_once["velocities"])[-1, 0],
        [0.8, 0.1, -1.6],
        atol=1e-15,
    )

    separating = simulation.simulate(
        particle,
        np.array([[1.0, 0.2, -2.0]]),
        rest_positions=particle,
        bonds=empty_bonds,
        steps=1,
        dt=dt,
        stiffness=0.0,
        damping=0.0,
        gravity=np.zeros(3),
        floor_y=0.0,
        restitution=0.5,
        friction=0.2,
    )
    assert np.asarray(separating["positions"])[-1, 0, 1] > 0.0
    np.testing.assert_allclose(
        np.asarray(separating["velocities"])[-1, 0],
        [1.0, 0.2, -2.0],
        atol=1e-15,
    )


def test_nvidia_verifier_uses_a_disposable_provenance_checked_tree() -> None:
    verify = COURSE / "verify_nvidia.sh"
    syntax = subprocess.run(
        ["bash", "-n", str(verify)],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=30,
    )
    assert syntax.returncode == 0, syntax.stdout

    source = verify.read_text(encoding="utf-8")
    for token in (
        'REPOSITORY="https://github.com/PeriDyno/peridyno.git"',
        'RUN_ROOT="$(mktemp -d',
        "games401-nvidia.",
        "cleanup()",
        "trap cleanup EXIT",
        "git clone --no-checkout",
        "remote get-url origin",
        "rev-parse HEAD",
        "status --porcelain=v1 --untracked-files=all",
        "submodule status --recursive",
        "--config Release",
        "-C Release",
        "-print -quit",
    ):
        assert token in source
    for unsafe in (
        "GAMES401_PERIDYNO_WORKTREE",
        "GAMES401_PERIDYNO_BUILD",
        "head -n",
        "-perm -111",
    ):
        assert unsafe not in source


def test_external_cuda_contract_teaching_notes_and_deterministic_evidence(tmp_path: Path) -> None:
    for artifact in ("homework1", "final-simulation"):
        readme = COURSE / artifact / "README.md"
        assert readme.is_file()
        text = readme.read_text(encoding="utf-8")
        for heading in ("Algorithm", "Run", "Verification", "Limitations"):
            assert heading in text
        for token in ("CUDA", "NVIDIA", "external"):
            assert token.lower() in text.lower()
    verify = COURSE / "verify_nvidia.sh"
    assert verify.is_file() and os.access(verify, os.X_OK)
    verify_text = verify.read_text(encoding="utf-8")
    for token in ("cmake", "ctest", "RemoveDuplicates", "final-simulation"):
        assert token in verify_text

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    first, second = tmp_path / "first", tmp_path / "second"
    for output in (first, second):
        completed = subprocess.run(
            [sys.executable, "-m", "games401.generate", "--output", str(output)],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=240,
        )
        assert completed.returncode == 0, completed.stdout
    expected = {"homework1.png", "final-simulation.png", "metrics.json"}
    assert {path.name for path in first.iterdir()} == expected
    assert _tree_digest(first) == _tree_digest(second)
    metrics = json.loads((first / "metrics.json").read_text(encoding="utf-8"))
    assert set(metrics) == {"homework1", "final-simulation"}
    final_metrics = metrics["final-simulation"]
    for point in ("initial", "final"):
        components = sum(
            final_metrics[f"{point}_{name}_energy"]
            for name in ("kinetic", "elastic", "gravitational")
        )
        assert np.isclose(final_metrics[f"{point}_mechanical_energy"], components)
    assert final_metrics["final_mechanical_energy"] < final_metrics["initial_mechanical_energy"]
    for name in ("homework1", "final-simulation"):
        path = first / f"{name}.png"
        pixels = np.asarray(Image.open(path).convert("RGB"))
        assert pixels.shape[1] >= 192 and pixels.shape[0] >= 128
        assert np.std(pixels) > 10.0 and path.stat().st_size > 8_000
    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "keep.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    refused = subprocess.run(
        [sys.executable, "-m", "games401.generate", "--output", str(occupied)],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=30,
    )
    assert refused.returncode != 0 and sentinel.read_text(encoding="utf-8") == "preserve"
    assert list(occupied.iterdir()) == [sentinel]
    assert RESULTS.is_dir() and _tree_digest(RESULTS) == _tree_digest(first)
