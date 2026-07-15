"""Generate the eight deterministic GAMES201 verification artifacts transactionally."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw


COURSE = Path(__file__).resolve().parents[1]
CANVAS = 384
PALETTE = (
    (15, 23, 42),
    (14, 116, 144),
    (6, 148, 162),
    (34, 197, 94),
    (234, 179, 8),
    (249, 115, 22),
    (239, 68, 68),
    (168, 85, 247),
)


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"cannot load {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def _write_json(path: Path, payload: dict[str, float | int | str]) -> None:
    path.write_text(
        json.dumps(payload, allow_nan=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _finish(image: Image.Image, path: Path) -> None:
    draw = ImageDraw.Draw(image)
    for index, color in enumerate(PALETTE):
        left = 4 + 12 * index
        draw.rectangle((left, CANVAS - 14, left + 9, CANVAS - 5), fill=color)
    image.save(path, format="PNG", optimize=False, compress_level=9)


def _particle_frame(points: np.ndarray, path: Path, *, deformation: np.ndarray | None = None) -> None:
    image = Image.new("RGB", (CANVAS, CANVAS), PALETTE[0])
    draw = ImageDraw.Draw(image)
    for tick in range(1, 10):
        coordinate = 20 + tick * (CANVAS - 40) // 10
        draw.line((coordinate, 20, coordinate, CANVAS - 20), fill=(30, 41, 59))
        draw.line((20, coordinate, CANVAS - 20, coordinate), fill=(30, 41, 59))
    determinants = np.ones(len(points)) if deformation is None else np.linalg.det(deformation)
    for index, (point, determinant) in enumerate(zip(points, determinants, strict=True)):
        x = int(round(20 + point[0] * (CANVAS - 40)))
        y = int(round(CANVAS - 20 - point[1] * (CANVAS - 40)))
        if deformation is None:
            color = PALETTE[1 + index % 7]
        else:
            bucket = int(np.clip(round((float(determinant) - 0.85) * 20), 0, 6))
            color = PALETTE[1 + bucket]
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=color)
    draw.rectangle((20, 20, CANVAS - 20, CANVAS - 20), outline=(226, 232, 240), width=2)
    _finish(image, path)


def _line_plot(series: list[tuple[np.ndarray, tuple[int, int, int]]], path: Path) -> None:
    image = Image.new("RGB", (CANVAS, CANVAS), (248, 250, 252))
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 42, 24, CANVAS - 20, CANVAS - 34
    for tick in range(6):
        y = top + tick * (bottom - top) // 5
        draw.line((left, y, right, y), fill=(203 - tick * 7, 213 - tick * 6, 225 - tick * 5))
    draw.line((left, top, left, bottom), fill=(30, 41, 59), width=2)
    draw.line((left, bottom, right, bottom), fill=(30, 41, 59), width=2)
    converted = [(np.asarray(values, dtype=np.float64), color) for values, color in series]
    low = min(float(np.min(values)) for values, _ in converted)
    high = max(float(np.max(values)) for values, _ in converted)
    for values, color in converted:
        normalized = np.zeros_like(values) if high == low else (values - low) / (high - low)
        points = [
            (
                int(round(left + i * (right - left) / max(1, len(values) - 1))),
                int(round(bottom - value * (bottom - top))),
            )
            for i, value in enumerate(normalized)
        ]
        draw.line(points, fill=color, width=3)
    _finish(image, path)


def _density_frame(density: np.ndarray, path: Path) -> None:
    ny, nx = density.shape
    image = Image.new("RGB", (CANVAS, CANVAS), (241, 245, 249))
    draw = ImageDraw.Draw(image)
    width = (CANVAS - 48) / nx
    height = (CANVAS - 96) / ny
    top = 38
    for y in range(ny):
        for x in range(nx):
            level = int(round(245 - 220 * float(np.clip(density[y, x], 0.0, 1.0))))
            color = (level, min(255, level + 10), min(255, level + 22))
            x0 = int(round(24 + x * width))
            x1 = int(round(24 + (x + 1) * width))
            y0 = int(round(top + (ny - 1 - y) * height))
            y1 = int(round(top + (ny - y) * height))
            draw.rectangle((x0, y0, x1, y1), fill=color)
    draw.rectangle((24, top, CANVAS - 24, top + int(round(ny * height))), outline=(15, 23, 42), width=2)
    _finish(image, path)


def generate(output: Path) -> None:
    if output.exists():
        raise FileExistsError(f"refusing existing output path: {output}")
    temporary = output.with_name(f".{output.name}.tmp")
    if temporary.exists():
        raise FileExistsError(f"refusing existing transaction path: {temporary}")
    temporary.mkdir(parents=True)

    hw0 = _load(COURSE / "hw0-taichi" / "simulation.py", "games201_result_hw0")
    hw1 = _load(COURSE / "hw1-implicit-integrator" / "integrators.py", "games201_result_hw1")
    topopt = _load(COURSE / "topopt" / "optimizer.py", "games201_result_topopt")
    mpm = _load(COURSE / "final-physics-engine" / "mpm.py", "games201_result_mpm")

    particles = hw0.simulate_bouncing_particles(seed=201, n_particles=128, steps=120, dt=1 / 240)
    _write_json(temporary / "hw0-summary.json", {
        "energy_drift": float(np.max(np.abs(particles["kinetic_energy"] - particles["kinetic_energy"][0]))),
        "mean_displacement": float(np.mean(np.linalg.norm(particles["positions"][-1] - particles["positions"][0], axis=1))),
        "particles": 128,
        "steps": 120,
    })
    _particle_frame(particles["positions"][-1], temporary / "hw0-final.png")

    settings = dict(x0=1.0, v0=0.0, stiffness=2500.0, mass=1.0, dt=0.05, steps=24)
    explicit = hw1.simulate_oscillator(method="explicit", **settings)
    implicit = hw1.simulate_oscillator(method="backward_euler", **settings)
    _write_json(temporary / "hw1-summary.json", {
        "explicit_energy_growth": float(np.max(explicit["energy"]) / explicit["energy"][0]),
        "implicit_energy_ratio": float(implicit["energy"][-1] / implicit["energy"][0]),
        "steps": 24,
    })
    _line_plot([
        (np.log10(np.maximum(explicit["energy"], 1e-300)), PALETTE[6]),
        (np.log10(np.maximum(implicit["energy"], 1e-300)), PALETTE[2]),
    ], temporary / "hw1-comparison.png")

    topology = topopt.solve_topology(
        nx=16, ny=8, volume_fraction=0.4, penalty=3.0,
        filter_radius=1.5, iterations=12, boundary="cantilever"
    )
    _write_json(temporary / "topopt-summary.json", {
        "final_compliance": float(topology["objective_history"][-1]),
        "initial_compliance": float(topology["objective_history"][0]),
        "iterations": 12,
        "volume_fraction": float(np.mean(topology["density"])),
    })
    _density_frame(topology["density"], temporary / "topopt-density.png")

    final = mpm.simulate_mls_mpm(seed=201, n_particles=192, steps=36, dt=2e-4, grid_resolution=32)
    _write_json(temporary / "final-summary.json", {
        "mass_drift": float(np.max(np.abs(final["total_mass"] - final["total_mass"][0]))),
        "max_volume_change": float(np.max(np.abs(np.linalg.det(final["deformation_gradients"]) - 1.0))),
        "mean_displacement": float(np.mean(np.linalg.norm(final["positions"][-1] - final["positions"][0], axis=1))),
        "particles": 192,
        "steps": 36,
    })
    _particle_frame(
        final["positions"][-1], temporary / "final-frame.png",
        deformation=final["deformation_gradients"][-1]
    )
    temporary.replace(output)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        generate(args.output)
    except FileExistsError as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
