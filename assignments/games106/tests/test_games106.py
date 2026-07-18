"""Fixed portable and source-integration tests for the six public GAMES106 tasks."""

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
COURSE = ROOT / "assignments" / "games106"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"
RAW_VULKAN = ROOT / "raw" / "games-courses" / "assets" / "games106" / "repositories" / "games106"
PUBLISHED_VULKAN = COURSE / "vulkan"


def _module(name: str):
    assert ORACLES.is_dir(), f"missing headless oracle package: {ORACLES}"
    sys.path.insert(0, str(ORACLES))
    try:
        sys.modules.pop(f"games106.{name}", None)
        return importlib.import_module(f"games106.{name}")
    finally:
        sys.path.pop(0)


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def _psnr(reference: np.ndarray, candidate: np.ndarray) -> float:
    mse = float(np.mean((reference.astype(float) - candidate.astype(float)) ** 2))
    return math.inf if mse == 0.0 else 20.0 * math.log10(255.0 / math.sqrt(mse))


def test_hw0_triangle_raster_oracle_and_vulkan_source_are_complete() -> None:
    graphics = _module("graphics")
    vertices = np.array([[-0.75, -0.65], [0.75, -0.65], [0.0, 0.75]], dtype=float)
    colors = np.eye(3, dtype=float)
    image, coverage = graphics.rasterize_triangle(vertices, colors, width=160, height=120)
    assert image.shape == (120, 160, 3) and coverage.shape == (120, 160)
    assert np.isfinite(image).all() and np.all((image >= 0.0) & (image <= 1.0))
    assert 0.25 < float(np.mean(coverage)) < 0.45
    center = image[60, 80]
    assert np.all(center > 0.15) and math.isclose(float(center.sum()), 1.0, abs_tol=0.03)
    assert np.all(image[~coverage] == 0.0)

    source = COURSE / "vulkan" / "homework" / "homework0" / "homework0.cpp"
    assert source.is_file()
    text = source.read_text(encoding="utf-8")
    for token in (
        "vkCreateInstance",
        "vkCreateGraphicsPipelines",
        "vkCmdDraw",
        "VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST",
    ):
        assert token in text
    assert "TODO" not in text and "YOUR CODE" not in text


def test_hw1_real_buster_animation_interpolation_pbr_and_normal_mapping() -> None:
    gltf = _module("gltf")
    raw_asset = RAW_VULKAN / "data" / "buster_drone" / "busterDrone.gltf"
    asset = (
        raw_asset
        if raw_asset.is_file()
        else PUBLISHED_VULKAN / "data" / "buster_drone" / "busterDrone.gltf"
    )
    document = json.loads(asset.read_text(encoding="utf-8"))
    assert len(document.get("animations", [])) == 1
    assert len(document["animations"][0]["channels"]) == 99
    assert any("normalTexture" in material for material in document["materials"])

    loaded = gltf.load_asset(asset)
    assert loaded["animation_count"] == 1 and loaded["node_count"] == 51
    start = gltf.sample_animation(loaded, animation=0, time=0.0)
    middle = gltf.sample_animation(loaded, animation=0, time=0.5 * loaded["duration"])
    wrapped = gltf.sample_animation(loaded, animation=0, time=loaded["duration"])
    for pose in (start, middle, wrapped):
        assert pose["translations"].shape == (51, 3)
        assert pose["rotations"].shape == (51, 4)
        assert pose["scales"].shape == (51, 3)
        assert np.isfinite(pose["translations"]).all()
        np.testing.assert_allclose(np.linalg.norm(pose["rotations"], axis=1), 1.0, atol=2e-6)
    assert np.linalg.norm(middle["translations"] - start["translations"]) > 1e-3
    np.testing.assert_allclose(wrapped["translations"], start["translations"], atol=2e-5)

    normal = gltf.tangent_space_normal(
        geometric_normal=[0.0, 0.0, 1.0],
        tangent=[1.0, 0.0, 0.0, 1.0],
        sampled_normal=[0.75, 0.5, 1.0],
    )
    assert np.isfinite(normal).all() and math.isclose(np.linalg.norm(normal), 1.0, abs_tol=1e-12)
    assert normal[0] > 0.2 and normal[2] > 0.8
    pbr = gltf.metallic_roughness_pbr(
        normal=normal,
        view=[0.0, 0.0, 1.0],
        light=[0.0, 0.0, 1.0],
        base_color=[0.8, 0.3, 0.1],
        metallic=0.65,
        roughness=0.4,
        radiance=[3.0, 3.0, 3.0],
    )
    assert pbr.shape == (3,) and np.isfinite(pbr).all() and np.all(pbr >= 0.0)

    source = COURSE / "vulkan" / "homework" / "homework1" / "homework1.cpp"
    shader_root = COURSE / "vulkan" / "data" / "homework" / "shaders" / "glsl" / "homework1"
    vertex_shader = shader_root / "mesh.vert"
    fragment_shader = shader_root / "mesh.frag"
    assert source.is_file() and vertex_shader.is_file() and fragment_shader.is_file()
    text = source.read_text(encoding="utf-8") + vertex_shader.read_text(encoding="utf-8") + fragment_shader.read_text(encoding="utf-8")
    for token in ("animations", "samplers", "normalTexture", "metallic", "roughness"):
        assert token in text
    assert "TODO" not in text and "YOUR CODE" not in text


