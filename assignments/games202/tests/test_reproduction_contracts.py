"""Executable documentation contracts for GAMES202 reproduction commands."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games202"


def test_documented_generator_uses_importable_package_entry_point(tmp_path: Path) -> None:
    readme = (COURSE / "README.md").read_text(encoding="utf-8")
    assert "PYTHONPATH=assignments/games202/headless-oracles" in readme
    assert "python -m games202.generate" in readme

    output = tmp_path / "results"
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(COURSE / "headless-oracles")
    completed = subprocess.run(
        [sys.executable, "-m", "games202.generate", "--output", str(output)],
        cwd=ROOT,
        env=environment,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout
    assert set(json.loads((output / "metrics.json").read_text(encoding="utf-8"))) == {
        f"hw{index}" for index in range(6)
    }


def test_hw5_future_dataset_command_matches_the_native_cli() -> None:
    source = (COURSE / "hw5/denoiser/src/main.cpp").read_text(encoding="utf-8")
    for token in (
        "int main(int argc, char **argv)",
        "filesystem::path inputDir(argv[1])",
        "filesystem::path outputDir(argv[2])",
        "std::stoi(argv[3])",
    ):
        assert token in source

    manifest = json.loads((ROOT / "assignments/manifest.json").read_text(encoding="utf-8"))
    row = next(item for item in manifest["artifacts"] if item["id"] == "games202-hw5")
    command = row["verification"]["original"]["command"]
    assert "Denoise" in command and "examples/box/input" in command
    assert command.endswith("examples/box/output 20")

    readme = (COURSE / "hw5/README.md").read_text(encoding="utf-8")
    assert "Denoise examples/box/input examples/box/output 20" in readme
