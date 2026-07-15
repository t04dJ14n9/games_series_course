"""Acceptance tests for the GAMES202 HW4 importance-sampled GGX LUT bonus."""

from __future__ import annotations

from pathlib import Path
import subprocess

import numpy as np
from PIL import Image
import pytest


ROOT = Path(__file__).resolve().parents[3]
LUT_SOURCE = ROOT / "assignments/games202/hw4/kulla-conty/lut-gen"


def _run(command: list[str], *, cwd: Path, timeout: int = 240) -> str:
    completed = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=timeout,
    )
    assert completed.returncode == 0, completed.stdout
    return completed.stdout


def _pixels(path: Path) -> np.ndarray:
    image = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) / 255.0
    assert image.shape == (128, 128, 3)
    assert np.isfinite(image).all()
    assert float(image.min()) >= 0.0 and float(image.max()) <= 1.0
    np.testing.assert_array_equal(image[..., 0], image[..., 1])
    np.testing.assert_array_equal(image[..., 1], image[..., 2])
    return image[..., 0]


@pytest.fixture(scope="module")
def lut_runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    root = tmp_path_factory.mktemp("games202-hw4-is")
    build = root / "build"
    _run(
        [
            "cmake",
            "-S",
            str(LUT_SOURCE),
            "-B",
            str(build),
            "-G",
            "Ninja",
            "-DCMAKE_BUILD_TYPE=Release",
        ],
        cwd=ROOT,
    )
    _run(["cmake", "--build", str(build), "--parallel"], cwd=ROOT)

    outputs = {name: root / name for name in ("mc", "is-first", "is-second")}
    for output in outputs.values():
        output.mkdir()

    _run([str(build / "lut-Emu-MC")], cwd=outputs["mc"])
    _run([str(build / "lut-Eavg-MC")], cwd=outputs["mc"])
    for name in ("is-first", "is-second"):
        _run([str(build / "lut-Emu-IS")], cwd=outputs[name])
        _run([str(build / "lut-Eavg-IS")], cwd=outputs[name])
    return outputs


def test_importance_sampling_sources_have_no_bonus_placeholders() -> None:
    for name in ("Emu_IS.cpp", "Eavg_IS.cpp"):
        source = (LUT_SOURCE / name).read_text(encoding="utf-8")
        assert "TODO" not in source
        assert "Hammersley" in source
    emu = (LUT_SOURCE / "Emu_IS.cpp").read_text(encoding="utf-8")
    for landmark in ("ImportanceSampleGGX", "GeometrySmith", "VoH", "NoH", "NoV"):
        assert landmark in emu


def test_importance_sampled_luts_are_bounded_nonconstant_and_byte_deterministic(
    lut_runs: dict[str, Path],
) -> None:
    for filename in ("GGX_E_LUT.png", "GGX_Eavg_LUT.png"):
        first = lut_runs["is-first"] / filename
        second = lut_runs["is-second"] / filename
        assert first.read_bytes() == second.read_bytes()
        pixels = _pixels(first)
        assert float(np.ptp(pixels)) > 0.15
        assert float(np.std(pixels)) > 0.015
        assert np.count_nonzero((pixels > 0.0) & (pixels < 1.0)) > pixels.size // 20

    average = _pixels(lut_runs["is-first"] / "GGX_Eavg_LUT.png")
    np.testing.assert_array_equal(
        average, np.broadcast_to(average[:, :1], average.shape)
    )
    assert float(average.mean()) > 0.25, "average LUT was not scaled to normalized PNG bytes"


def test_importance_sampled_luts_numerically_agree_with_deterministic_mc(
    lut_runs: dict[str, Path],
) -> None:
    importance = _pixels(lut_runs["is-first"] / "GGX_E_LUT.png")
    monte_carlo = _pixels(lut_runs["mc"] / "GGX_E_MC_LUT.png")

    resolution = importance.shape[0]
    # stbi_flip_vertically_on_write puts high roughness at the top of each PNG.
    roughness = (resolution - np.arange(resolution) - 0.5) / resolution
    view_cosine = (np.arange(resolution) + 0.5) / resolution
    # Cosine-hemisphere MC has high variance for sharp lobes and grazing views;
    # compare the region where its fixed 1024 samples form a useful reference.
    stable = (roughness[:, None] >= 0.25) & (view_cosine[None, :] >= 0.20)
    difference = np.abs(importance - monte_carlo)[stable]
    assert float(np.mean(difference)) < 0.08
    assert float(np.quantile(difference, 0.95)) < 0.20

    importance_average = _pixels(lut_runs["is-first"] / "GGX_Eavg_LUT.png")[:, 0]
    monte_carlo_average = _pixels(lut_runs["mc"] / "GGX_Eavg_LUT.png")[:, 0]
    average_difference = np.abs(importance_average - monte_carlo_average)[
        roughness >= 0.25
    ]
    assert float(np.mean(average_difference)) < 0.06
    assert float(np.max(average_difference)) < 0.18
