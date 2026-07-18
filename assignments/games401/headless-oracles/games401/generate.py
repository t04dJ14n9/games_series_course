"""Generate deterministic visual and numerical evidence for GAMES401."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .duplicates import count_unique_flags, exclusive_scan, remove_duplicates
from .simulation import radius_bonds, simulate


def _background(seed: int, width: int = 640, height: int = 360) -> Image.Image:
    y, x = np.mgrid[0:height, 0:width]
    rng = np.random.default_rng(seed)
    texture = rng.integers(-9, 10, size=(height, width, 1), dtype=np.int16)
    base = np.stack(
        (
            18 + 36 * x / width + 12 * y / height,
            28 + 24 * x / width + 36 * y / height,
            46 + 54 * x / width + 24 * y / height,
        ),
        axis=-1,
    )
    pixels = np.clip(base + texture, 0, 255).astype(np.uint8)
    return Image.fromarray(pixels, mode="RGB")


def _homework_image(path: Path):
    values = np.arange(1_000_000, dtype=np.uint32) % 20
    ordered = np.sort(values, kind="stable")
    flags = count_unique_flags(ordered)
    radix = exclusive_scan(flags)
    unique = remove_duplicates(values)

    image = _background(401)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((28, 24, 612, 336), radius=18, fill=(10, 18, 34), outline=(80, 190, 230), width=3)
    draw.text((50, 42), "GAMES401 CUDA FLAG -> EXCLUSIVE SCAN -> SCATTER", fill=(235, 245, 255))
    maximum = 50_000
    for index in range(20):
        x0 = 52 + index * 27
        bar_height = int(190 * (np.count_nonzero(values == index) / maximum))
        draw.rectangle((x0, 286 - bar_height, x0 + 17, 286), fill=(44 + index * 7, 205 - index * 4, 232))
        draw.text((x0 + 2, 296), str(index), fill=(180, 205, 225))
    draw.text((50, 316), f"1,000,000 input  |  {len(unique)} unique  |  {int(flags.sum())} flags", fill=(255, 194, 92))
    image.save(path, format="PNG", compress_level=9, optimize=False)
    return {
        "input_count": int(values.size),
        "unique_count": int(unique.size),
        "flag_count": int(flags.sum()),
        "last_radix": int(radix[-1]),
        "output_sha256": hashlib.sha256(unique.tobytes()).hexdigest(),
    }


def _project(point: np.ndarray):
    x, y, z = point
    return 340 + 150 * x + 65 * z, 300 - 145 * y + 35 * z


def _final_image(path: Path):
    rest = np.asarray(
        [
            [-0.5, 0.25, 0.0], [0.5, 0.25, 0.0], [-0.5, 1.25, 0.0], [0.5, 1.25, 0.0],
            [-0.5, 0.25, 1.0], [0.5, 0.25, 1.0], [-0.5, 1.25, 1.0], [0.5, 1.25, 1.0],
        ],
        dtype=np.float64,
    )
    positions = rest.copy()
    positions[7] += [0.16, 0.02, -0.08]
    bonds = radius_bonds(rest, 1.05)
    gravity = np.array([0.0, -9.81, 0.0])
    result = simulate(
        positions,
        np.zeros_like(positions),
        rest_positions=rest,
        bonds=bonds,
        steps=1600,
        dt=5e-4,
        stiffness=55.0,
        damping=0.8,
        gravity=gravity,
        floor_y=0.0,
        restitution=0.25,
        friction=0.2,
    )
    final = np.asarray(result["positions"][-1])
    image = _background(402)
    draw = ImageDraw.Draw(image)
    draw.polygon(((38, 309), (592, 309), (627, 334), (74, 334)), fill=(26, 50, 65), outline=(78, 164, 178))
    draw.text((28, 24), "GAMES401 PERIDYNAMIC ELASTIC BODY", fill=(238, 248, 255))
    draw.text((28, 46), "velocity Verlet | damping | floor contact", fill=(142, 216, 230))
    for first_value, second_value, _ in bonds:
        first, second = int(first_value), int(second_value)
        draw.line((*_project(final[first]), *_project(final[second])), fill=(90, 205, 235), width=4)
    for index, point in enumerate(final):
        x, y = _project(point)
        color = (255, 180 + 8 * index, 72 + 18 * (index % 3))
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=color, outline=(255, 250, 220), width=2)
    kinetic = np.asarray(result["kinetic_energy"])
    elastic = np.asarray(result["elastic_energy"])
    gravitational = np.asarray(result["gravitational_energy"])
    mechanical = kinetic + elastic + gravitational
    draw.text((28, 320), f"final K+Ue+Ug {mechanical[-1]:.6f}  |  min y {final[:, 1].min():.6f}", fill=(255, 205, 110))
    image.save(path, format="PNG", compress_level=9, optimize=False)
    return {
        "particle_count": int(len(final)),
        "bond_count": int(len(bonds)),
        "steps": 1600,
        "minimum_y": float(final[:, 1].min()),
        "maximum_radius": float(np.max(np.linalg.norm(final - final.mean(axis=0), axis=1))),
        "initial_kinetic_energy": float(kinetic[0]),
        "initial_elastic_energy": float(elastic[0]),
        "initial_gravitational_energy": float(gravitational[0]),
        "initial_mechanical_energy": float(mechanical[0]),
        "final_kinetic_energy": float(kinetic[-1]),
        "final_elastic_energy": float(elastic[-1]),
        "final_gravitational_energy": float(gravitational[-1]),
        "final_mechanical_energy": float(mechanical[-1]),
    }


def generate(output: Path) -> None:
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"refusing non-empty output directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    metrics = {
        "homework1": _homework_image(output / "homework1.png"),
        "final-simulation": _final_image(output / "final-simulation.png"),
    }
    (output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    generate(args.output.resolve())


if __name__ == "__main__":
    main()
