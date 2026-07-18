"""Fixed acceptance tests for the six public GAMES202 assignments.

The WebGL/C++ applications are the original execution lanes.  These compact CPU
oracles independently test the equations that those applications implement, so a
shader that merely produces a plausible image cannot satisfy the assignment.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games202"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"


def _module(name: str):
    assert ORACLES.is_dir(), f"missing headless oracle package: {ORACLES}"
    sys.path.insert(0, str(ORACLES))
    try:
        sys.modules.pop(f"games202.{name}", None)
        return importlib.import_module(f"games202.{name}")
    finally:
        sys.path.pop(0)


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _fibonacci_sphere(count: int) -> np.ndarray:
    index = np.arange(count, dtype=float)
    z = 1.0 - 2.0 * (index + 0.5) / count
    phi = index * (math.pi * (3.0 - math.sqrt(5.0)))
    radius = np.sqrt(np.maximum(0.0, 1.0 - z * z))
    return np.column_stack((radius * np.cos(phi), radius * np.sin(phi), z))


def test_hw0_blinn_phong_matches_reference_and_real_shader() -> None:
    shading = _module("shading")
    color = shading.blinn_phong(
        normal=[0.0, 0.0, 1.0],
        light_direction=[0.0, 0.0, 2.0],
        view_direction=[0.0, 0.0, 3.0],
        light_radiance=[4.0, 3.0, 2.0],
        diffuse=[0.25, 0.5, 0.75],
        specular=[0.1, 0.2, 0.3],
        shininess=32.0,
        ambient=[0.01, 0.02, 0.03],
    )
    np.testing.assert_allclose(
        color,
        np.array([4.0, 3.0, 2.0]) * np.array([0.35, 0.70, 1.05])
        + np.array([0.01, 0.02, 0.03]),
        atol=1e-12,
    )
    back_facing = shading.blinn_phong(
        normal=[0.0, 0.0, 1.0],
        light_direction=[0.0, 0.0, -1.0],
        view_direction=[0.0, 0.0, 1.0],
        light_radiance=[10.0, 10.0, 10.0],
        diffuse=[1.0, 1.0, 1.0],
        specular=[1.0, 1.0, 1.0],
        shininess=8.0,
        ambient=[0.03, 0.02, 0.01],
    )
    np.testing.assert_allclose(back_facing, [0.03, 0.02, 0.01], atol=0.0)
    assert np.isfinite(color).all() and np.all(color >= 0.0)

    shader = COURSE / "hw0" / "webgl" / "src" / "shaders" / "phongShader" / "fragment.glsl"
    material = COURSE / "hw0" / "webgl" / "src" / "materials" / "PhongMaterial.js"
    assert shader.is_file() and material.is_file()
    source = shader.read_text(encoding="utf-8")
    for token in ("normalize", "dot", "uKd", "uKs", "pow", "uLightIntensity"):
        assert token in source
    assert "TODO" not in source and "YOUR CODE" not in source


def test_hw1_shadow_map_pcf_and_pcss_have_correct_visibility_and_penumbra() -> None:
    shading = _module("shading")
    depth = np.full((65, 65), 0.78, dtype=float)
    depth[:, :32] = 0.35
    assert shading.shadow_visibility(depth, (0.25, 0.5), 0.6, bias=1e-4) == 0.0
    assert shading.shadow_visibility(depth, (0.75, 0.5), 0.6, bias=1e-4) == 1.0

    hard = np.array(
        [shading.shadow_visibility(depth, (x, 0.5), 0.6, 1e-4) for x in np.linspace(0.35, 0.65, 61)]
    )
    pcf = np.array(
        [shading.pcf_visibility(depth, (x, 0.5), 0.6, radius=5, bias=1e-4) for x in np.linspace(0.35, 0.65, 61)]
    )
    assert np.all((pcf >= 0.0) & (pcf <= 1.0))
    assert np.count_nonzero((pcf > 0.05) & (pcf < 0.95)) > np.count_nonzero(
        (hard > 0.05) & (hard < 0.95)
    )

    near = np.array(
        [
            shading.pcss_visibility(
                depth, (x, 0.5), receiver_depth=0.45, light_radius=0.08, bias=1e-4
            )
            for x in np.linspace(0.35, 0.65, 61)
        ]
    )
    far = np.array(
        [
            shading.pcss_visibility(
                depth, (x, 0.5), receiver_depth=0.72, light_radius=0.08, bias=1e-4
            )
            for x in np.linspace(0.35, 0.65, 61)
        ]
    )
    near_transition = np.count_nonzero((near > 0.05) & (near < 0.95))
    far_transition = np.count_nonzero((far > 0.05) & (far < 0.95))
    assert far_transition > near_transition >= 1

    shader = COURSE / "hw1" / "webgl" / "src" / "shaders" / "phongShader" / "phongFragment.glsl"
    material = COURSE / "hw1" / "webgl" / "src" / "materials" / "ShadowMaterial.js"
    assert shader.is_file() and material.is_file()
    source = shader.read_text(encoding="utf-8")
    for token in ("useShadowMap", "PCF", "findBlocker", "PCSS", "shadowCoord"):
        assert token in source
    assert "TODO" not in source and "YOUR CODE" not in source


def test_hw2_prt_projection_transport_modes_and_sh_rotation() -> None:
    prt = _module("prt")
    directions = _fibonacci_sphere(20_000)
    radiance = np.tile([2.0, 3.0, 4.0], (len(directions), 1))
    coefficients = np.asarray(prt.project_environment(directions, radiance, order=2))
    assert coefficients.shape == (3, 9)
    np.testing.assert_allclose(
        coefficients[:, 0], np.array([2.0, 3.0, 4.0]) * math.sqrt(4.0 * math.pi), rtol=2e-4
    )
    assert np.max(np.abs(coefficients[:, 1:])) < 2e-3

    normal = np.array([0.0, 0.0, 1.0])
    unshadowed = np.asarray(prt.precompute_transport(normal, directions, mode="unshadowed"))
    visibility = directions[:, 0] > 0.0
    shadowed = np.asarray(
        prt.precompute_transport(normal, directions, mode="shadowed", visibility=visibility)
    )
    interreflection = np.asarray(
        prt.precompute_transport(
            normal,
            directions,
            mode="interreflection",
            visibility=visibility,
            bounced_radiance=np.maximum(0.0, directions[:, 2]) * (~visibility),
        )
    )
    assert unshadowed.shape == shadowed.shape == interreflection.shape == (9,)
    assert np.linalg.norm(shadowed) < np.linalg.norm(unshadowed)
    assert np.linalg.norm(interreflection) > np.linalg.norm(shadowed)
    assert np.isfinite(interreflection).all()

    angle = 0.73
    rotation = np.array(
        [
            [math.cos(angle), -math.sin(angle), 0.0],
            [math.sin(angle), math.cos(angle), 0.0],
            [0.0, 0.0, 1.0],
        ]
    )
    probe_coefficients = np.array([0.8, -0.2, 0.3, 0.4, 0.1, -0.05, 0.2, 0.07, -0.1])
    rotated = np.asarray(prt.rotate_sh(probe_coefficients, rotation, order=2))
    probes = _fibonacci_sphere(257)
    expected = prt.evaluate_sh(probe_coefficients, probes @ rotation, order=2)
    actual = prt.evaluate_sh(rotated, probes, order=2)
    np.testing.assert_allclose(actual, expected, rtol=2e-4, atol=2e-4)

    cpp = COURSE / "hw2" / "prt-precompute" / "src" / "prt.cpp"
    viewer = COURSE / "hw2" / "viewer" / "src" / "shaders" / "prtVertex.glsl"
    assert cpp.is_file() and viewer.is_file()
    source = cpp.read_text(encoding="utf-8") + viewer.read_text(encoding="utf-8")
    for token in ("PrecomputeCubemapSH", "m_LightCoeffs", "m_TransportSHCoeffs", "aPrecomputeLT"):
        assert token in source
    assert "TODO" not in source and "YOUR CODE" not in source


def test_hw3_ssr_ray_march_direct_and_indirect_estimators() -> None:
    ssr = _module("ssr")
    depth = np.ones((96, 96), dtype=float)
    depth[:, 48:] = 0.50
    hit = ssr.ray_march(
        depth,
        origin=(0.15, 0.5, 0.20),
        direction=(0.70, 0.0, 0.55),
        step_size=0.01,
        max_steps=160,
        thickness=0.025,
    )
    assert hit["hit"] is True
    assert 0.47 <= hit["uv"][0] <= 0.56
    assert abs(hit["ray_depth"] - 0.50) <= 0.03
    miss = ssr.ray_march(
        depth,
        origin=(0.15, 0.5, 0.20),
        direction=(-0.70, 0.0, 0.55),
        step_size=0.01,
        max_steps=160,
        thickness=0.025,
    )
    assert miss["hit"] is False

    direct = ssr.eval_directional_light(
        normal=[0.0, 1.0, 0.0],
        albedo=[0.6, 0.3, 0.15],
        light_direction=[0.0, 1.0, 0.0],
        radiance=[5.0, 4.0, 3.0],
        visibility=0.25,
    )
    np.testing.assert_allclose(
        direct,
        np.array([0.6, 0.3, 0.15]) * np.array([5.0, 4.0, 3.0]) * 0.25 / math.pi,
        atol=1e-12,
    )
    directions = _fibonacci_sphere(4096)
    directions = directions[directions[:, 2] > 0.0]
    incoming = np.tile([1.5, 0.75, 0.25], (len(directions), 1))
    estimate = ssr.estimate_indirect_diffuse(
        albedo=np.array([0.8, 0.6, 0.4]),
        normal=np.array([0.0, 0.0, 1.0]),
        directions=directions,
        incoming_radiance=incoming,
        pdf=np.full(len(directions), 1.0 / (2.0 * math.pi)),
        hit_mask=np.ones(len(directions), dtype=bool),
    )
    np.testing.assert_allclose(estimate, np.array([1.2, 0.45, 0.1]), rtol=3e-3)

    shader = COURSE / "hw3" / "webgl" / "src" / "shaders" / "ssrShader" / "ssrFragment.glsl"
    assert shader.is_file()
    source = shader.read_text(encoding="utf-8")
    for token in ("EvalDiffuse", "EvalDirectionalLight", "RayMarch", "SAMPLE_NUM"):
        assert token in source
    assert "TODO" not in source and "YOUR CODE" not in source


def test_hw4_kulla_conty_is_reciprocal_and_repairs_white_furnace_energy() -> None:
    brdf = _module("kulla_conty")
    wi = np.array([0.45, -0.1, math.sqrt(1.0 - 0.45**2 - 0.1**2)])
    wo = np.array([-0.2, 0.35, math.sqrt(1.0 - 0.2**2 - 0.35**2)])
    single = brdf.ggx_brdf(wi, wo, roughness=0.72, f0=1.0)
    reverse = brdf.ggx_brdf(wo, wi, roughness=0.72, f0=1.0)
    assert np.isfinite(single) and single >= 0.0
    assert math.isclose(single, reverse, rel_tol=1e-12, abs_tol=1e-12)

    compensated = brdf.kulla_conty_brdf(wi, wo, roughness=0.72, f0=1.0)
    compensated_reverse = brdf.kulla_conty_brdf(wo, wi, roughness=0.72, f0=1.0)
    assert compensated >= single
    assert math.isclose(compensated, compensated_reverse, rel_tol=1e-12, abs_tol=1e-12)

    first = brdf.directional_albedo(mu=0.37, roughness=0.72, sample_count=16_384, seed=202)
    second = brdf.directional_albedo(mu=0.37, roughness=0.72, sample_count=16_384, seed=202)
    assert first == second and 0.0 < first < 1.0
    average = brdf.average_albedo(roughness=0.72, sample_count=16_384, seed=203)
    assert 0.0 < average < 1.0

    furnace_single = brdf.white_furnace_response(
        mu=0.35, roughness=0.82, f0=1.0, compensated=False, sample_count=32_768, seed=204
    )
    furnace_compensated = brdf.white_furnace_response(
        mu=0.35, roughness=0.82, f0=1.0, compensated=True, sample_count=32_768, seed=204
    )
    assert furnace_single < 0.85
    assert abs(1.0 - furnace_compensated) < 0.08
    assert abs(1.0 - furnace_compensated) < 0.35 * abs(1.0 - furnace_single)

    roots = [COURSE / "hw4" / "kulla-conty" / "lut-gen", COURSE / "hw4" / "kulla-conty" / "src" / "shaders"]
    assert all(root.is_dir() for root in roots)
    critical = [
        roots[0] / "Emu_MC.cpp",
        roots[0] / "Eavg_MC.cpp",
        roots[1] / "pbrShader" / "PBRFragment.glsl",
        roots[1] / "KullaContyShader" / "KullaContyFragment.glsl",
    ]
    assert all(path.is_file() for path in critical)
    source = "\n".join(path.read_text(encoding="utf-8") for path in critical)
    assert "TODO" not in source and "YOUR CODE" not in source


def test_hw5_joint_bilateral_reprojection_temporal_and_atrous_reduce_error() -> None:
    denoiser = _module("denoiser")
    size = 64
    clean = np.zeros((size, size, 3), dtype=float)
    clean[:, : size // 2] = [0.15, 0.25, 0.45]
    clean[:, size // 2 :] = [0.85, 0.65, 0.25]
    rng = np.random.default_rng(202)
    noisy = clean + rng.normal(0.0, 0.16, clean.shape)
    normals = np.zeros_like(clean)
    normals[..., 2] = 1.0
    depth = np.ones((size, size), dtype=float)
    depth[:, size // 2 :] = 2.0
    filtered = denoiser.joint_bilateral(
        noisy,
        normals,
        depth,
        clean,
        radius=3,
        sigma_spatial=2.0,
        sigma_color=0.35,
        sigma_normal=0.2,
        sigma_depth=0.12,
    )
    noisy_mse = float(np.mean((noisy - clean) ** 2))
    filtered_mse = float(np.mean((filtered - clean) ** 2))
    assert filtered_mse < 0.45 * noisy_mse
    edge_contrast = filtered[:, size // 2 + 3].mean() - filtered[:, size // 2 - 4].mean()
    assert edge_contrast > 0.30

    history = np.zeros((12, 14, 3), dtype=float)
    history[3:8, 2:7] = [0.8, 0.4, 0.2]
    motion = np.zeros((12, 14, 2), dtype=float)
    motion[..., 0] = -2.0
    previous_id = np.zeros((12, 14), dtype=int)
    previous_id[3:8, 2:7] = 7
    current_id = np.zeros((12, 14), dtype=int)
    current_id[3:8, 4:9] = 7
    reprojected, valid = denoiser.reproject_history(
        history, motion, previous_id=previous_id, current_id=current_id
    )
    expected_history = np.broadcast_to([0.8, 0.4, 0.2], (5, 5, 3))
    np.testing.assert_allclose(reprojected[3:8, 4:9], expected_history, atol=0.0)
    assert type(reprojected) is np.ndarray
    assert reprojected[3:8, 4:9].shape == (5, 5, 3)
    assert reprojected[0:2, 0:2].shape == (2, 2, 3)
    assert valid[3:8, 4:9].all() and not valid[:, :2].any()

    temporal = denoiser.temporal_accumulate(
        current=noisy,
        history=filtered,
        valid=np.ones((size, size), dtype=bool),
        history_length=np.full((size, size), 7, dtype=int),
        alpha_min=0.05,
        max_history=32,
    )
    assert np.mean((temporal - clean) ** 2) < filtered_mse
    invalid = np.zeros((size, size), dtype=bool)
    reset = denoiser.temporal_accumulate(noisy, filtered, invalid, np.zeros_like(invalid, dtype=int))
    np.testing.assert_allclose(reset, noisy, atol=0.0)
    atrous = denoiser.atrous_filter(noisy, normals, depth, clean, iterations=3)
    assert np.mean((atrous - clean) ** 2) < 0.55 * noisy_mse

    cpp = COURSE / "hw5" / "denoiser" / "src" / "denoiser.cpp"
    assert cpp.is_file()
    source = cpp.read_text(encoding="utf-8")
    for token in ("Filter", "Reprojection", "TemporalAccumulation", "ProcessFrame"):
        assert token in source
    assert "TODO" not in source and "YOUR CODE" not in source


def test_original_trees_teaching_notes_and_javascript_are_mechanically_complete() -> None:
    required = {
        "hw0": COURSE / "hw0" / "webgl" / "index.html",
        "hw1": COURSE / "hw1" / "webgl" / "index.html",
        "hw2": COURSE / "hw2" / "viewer" / "index.html",
        "hw3": COURSE / "hw3" / "webgl" / "index.html",
        "hw4": COURSE / "hw4" / "kulla-conty" / "index.html",
        "hw5": COURSE / "hw5" / "denoiser" / "CMakeLists.txt",
    }
    for homework, entry in required.items():
        assert entry.is_file(), f"missing copied original entry point for {homework}: {entry}"
        readme = COURSE / homework / "README.md"
        assert readme.is_file()
        text = readme.read_text(encoding="utf-8")
        for heading in ("Algorithm", "Run", "Verification", "Limitations"):
            assert heading in text

    node = shutil.which("node")
    if node:
        javascript = sorted(
            path
            for homework in ("hw0", "hw1", "hw2", "hw3", "hw4")
            for path in (COURSE / homework).rglob("*.js")
            if "/lib/" not in path.as_posix()
        )
        assert javascript
        for path in javascript:
            completed = subprocess.run(
                [node, "--check", str(path)],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
                timeout=20,
            )
            assert completed.returncode == 0, f"{path}:\n{completed.stdout}"


def test_result_generator_is_deterministic_nontrivial_and_refuses_occupied_output(tmp_path: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    first = tmp_path / "first"
    second = tmp_path / "second"
    for output in (first, second):
        completed = subprocess.run(
            [sys.executable, "-m", "games202.generate", "--output", str(output)],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=240,
        )
        assert completed.returncode == 0, completed.stdout
    expected = {f"hw{index}.png" for index in range(6)} | {"metrics.json"}
    assert {path.name for path in first.iterdir()} == expected
    assert _tree_digest(first) == _tree_digest(second)
    metrics = json.loads((first / "metrics.json").read_text(encoding="utf-8"))
    assert set(metrics) == {f"hw{index}" for index in range(6)}
    for index in range(6):
        image = Image.open(first / f"hw{index}.png")
        image.verify()
        image = Image.open(first / f"hw{index}.png").convert("RGB")
        pixels = np.asarray(image)
        assert image.width >= 192 and image.height >= 128
        assert float(np.std(pixels)) > 10.0
        assert (first / f"hw{index}.png").stat().st_size > 8_000

    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "keep.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    refused = subprocess.run(
        [sys.executable, "-m", "games202.generate", "--output", str(occupied)],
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

    assert RESULTS.is_dir()
    assert {path.name for path in RESULTS.iterdir()} == expected
    assert _tree_digest(RESULTS) == _tree_digest(first)
