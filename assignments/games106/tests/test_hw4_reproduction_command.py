"""Regression gate for the documented, runnable HW4 cubemap conversion."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments/games106"


def test_documented_encoder_command_names_dependencies_and_required_arguments() -> None:
    readme = (COURSE / "vulkan/hw4/README.md").read_text(encoding="utf-8")
    for token in (
        "uv run --python 3.12 --with numpy",
        "assignments/games106/tools/encode_cubemap_astc.py",
        "--input",
        "cubemap_yokohama_rgba.ktx",
        "--output",
        "cubemap_yokohama_astc4x4.ktx",
    ):
        assert token in readme


def test_encoder_cli_converts_the_checked_yokohama_cubemap(tmp_path: Path) -> None:
    source = COURSE / "vulkan/data/textures/cubemap_yokohama_rgba.ktx"
    expected = COURSE / "vulkan/data/homework/textures/hw4/cubemap_yokohama_astc4x4.ktx"
    output = tmp_path / expected.name
    completed = subprocess.run(
        [
            sys.executable,
            str(COURSE / "tools/encode_cubemap_astc.py"),
            "--input",
            str(source),
            "--output",
            str(output),
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stdout
    assert output.read_bytes() == expected.read_bytes()