def test_hw2_content_motion_adaptive_rate_map_is_deterministic_and_conservative() -> None:
    rate = _module("rate_map")
    height, width = 96, 128
    luminance = np.full((height, width), 0.5, dtype=float)
    luminance[:, 48:80] = (np.indices((height, 32)).sum(axis=0) % 2).astype(float)
    motion = np.zeros((height, width, 2), dtype=float)
    motion[24:72, 88:120, 0] = 9.0
    first = rate.adaptive_rate_map(
        luminance, motion, tile_size=8, content_thresholds=(0.03, 0.12), motion_thresholds=(1.0, 5.0)
    )
    second = rate.adaptive_rate_map(
        luminance, motion, tile_size=8, content_thresholds=(0.03, 0.12), motion_thresholds=(1.0, 5.0)
    )
    assert np.array_equal(first, second)
    assert first.shape == (height // 8, width // 8)
    assert set(np.unique(first)).issubset({1, 2, 4})
    assert np.all(first[:, 6:10] == 1), "high-frequency content must retain 1x1 shading"
    assert np.all(first[3:9, 11:15] == 1), "fast motion must retain 1x1 shading"
    assert np.mean(first[:, :4]) >= 3.5, "smooth static tiles should use coarse shading"

    previous = np.full_like(first, 1)
    held = rate.adaptive_rate_map(
        np.full_like(luminance, 0.5),
        np.zeros_like(motion),
        tile_size=8,
        previous=previous,
        hysteresis_frames=2,
    )
    assert np.all(held <= 2), "hysteresis must not jump straight from 1x1 to 4x4"

    source = COURSE / "vulkan" / "homework" / "homework2" / "homework2.cpp"
    assert source.is_file()
    text = source.read_text(encoding="utf-8")
    for token in (
        "VK_NV_shading_rate_image",
        "content",
        "motion",
        "shadingRateImage",
        "vkCmdBindShadingRateImageNV",
    ):
        assert token in text
    assert "TODO" not in text and "YOUR CODE" not in text


def _seamed_grid(rows: int = 9, columns: int = 10):
    vertices, normals, uv = [], [], []
    index = {}
    for row in range(rows):
        for column in range(columns):
            x = column / (columns - 1)
            y = row / (rows - 1)
            z = 0.18 * math.sin(math.pi * x) * math.sin(math.pi * y)
            dzdx = 0.18 * math.pi * math.cos(math.pi * x) * math.sin(math.pi * y)
            dzdy = 0.18 * math.pi * math.sin(math.pi * x) * math.cos(math.pi * y)
            normal = np.array([-dzdx, -dzdy, 1.0])
            normal /= np.linalg.norm(normal)
            index[(row, column)] = len(vertices)
            vertices.append((x, y, z))
            normals.append(normal)
            uv.append((x, y))
    faces = []
    for row in range(rows - 1):
        for column in range(columns - 1):
            a, b = index[row, column], index[row, column + 1]
            c, d = index[row + 1, column], index[row + 1, column + 1]
            faces.extend(((a, b, d), (a, d, c)))
    return tuple(np.asarray(value) for value in (vertices, faces, normals, uv))


def test_hw3_attribute_aware_qem_hits_target_and_preserves_topology_normals_uv() -> None:
    qem = _module("qem")
    vertices, faces, normals, uv = _seamed_grid()
    target = 48
    results = {}
    for mode in ("position", "position_normal", "position_normal_uv"):
        result = qem.simplify(
            vertices,
            faces,
            normals=normals,
            uv=uv,
            target_faces=target,
            mode=mode,
        )
        out_vertices = np.asarray(result["vertices"])
        out_faces = np.asarray(result["faces"])
        out_normals = np.asarray(result["normals"])
        out_uv = np.asarray(result["uv"])
        assert target - 2 <= len(out_faces) <= target + 2
        assert out_faces.ndim == 2 and out_faces.shape[1] == 3
        assert out_faces.min() >= 0 and out_faces.max() < len(out_vertices)
        assert len({tuple(sorted(face)) for face in out_faces}) == len(out_faces)
        triangles = out_vertices[out_faces]
        area = np.linalg.norm(np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1)
        assert np.min(area) > 1e-10
        assert np.isfinite(out_vertices).all() and np.isfinite(out_normals).all() and np.isfinite(out_uv).all()
        np.testing.assert_allclose(np.linalg.norm(out_normals, axis=1), 1.0, atol=2e-5)
        assert np.all((out_uv >= -1e-6) & (out_uv <= 1.0 + 1e-6))
        results[mode] = result
    assert results["position_normal"]["normal_rms"] <= results["position"]["normal_rms"] + 1e-12
    assert results["position_normal_uv"]["normal_rms"] <= results["position"]["normal_rms"] + 1e-12
    assert results["position_normal_uv"]["uv_rms"] <= 0.65 * results["position"]["uv_rms"]
    assert results["position_normal_uv"]["boundary_preserved"] is True

    source_root = COURSE / "mesh-simplification" / "hw3"
    critical = [source_root / "include" / "QEMUHEMesh.h", source_root / "src" / "mesh_reduction.cpp"]
    assert all(path.is_file() for path in critical)
    text = "\n".join(path.read_text(encoding="utf-8") for path in critical)
    for token in ("PositionNormal", "PositionNormalUV", "DoSimplification", "quadric"):
        assert token in text
    assert "TODO" not in text and "YOUR CODE" not in text


def test_hw4_block_texture_compression_reduces_size_with_bounded_error() -> None:
    compression = _module("compression")
    yy, xx = np.mgrid[:96, :128]
    image = np.empty((96, 128, 4), dtype=np.uint8)
    image[..., 0] = np.rint(255.0 * xx / 127.0).astype(np.uint8)
    image[..., 1] = np.rint(255.0 * yy / 95.0).astype(np.uint8)
    image[..., 2] = np.rint(127.0 + 80.0 * np.sin(xx / 17.0)).astype(np.uint8)
    image[..., 3] = 255
    encoded = compression.compress_rgba(image, format="astc_4x4")
    decoded = np.asarray(compression.decompress_rgba(encoded))
    assert encoded["format"] == "VK_FORMAT_ASTC_4x4_UNORM_BLOCK"
    assert decoded.shape == image.shape and decoded.dtype == np.uint8
    assert len(encoded["blocks"]) <= image.nbytes // 4
    assert _psnr(image[..., :3], decoded[..., :3]) > 28.0
    assert np.all(decoded[..., 3] == 255)
    ktx = compression.write_ktx2(encoded)
    assert ktx[:12] == b"\xabKTX 20\xbb\r\n\x1a\n" and len(ktx) < image.nbytes

    source = COURSE / "vulkan" / "homework" / "homework4" / "homework4.cpp"
    assert source.is_file()
    text = source.read_text(encoding="utf-8")
    for token in ("VK_FORMAT_ASTC_4x4_UNORM_BLOCK", "loadCubemap", "compressed"):
        assert token in text
    assert "TODO" not in text and "YOUR CODE" not in text


def test_hw5_two_shader_simplifications_meet_quality_and_operation_targets() -> None:
    shaders = _module("shader_simplification")
    rng = np.random.default_rng(106)
    samples = {
        "normal": rng.normal(size=(4096, 3)),
        "view": rng.normal(size=(4096, 3)),
        "light": rng.normal(size=(4096, 3)),
        "base_color": rng.uniform(0.05, 1.0, size=(4096, 3)),
        "metallic": rng.uniform(0.0, 1.0, size=4096),
        "roughness": rng.uniform(0.15, 1.0, size=4096),
    }
    for key in ("normal", "view", "light"):
        samples[key] /= np.linalg.norm(samples[key], axis=1, keepdims=True)
    full = np.asarray(shaders.shade(samples, variant="full"))
    ten = np.asarray(shaders.shade(samples, variant="fast10"))
    twenty = np.asarray(shaders.shade(samples, variant="fast20"))
    for result in (full, ten, twenty):
        assert result.shape == (4096, 3) and np.isfinite(result).all() and np.all(result >= 0.0)
    direct_rmse10 = float(np.sqrt(np.mean((ten - full) ** 2)))
    direct_rmse20 = float(np.sqrt(np.mean((twenty - full) ** 2)))
    scale = max(1e-9, float(np.sqrt(np.mean(full**2))))
    assert direct_rmse10 / scale < 0.06
    assert direct_rmse20 / scale < 0.12
    operations = shaders.operation_counts()
    assert operations["fast10"] <= 0.90 * operations["full"]
    assert operations["fast20"] <= 0.80 * operations["full"]
    assert operations["fast20"] < operations["fast10"] < operations["full"]

    shader_root = COURSE / "vulkan" / "data" / "homework" / "shaders" / "glsl" / "homework5"
    variants = [
        shader_root / "pbrtexture_full.frag",
        shader_root / "pbrtexture_fast10.frag",
        shader_root / "pbrtexture_fast20.frag",
    ]
    assert all(path.is_file() for path in variants)
    assert len({hashlib.sha256(path.read_bytes()).hexdigest() for path in variants}) == 3
    for path in variants:
        text = path.read_text(encoding="utf-8")
        assert "void main" in text and "TODO" not in text and "YOUR CODE" not in text

def test_vulkan_contract_notes_spirv_and_deterministic_evidence(tmp_path: Path) -> None:
    for homework in range(6):
        readme = COURSE / ("mesh-simplification" if homework == 3 else "vulkan") / f"hw{homework}" / "README.md"
        assert readme.is_file()
        text = readme.read_text(encoding="utf-8")
        for heading in ("Algorithm", "Run", "Verification", "Limitations"):
            assert heading in text
    hw2 = (COURSE / "vulkan" / "hw2" / "README.md").read_text(encoding="utf-8")
    assert "VK_NV_shading_rate_image" in hw2 and "external" in hw2.lower()
    assert "MoltenVK" in (COURSE / "vulkan" / "README.md").read_text(encoding="utf-8")

    shaders = sorted((COURSE / "vulkan" / "data" / "homework" / "shaders" / "glsl").rglob("*.vert"))
    shaders += sorted((COURSE / "vulkan" / "data" / "homework" / "shaders" / "glsl").rglob("*.frag"))
    assert shaders
    validator = shutil.which("glslangValidator")
    if validator:
        for shader in shaders:
            completed = subprocess.run(
                [validator, "-V", str(shader), "-o", os.devnull],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
                timeout=30,
            )
            if "GL_NV_shading_rate_image" in shader.read_text(encoding="utf-8"):
                continue
            assert completed.returncode == 0, f"{shader}:\n{completed.stdout}"

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    first, second = tmp_path / "first", tmp_path / "second"
    for output in (first, second):
        completed = subprocess.run(
            [sys.executable, "-m", "games106.generate", "--output", str(output)],
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=300,
        )
        assert completed.returncode == 0, completed.stdout
    expected = {f"hw{homework}.png" for homework in range(6)} | {"metrics.json"}
    assert {path.name for path in first.iterdir()} == expected
    assert _tree_digest(first) == _tree_digest(second)
    metrics = json.loads((first / "metrics.json").read_text(encoding="utf-8"))
    assert set(metrics) == {f"hw{homework}" for homework in range(6)}
    for homework in range(6):
        path = first / f"hw{homework}.png"
        pixels = np.asarray(Image.open(path).convert("RGB"))
        assert pixels.shape[1] >= 192 and pixels.shape[0] >= 128
        assert np.std(pixels) > 10.0 and path.stat().st_size > 8_000
    occupied = tmp_path / "occupied"
    occupied.mkdir()
    sentinel = occupied / "keep.txt"
    sentinel.write_text("preserve", encoding="utf-8")
    refused = subprocess.run(
        [sys.executable, "-m", "games106.generate", "--output", str(occupied)],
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
