"""Fixed headless acceptance tests for the four public GAMES201 artifacts."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games201"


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


def _total_variation(array: np.ndarray) -> float:
    return float(
        np.abs(np.diff(array, axis=0)).sum()
        + np.abs(np.diff(array, axis=1)).sum()
    )


def test_hw0_is_a_deterministic_nontrivial_taichi_particle_program():
    hw0 = COURSE / "hw0-taichi"
    simulation = _load(hw0 / "simulation.py", "games201_hw0_simulation")

    first = simulation.simulate_bouncing_particles(
        seed=201, n_particles=128, steps=120, dt=1.0 / 240.0
    )
    second = simulation.simulate_bouncing_particles(
        seed=201, n_particles=128, steps=120, dt=1.0 / 240.0
    )
    assert set(first) >= {"positions", "velocities", "kinetic_energy"}
    positions = np.asarray(first["positions"], dtype=float)
    velocities = np.asarray(first["velocities"], dtype=float)
    energy = np.asarray(first["kinetic_energy"], dtype=float)
    assert positions.shape == velocities.shape == (121, 128, 2)
    assert energy.shape == (121,)
    assert np.isfinite(positions).all() and np.isfinite(velocities).all()
    assert np.isfinite(energy).all()
    assert np.array_equal(positions, np.asarray(second["positions"]))
    assert np.array_equal(velocities, np.asarray(second["velocities"]))
    assert np.all((positions >= 0.0) & (positions <= 1.0))
    assert np.mean(np.linalg.norm(positions[-1] - positions[0], axis=1)) > 0.02
    assert np.ptp(positions[-1, :, 0]) > 0.5
    assert np.ptp(positions[-1, :, 1]) > 0.5
    assert np.max(np.abs(energy - energy[0])) <= max(1e-10, energy[0] * 1e-8)

    app_source = (hw0 / "taichi_app.py").read_text(encoding="utf-8")
    for token in ("import taichi as ti", "ti.init", "@ti.kernel", "ti.field"):
        assert token in app_source


def test_hw1_backward_euler_stabilizes_a_stiff_oscillator():
    module = _load(
        COURSE / "hw1-implicit-integrator" / "integrators.py",
        "games201_hw1_integrators",
    )

    explicit = module.simulate_oscillator(
        method="explicit",
        x0=1.0,
        v0=0.0,
        stiffness=2500.0,
        mass=1.0,
        dt=0.05,
        steps=24,
    )
    implicit = module.simulate_oscillator(
        method="backward_euler",
        x0=1.0,
        v0=0.0,
        stiffness=2500.0,
        mass=1.0,
        dt=0.05,
        steps=24,
    )
    for result in (explicit, implicit):
        assert set(result) >= {"position", "velocity", "energy"}
        assert np.asarray(result["position"]).shape == (25,)
        assert np.isfinite(np.asarray(result["energy"])).all()
    assert float(np.max(explicit["energy"])) > 1_000.0 * explicit["energy"][0]
    assert implicit["energy"][-1] < implicit["energy"][0]
    assert float(np.max(np.abs(implicit["position"]))) <= 1.0

    fine_explicit = module.simulate_oscillator(
        method="explicit",
        x0=0.7,
        v0=-0.2,
        stiffness=25.0,
        mass=1.0,
        dt=1e-4,
        steps=1000,
    )
    fine_implicit = module.simulate_oscillator(
        method="backward_euler",
        x0=0.7,
        v0=-0.2,
        stiffness=25.0,
        mass=1.0,
        dt=1e-4,
        steps=1000,
    )
    omega = 5.0
    time = 0.1
    exact = 0.7 * np.cos(omega * time) + (-0.2 / omega) * np.sin(omega * time)
    assert abs(fine_explicit["position"][-1] - exact) < 2e-4
    assert abs(fine_implicit["position"][-1] - exact) < 2e-4
    assert abs(fine_explicit["position"][-1] - fine_implicit["position"][-1]) < 4e-4


def test_topopt_optimality_criteria_and_filter_match_the_assignment_equations():
    module = _load(COURSE / "topopt" / "optimizer.py", "games201_topopt_optimizer")
    density = np.full((8, 12), 0.5)
    sensitivity = np.linspace(0.2, 4.0, density.size).reshape(density.shape)
    updated = np.asarray(
        module.optimality_criteria(
            density,
            sensitivity,
            volume_fraction=0.4,
            minimum_density=0.01,
            change_limit=0.2,
        )
    )
    assert updated.shape == density.shape
    assert np.isfinite(updated).all()
    assert np.all((updated >= 0.01) & (updated <= 1.0))
    assert np.max(np.abs(updated - density)) <= 0.2 + 1e-10
    assert np.isclose(updated.mean(), 0.4, atol=1e-8)
    assert updated.ravel()[-1] > updated.ravel()[0]

    checkerboard = 1.0 + 0.8 * (
        (np.indices(density.shape).sum(axis=0) % 2) * 2.0 - 1.0
    )
    filtered = np.asarray(
        module.sensitivity_filter(checkerboard, density, radius=1.5)
    )
    assert filtered.shape == checkerboard.shape
    assert np.isfinite(filtered).all()
    assert _total_variation(filtered) < 0.35 * _total_variation(checkerboard)
    constant = module.sensitivity_filter(np.full_like(density, 3.25), density, 2.2)
    assert np.allclose(constant, 3.25)
    assert np.array_equal(
        module.sensitivity_filter(checkerboard, density, 0.0), checkerboard
    )


def test_topopt_boundary_conditions_cover_mbb_cantilever_and_bridge():
    module = _load(COURSE / "topopt" / "optimizer.py", "games201_topopt_bc")
    nx, ny = 8, 4

    mbb = module.boundary_conditions(nx, ny, "mbb")
    fixed = np.asarray(mbb["fixed"], dtype=bool)
    loads = np.asarray(mbb["loads"], dtype=float)
    assert fixed.shape == loads.shape == (nx + 1, ny + 1, 2)
    assert fixed[0, :, 0].all() and fixed[nx, 0, 1]
    assert fixed.sum() == ny + 2
    assert loads[0, ny, 1] == -1.0 and np.count_nonzero(loads) == 1

    cantilever = module.boundary_conditions(nx, ny, "cantilever")
    fixed = np.asarray(cantilever["fixed"], dtype=bool)
    loads = np.asarray(cantilever["loads"], dtype=float)
    assert fixed[0, 0].all() and fixed[0, ny].all()
    assert fixed.sum() == 4
    assert loads[nx, ny // 2, 1] == -1.0 and np.count_nonzero(loads) == 1

    bridge = module.boundary_conditions(nx, ny, "bridge")
    fixed = np.asarray(bridge["fixed"], dtype=bool)
    loads = np.asarray(bridge["loads"], dtype=float)
    assert fixed[0, 0].all() and fixed[nx, 0].all()
    assert fixed.sum() == 4
    assert np.all(loads[:, ny, 1] == -1.0)
    assert np.count_nonzero(loads) == nx + 1


def test_topopt_runs_real_fem_iterations_and_completes_the_supplied_cpp():
    topopt = COURSE / "topopt"
    module = _load(topopt / "optimizer.py", "games201_topopt_solver")
    stiffness = np.asarray(module.element_stiffness(), dtype=float)
    assert stiffness.shape == (8, 8)
    assert np.allclose(stiffness, stiffness.T, atol=1e-12)
    assert np.linalg.eigvalsh(stiffness).min() >= -1e-9
    assert np.linalg.matrix_rank(stiffness, tol=1e-9) >= 5

    first = module.solve_topology(
        nx=16,
        ny=8,
        volume_fraction=0.4,
        penalty=3.0,
        filter_radius=1.5,
        iterations=12,
        boundary="cantilever",
    )
    second = module.solve_topology(
        nx=16,
        ny=8,
        volume_fraction=0.4,
        penalty=3.0,
        filter_radius=1.5,
        iterations=12,
        boundary="cantilever",
    )
    densities = np.asarray(first["density"], dtype=float)
    objectives = np.asarray(first["objective_history"], dtype=float)
    volumes = np.asarray(first["volume_history"], dtype=float)
    assert densities.shape == (8, 16)
    assert objectives.shape == volumes.shape == (12,)
    assert np.isfinite(densities).all() and np.isfinite(objectives).all()
    assert np.all(objectives > 0.0)
    assert np.allclose(volumes, 0.4, atol=2e-5)
    assert objectives[-1] < objectives[0]
    assert np.ptp(densities) > 0.25
    assert np.array_equal(densities, np.asarray(second["density"]))
    assert np.array_equal(objectives, np.asarray(second["objective_history"]))

    cpp = (topopt / "topopt.cpp").read_text(encoding="utf-8")
    assert "TODO" not in cpp and "// ..." not in cpp
    for token in (
        "optimality_criteria",
        "sensitivity_filtering",
        "case 2:",
        "case 3:",
    ):
        assert token in cpp


def test_final_mls_mpm_has_partition_of_unity_and_stable_particle_evolution():
    module = _load(
        COURSE / "final-physics-engine" / "mpm.py", "games201_final_mpm"
    )
    for fraction in (0.0, 0.17, 0.5, 0.83, 0.999):
        weights = np.asarray(module.quadratic_bspline_weights(fraction), dtype=float)
        assert weights.shape == (3,)
        assert np.all(weights >= 0.0)
        assert np.isclose(weights.sum(), 1.0, atol=1e-14)

    first = module.simulate_mls_mpm(
        seed=201,
        n_particles=192,
        steps=36,
        dt=2e-4,
        grid_resolution=32,
    )
    second = module.simulate_mls_mpm(
        seed=201,
        n_particles=192,
        steps=36,
        dt=2e-4,
        grid_resolution=32,
    )
    assert set(first) >= {
        "positions",
        "velocities",
        "deformation_gradients",
        "total_mass",
        "kinetic_energy",
    }
    positions = np.asarray(first["positions"], dtype=float)
    velocities = np.asarray(first["velocities"], dtype=float)
    deformation = np.asarray(first["deformation_gradients"], dtype=float)
    total_mass = np.asarray(first["total_mass"], dtype=float)
    energy = np.asarray(first["kinetic_energy"], dtype=float)
    assert positions.shape == velocities.shape == (37, 192, 2)
    assert deformation.shape == (37, 192, 2, 2)
    assert total_mass.shape == energy.shape == (37,)
    assert all(np.isfinite(item).all() for item in (positions, velocities, deformation))
    assert np.isfinite(total_mass).all() and np.isfinite(energy).all()
    assert np.all((positions >= 0.0) & (positions <= 1.0))
    assert np.allclose(total_mass, total_mass[0], rtol=0.0, atol=1e-12)
    assert total_mass[0] > 0.0
    assert np.mean(np.linalg.norm(positions[-1] - positions[0], axis=1)) > 1e-4
    assert np.max(np.abs(np.linalg.det(deformation) - 1.0)) < 0.35
    assert np.array_equal(positions, np.asarray(second["positions"]))
    assert np.array_equal(deformation, np.asarray(second["deformation_gradients"]))


def test_documentation_teaches_derivation_integration_and_failure_modes():
    for directory in (
        "hw0-taichi",
        "hw1-implicit-integrator",
        "topopt",
        "final-physics-engine",
    ):
        text = (COURSE / directory / "README.md").read_text(encoding="utf-8").lower()
        for concept in ("derivation", "integration", "verification", "failure modes"):
            assert concept in text, f"{directory} README lacks {concept}"


def test_result_generator_is_deterministic_and_refuses_occupied_outputs(tmp_path):
    script = COURSE / "tools" / "generate_results.py"
    first = tmp_path / "first"
    second = tmp_path / "second"
    command = [sys.executable, str(script), "--output"]
    subprocess.run(command + [str(first)], cwd=ROOT, check=True, timeout=180)
    subprocess.run(command + [str(second)], cwd=ROOT, check=True, timeout=180)
    assert _tree_digest(first) == _tree_digest(second)

    expected = {
        "hw0-summary.json",
        "hw0-final.png",
        "hw1-summary.json",
        "hw1-comparison.png",
        "topopt-summary.json",
        "topopt-density.png",
        "final-summary.json",
        "final-frame.png",
    }
    assert {path.name for path in first.iterdir()} == expected
    for json_path in first.glob("*.json"):
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        assert payload and isinstance(payload, dict)
        assert all(np.isfinite(value) for value in payload.values() if isinstance(value, float))
    for png_path in first.glob("*.png"):
        with Image.open(png_path) as image:
            image.load()
            pixels = np.asarray(image.convert("RGB"))
        assert pixels.shape[0] >= 128 and pixels.shape[1] >= 128
        assert np.unique(pixels.reshape(-1, 3), axis=0).shape[0] >= 8

    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "keep-me.txt"
    sentinel.write_text("user data", encoding="utf-8")
    failed = subprocess.run(
        command + [str(occupied)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert failed.returncode != 0
    assert sentinel.read_text(encoding="utf-8") == "user data"
    assert sorted(path.name for path in occupied.iterdir()) == ["keep-me.txt"]
