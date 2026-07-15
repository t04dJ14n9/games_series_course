"""Regression tests for HW5's optimized-SPIR-V cost evidence."""

from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path
import shutil
import sys

import pytest


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games106"
ORACLES = COURSE / "headless-oracles"
SHADER_ROOT = COURSE / "vulkan" / "data" / "homework" / "shaders" / "glsl" / "homework5"
VARIANTS = ("full", "fast10", "fast20")
YOKOHAMA_HASH = "8c23de1d1e62a4b1a5678a4153c52f50d3fd0bf5fa0da6efd7571f72e2fb7747"


def _shader_module():
    sys.path.insert(0, str(ORACLES))
    try:
        sys.modules.pop("games106.shader_simplification", None)
        return importlib.import_module("games106.shader_simplification")
    finally:
        sys.path.pop(0)


@pytest.fixture(scope="module", autouse=True)
def _require_spirv_tools() -> None:
    missing = [
        executable
        for executable in ("glslangValidator", "spirv-opt", "spirv-dis")
        if shutil.which(executable) is None
    ]
    assert not missing, f"HW5 cost evidence requires SPIR-V tools: {', '.join(missing)}"


def test_cost_reports_are_derived_from_each_real_optimized_shader() -> None:
    shaders = _shader_module()
    reports = {
        variant: shaders.shader_cost_report(SHADER_ROOT / f"pbrtexture_{variant}.frag")
        for variant in VARIANTS
    }

    for variant, report in reports.items():
        source = SHADER_ROOT / f"pbrtexture_{variant}.frag"
        assert report["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
        assert len(report["optimized_spirv_sha256"]) == 64
        assert report["weighted_cost"] == sum(report["category_costs"].values())
        assert report["weighted_cost"] > 0
        assert report["opcode_counts"]["OpImageSampleImplicitLod"] > 0
        assert report["category_costs"]["texture"] > 0
        assert report["category_costs"]["division"] > 0

    assert len({report["optimized_spirv_sha256"] for report in reports.values()}) == 3
    costs = shaders.operation_counts(shader_root=SHADER_ROOT)
    assert costs == {variant: reports[variant]["weighted_cost"] for variant in VARIANTS}
    assert costs["fast10"] <= 0.90 * costs["full"]
    assert costs["fast20"] <= 0.80 * costs["full"]


def test_cost_model_rejects_disconnected_hard_coded_budgets(tmp_path: Path) -> None:
    shaders = _shader_module()
    source = SHADER_ROOT / "pbrtexture_fast20.frag"
    baseline = shaders.shader_cost_report(source)
    mutated = tmp_path / source.name
    text = source.read_text(encoding="utf-8")
    needle = "outColor = vec4(color, 1.0);"
    assert needle in text
    mutated.write_text(
        text.replace(
            needle,
            "color += vec3(dot(inNormal, inNormal) * 0.000001);\n\toutColor = vec4(color, 1.0);",
            1,
        ),
        encoding="utf-8",
    )
    changed = shaders.shader_cost_report(mutated)

    assert changed["source_sha256"] != baseline["source_sha256"]
    assert changed["optimized_spirv_sha256"] != baseline["optimized_spirv_sha256"]
    assert changed["weighted_cost"] > baseline["weighted_cost"]
    assert changed["opcode_counts"] != baseline["opcode_counts"]


def test_analytic_stage_model_is_linked_to_checked_glsl(tmp_path: Path) -> None:
    shaders = _shader_module()
    metrics = shaders.shader_quality_metrics(shader_root=SHADER_ROOT)
    assert metrics["quality_model"] == "checked_glsl_analytic_stage_cpu_v2"
    assert metrics["sample_count"] == 4096
    assert set(metrics["stage_relative_rmse"]) == set(VARIANTS)
    assert metrics["stage_relative_rmse"]["full"] == {
        "normal": 0.0,
        "prefiltered_reflection": 0.0,
        "direct_lighting": 0.0,
        "linear_rgb": 0.0,
        "final_rgb": 0.0,
    }
    assert metrics["stage_relative_rmse"]["fast10"]["final_rgb"] < 0.06
    assert metrics["stage_relative_rmse"]["fast20"]["final_rgb"] < 0.12
    for variant in VARIANTS:
        source = SHADER_ROOT / f"pbrtexture_{variant}.frag"
        contract = shaders.shader_contract(source)
        assert contract["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
        assert metrics["source_sha256"][variant] == contract["source_sha256"]
        for field in ("visibility", "fresnel_power", "prefilter", "tonemap", "gamma", "normal_frame"):
            assert field in contract

    framework = (COURSE / "vulkan" / "homework" / "homework5" / "homework5.cpp").read_text(
        encoding="utf-8"
    )
    assert "textures.prefilteredCube.sampler" in framework
    assert "samplerCI.mipmapMode = VK_SAMPLER_MIPMAP_MODE_LINEAR;" in framework

    source = SHADER_ROOT / "pbrtexture_full.frag"
    invalid = tmp_path / source.name
    invalid.write_text(
        source.read_text(encoding="utf-8").replace(
            "tonemap=uncharted2", "tonemap=reinhard", 1
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="tonemap"):
        shaders.shader_contract(invalid)


def test_checked_evidence_records_real_shader_inputs_and_cost_breakdowns() -> None:
    shaders = _shader_module()
    metrics = json.loads((COURSE / "results" / "metrics.json").read_text(encoding="utf-8"))
    hw4 = metrics["hw4"]
    assert hw4["synthetic_corpus"]["rgb_psnr_db"] == 38.306207
    assert hw4["yokohama_cubemap"]["aggregate_rgb_psnr_db"] == 25.22366
    assert hw4["yokohama_cubemap"]["ktx_file_size_ratio"] == 0.250031
    assert hw4["yokohama_cubemap"]["compressed_sha256"] == YOKOHAMA_HASH

    evidence = metrics["hw5"]
    assert evidence["cost_model"] == "optimized_spirv_scalar_equivalent_v1"
    reports = {
        variant: shaders.shader_cost_report(SHADER_ROOT / f"pbrtexture_{variant}.frag")
        for variant in VARIANTS
    }
    for variant, report in reports.items():
        assert evidence["cost_breakdown"][variant] == report["category_costs"]
        assert evidence["source_sha256"][variant] == report["source_sha256"]
        assert evidence["optimized_spirv_sha256"][variant] == report["optimized_spirv_sha256"]
        assert evidence["opcode_counts"][variant] == report["opcode_counts"]
        assert evidence[f"{variant}_operations"] == report["weighted_cost"]
    assert evidence["fast10_cost_reduction"] >= 0.10
    assert evidence["fast20_cost_reduction"] >= 0.20
    quality = shaders.shader_quality_metrics(shader_root=SHADER_ROOT)
    captured = json.loads(
        (COURSE / "original-smoke" / "hw5-frame-metrics.json").read_text(
            encoding="utf-8"
        )
    )
    assert evidence["quality_model"] == "moltenvk_captured_frame_v1"
    assert evidence["captured_frame_quality"] == captured
    assert evidence["fast10_relative_rmse"] == captured["relative_rmse"]["fast10"]
    assert evidence["fast20_relative_rmse"] == captured["relative_rmse"]["fast20"]
    assert evidence["analytic_quality_model"] == quality["quality_model"]
    assert evidence["analytic_quality_source_sha256"] == quality["source_sha256"]
    assert evidence["analytic_stage_relative_rmse"] == quality["stage_relative_rmse"]


def test_hw4_and_hw5_docs_state_the_two_quality_corpora_and_static_cost_caveat() -> None:
    report = (ROOT / ".superpowers" / "sdd" / "task-12-report.md").read_text(encoding="utf-8")
    hw4 = (COURSE / "vulkan" / "hw4" / "README.md").read_text(encoding="utf-8")
    for document in (hw4, report):
        assert "38.306207" in document and "synthetic" in document.lower()
        assert "25.22366" in document and "Yokohama" in document
        assert "25.0031%" in document
        assert YOKOHAMA_HASH in document

    hw5 = (COURSE / "vulkan" / "hw5" / "README.md").read_text(encoding="utf-8")
    for document in (hw5, report):
        normalized = " ".join(document.split())
        for token in ("glslangValidator", "spirv-opt -O", "spirv-dis", "868 / 781 / 687"):
            assert token in document
        assert "183.135 / 193.661 / 178.698" in document
        assert "not fragment-bound" in normalized
        assert "frame-rate" in document
        assert "0.01982122" in document
        assert "0.06317374" in document
        assert "all-pixel RGB" in document
        assert "supplemental" in document.lower()
