"""Regression gate for the locally available legacy x86_64/Rosetta TopOpt lane."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
import pytest


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "assignments/games201/topopt/verify_original.sh"


def _rosetta_available() -> bool:
    return subprocess.run(
        ["arch", "-x86_64", "/usr/bin/true"],
        capture_output=True,
        check=False,
    ).returncode == 0


@pytest.mark.skipif(not _rosetta_available(), reason="x86_64 execution is unavailable")
def test_original_topopt_builds_runs_fem_and_renders_under_rosetta(tmp_path):
    build = tmp_path / "build"
    evidence = tmp_path / "evidence"
    environment = os.environ.copy()
    environment.update(
        {
            "GAMES201_VERIFY_OUTPUT_DIR": str(build),
            "GAMES201_VERIFY_EVIDENCE_DIR": str(evidence),
            "GAMES201_VERIFY_ITERATIONS": "4",
        }
    )
    completed = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr

    binary = build / "topopt-original-x86_64"
    render = evidence / "topopt-x86_64-render.png"
    runtime = evidence / "topopt-x86_64-runtime.log"
    verification = evidence / "topopt-x86_64-verification.json"
    assert binary.is_file() and os.access(binary, os.X_OK)
    assert "Mach-O 64-bit executable x86_64" in subprocess.run(
        ["file", str(binary)], capture_output=True, text=True, check=True
    ).stdout
    payload = json.loads(verification.read_text(encoding="utf-8"))
    assert payload["status"] == "passed"
    assert payload["target_arch"] == "x86_64"
    assert payload["execution"] == "arch -x86_64"
    assert payload["binary_file_description"] == "Mach-O 64-bit executable x86_64"
    assert "/Users/" not in verification.read_text(encoding="utf-8")
    assert payload["iterations_completed"] == 4
    assert payload["cg_convergence_count"] >= 4
    assert payload["final_objective"] < payload["initial_objective"]
    assert abs(payload["final_volume_fraction"] - 0.4) < 2e-8
    assert payload["render_unique_colors"] >= 8
    assert "CG converged in" in runtime.read_text(encoding="utf-8")

    with Image.open(render) as image:
        image.load()
        pixels = np.asarray(image.convert("RGB"))
    assert pixels.shape[0] >= 128 and pixels.shape[1] >= 128
    assert np.unique(pixels.reshape(-1, 3), axis=0).shape[0] >= 8


def test_original_verifier_declares_both_cross_compile_and_rosetta_execution():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "-arch x86_64" in source
    assert "arch -x86_64" in source


def test_manifest_uses_the_real_hw1_prompt_and_records_local_topopt_pass():
    payload = json.loads((ROOT / "assignments/manifest.json").read_text(encoding="utf-8"))
    artifacts = {item["id"]: item for item in payload["artifacts"]}
    hw1 = artifacts["games201-hw1"]
    assert hw1["source_refs"] == [
        "raw/games-courses/games201-official-course-materials.md"
    ]
    topopt = artifacts["games201-topopt"]
    assert topopt["state"] == "original_verified"
    assert topopt["verification"]["original"]["status"] == "passed"
    assert topopt["verification"]["original"]["command"] == (
        "bash assignments/games201/topopt/verify_original.sh"
    )
