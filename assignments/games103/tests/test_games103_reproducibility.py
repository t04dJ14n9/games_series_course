"""Cross-interpreter artifact reproducibility regression for GAMES103."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games103"
ORACLES = COURSE / "headless-oracles"
RESULTS = COURSE / "results"


def _tree_digest(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }


def _host_python_command() -> list[str]:
    configured = os.environ.get("GAMES103_HOST_PYTHON")
    if configured:
        return [configured]
    homebrew = Path("/opt/homebrew/bin/python3")
    if homebrew.is_file() and homebrew.resolve() != Path(sys.executable).resolve():
        return [str(homebrew)]
    # A second managed interpreter keeps this regression useful on hosts that do
    # not provide Homebrew Python.  It must remain distinct from the acceptance
    # interpreter selected by the outer `uv run` command.
    return ["uv", "run", "--python", "3.14", "--with", "numpy", "python3"]


def _generate(command: list[str], output: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ORACLES)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(
        [*command, "-m", "games103.generate", "--output", str(output)],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=180,
    )
    assert completed.returncode == 0, completed.stdout


def test_result_tree_is_identical_between_host_and_uv_python(tmp_path: Path) -> None:
    host = tmp_path / "host"
    acceptance = tmp_path / "acceptance"
    _generate(_host_python_command(), host)
    _generate([sys.executable], acceptance)

    host_digest = _tree_digest(host)
    assert host_digest == _tree_digest(acceptance)
    assert host_digest == _tree_digest(RESULTS)
