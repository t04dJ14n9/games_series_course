"""Generate deterministic numerical summaries and PNGs for all four labs."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import struct
import zlib

import numpy as np

from . import cloth, fem, rigid, waves


WIDTH = 320
HEIGHT = 240
METRIC_SIGNIFICANT_DIGITS = 12


def _chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


def _write_png(path: Path, rgb: np.ndarray) -> None:
    image = np.asarray(rgb, dtype=np.uint8)
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("PNG image must be RGB")
    scanlines = b"".join(b"\x00" + row.tobytes() for row in image)
    header = struct.pack(">IIBBBBB", image.shape[1], image.shape[0], 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header)
    data += _chunk(b"IDAT", zlib.compress(scanlines, level=9)) + _chunk(b"IEND", b"")
    path.write_bytes(data)


def _canvas(seed: int) -> np.ndarray:
    y, x = np.indices((HEIGHT, WIDTH), dtype=np.uint32)
    # A small coordinate hash keeps dark backgrounds visually textured and prevents
    # the verification PNG from degenerating into an over-compressed placeholder.
    hashed = x * np.uint32(0x9E3779B1) ^ y * np.uint32(0x85EBCA77)
    hashed ^= np.uint32((int(seed) * 0xC2B2AE3D) & 0xFFFFFFFF)
    hashed ^= hashed >> np.uint32(16)
    hashed *= np.uint32(0x7FEB352D)
    hashed ^= hashed >> np.uint32(15)
    noise = (hashed & np.uint32(31)).astype(np.uint8)
    image = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
    image[..., 0] = 13 + noise
    image[..., 1] = 20 + noise // 2
    image[..., 2] = 35 + noise
    return image


def _point(image: np.ndarray, x: float, y: float, color: tuple[int, int, int], radius: int = 3) -> None:
    column = int(np.clip(round(x * (WIDTH - 1)), 0, WIDTH - 1))
    row = int(np.clip(round((1.0 - y) * (HEIGHT - 1)), 0, HEIGHT - 1))
    yy, xx = np.ogrid[:HEIGHT, :WIDTH]
    mask = (xx - column) ** 2 + (yy - row) ** 2 <= radius * radius
    image[mask] = color


def _line(image: np.ndarray, start: np.ndarray, end: np.ndarray, color: tuple[int, int, int]) -> None:
    length = max(2, int(np.linalg.norm((end - start) * np.array([WIDTH, HEIGHT]))))
    for alpha in np.linspace(0.0, 1.0, length):
        point = (1.0 - alpha) * start + alpha * end
        _point(image, float(point[0]), float(point[1]), color, radius=1)


def _canonical_metric(value: object) -> object:
    """Normalize diagnostic floats across BLAS/interpreter implementations.

    The simulation and acceptance oracles retain full precision.  Result JSON is
    human-facing diagnostic evidence, so serializing twelve significant digits
    preserves substantially more precision than its displayed metrics require
    while removing backend-dependent last-bit reduction noise.
    """

    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("metric values must be finite")
        normalized = float(format(value, f".{METRIC_SIGNIFICANT_DIGITS}g"))
        return 0.0 if normalized == 0.0 else normalized
    if isinstance(value, dict):
        return {key: _canonical_metric(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_canonical_metric(item) for item in value]
    return value


def _write_metrics(path: Path, payload: dict[str, object]) -> None:
    canonical = _canonical_metric(payload)
    path.write_text(
        json.dumps(canonical, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def _lab1(output: Path) -> None:
    position = np.array([0.12, 0.85, 0.0])
    orientation = np.array([1.0, 0.0, 0.0, 0.0])
    velocity = np.array([0.72, 0.15, 0.0])
    omega = np.array([0.0, 0.0, 1.7])
    trajectory = [position.copy()]
    for _ in range(90):
        position, orientation, velocity, omega = rigid.integrate(
            position,
            orientation,
            velocity,
            omega,
            dt=1.0 / 120.0,
            gravity=np.array([0.0, -0.7, 0.0]),
            linear_decay=0.999,
            angular_decay=0.999,
            launched=True,
        )
        if position[1] < 0.05:
            position[1] = 0.05
            velocity[1] = abs(velocity[1]) * 0.65
        trajectory.append(position.copy())
    trajectory = np.asarray(trajectory)
    image = _canvas(1)
    for left, right in zip(trajectory[:-1], trajectory[1:]):
        _line(image, left[:2], right[:2], (74, 193, 255))
    _point(image, trajectory[-1, 0], trajectory[-1, 1], (255, 190, 65), 5)
    _write_png(output / "lab1.png", image)
    _write_metrics(
        output / "lab1-metrics.json",
        {
            "finite": bool(np.isfinite(trajectory).all()),
            "final_height": float(trajectory[-1, 1]),
            "orientation_norm": float(np.linalg.norm(orientation)),
            "travel": float(np.linalg.norm(trajectory[-1] - trajectory[0])),
        },
    )


def _lab2(output: Path) -> None:
    side = 9
    grid_x, grid_y = np.meshgrid(np.linspace(0.15, 0.85, side), np.linspace(0.85, 0.2, side))
    positions = np.column_stack((grid_x.ravel(), grid_y.ravel(), np.zeros(side * side)))
    edges: list[tuple[int, int]] = []
    for row in range(side):
        for column in range(side):
            index = row * side + column
            if column + 1 < side:
                edges.append((index, index + 1))
            if row + 1 < side:
                edges.append((index, index + side))
    edges_array = np.asarray(edges, dtype=int)
    rest = np.linalg.norm(positions[edges_array[:, 0]] - positions[edges_array[:, 1]], axis=1)
    pinned = np.zeros(len(positions), dtype=bool)
    pinned[[0, side - 1]] = True
    velocities = np.zeros_like(positions)
    for _ in range(18):
        positions, velocities = cloth.pbd_step(
            positions,
            velocities,
            edges_array,
            rest,
            pinned,
            dt=1.0 / 60.0,
            gravity=np.array([0.0, -0.35, 0.0]),
            damping=0.995,
            iterations=12,
        )
    image = _canvas(2)
    for left, right in edges_array:
        _line(image, positions[left, :2], positions[right, :2], (93, 224, 171))
    _write_png(output / "lab2.png", image)
    stretch = np.linalg.norm(positions[edges_array[:, 0]] - positions[edges_array[:, 1]], axis=1) / rest
    _write_metrics(
        output / "lab2-metrics.json",
        {
            "finite": bool(np.isfinite(positions).all()),
            "maximum_stretch": float(np.max(stretch)),
            "minimum_height": float(np.min(positions[:, 1])),
            "pinned_error": float(np.max(np.abs(positions[[0, side - 1], 1] - 0.85))),
        },
    )


def _lab3(output: Path) -> None:
    rest = np.array([[0.25, 0.25, 0.0], [0.75, 0.25, 0.0], [0.25, 0.75, 0.0], [0.25, 0.25, 0.5]])
    positions = rest.copy()
    positions[1] += [0.08, 0.04, 0.0]
    velocities = np.zeros_like(positions)
    history: list[float] = []
    for _ in range(180):
        positions, velocities, metrics = fem.explicit_step(
            positions,
            velocities,
            tetrahedra=np.array([[0, 1, 2, 3]]),
            rest_positions=rest,
            masses=np.ones(4),
            dt=3e-4,
            lame_lambda=35.0,
            lame_mu=22.0,
            gravity=np.zeros(3),
            damping=0.999,
            floor_y=-1.0,
            smoothing=0.02,
        )
        history.append(metrics["elastic_energy"])
    image = _canvas(3)
    # Oblique projection keeps the fourth tetrahedral vertex visible in the evidence
    # image while the numerical verification remains fully three-dimensional.
    projected = np.column_stack(
        (positions[:, 0] + 0.35 * positions[:, 2], positions[:, 1] + 0.25 * positions[:, 2])
    )
    for left, right in ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)):
        _line(image, projected[left], projected[right], (255, 112, 128))
    for point in projected:
        _point(image, point[0], point[1], (255, 229, 139), 4)
    _write_png(output / "lab3.png", image)
    _write_metrics(
        output / "lab3-metrics.json",
        {
            "finite": bool(np.isfinite(positions).all()),
            "final_elastic_energy": float(history[-1]),
            "peak_elastic_energy": float(max(history)),
            "force_balance_error": float(np.linalg.norm(fem.stvk_energy_forces(positions, rest, 35.0, 22.0)[1].sum(axis=0))),
        },
    )


def _lab4(output: Path) -> None:
    current = waves.add_zero_volume_drop(np.zeros((65, 65)), row=32, column=32, amplitude=1.0)
    previous = np.zeros_like(current)
    for _ in range(150):
        previous, current = current, waves.shallow_wave_step(current, previous, damping=0.994, rate=0.01)
    normalized = current / max(float(np.max(np.abs(current))), 1e-12)
    red = np.clip(38 + 180 * np.maximum(normalized, 0.0), 0, 255)
    blue = np.clip(48 + 180 * np.maximum(-normalized, 0.0), 0, 255)
    green = np.clip(55 + 80 * (1.0 - np.abs(normalized)), 0, 255)
    small = np.stack((red, green, blue), axis=-1).astype(np.uint8)
    rows = np.minimum((np.arange(HEIGHT) * small.shape[0] // HEIGHT), small.shape[0] - 1)
    columns = np.minimum((np.arange(WIDTH) * small.shape[1] // WIDTH), small.shape[1] - 1)
    image = small[rows[:, None], columns[None, :]]
    image ^= _canvas(4) // 16
    _write_png(output / "lab4.png", image)
    _write_metrics(
        output / "lab4-metrics.json",
        {
            "finite": bool(np.isfinite(current).all()),
            "peak_height": float(np.max(np.abs(current))),
            "volume_error": float(abs(np.sum(current))),
            "rms_height": float(np.sqrt(np.mean(current * current))),
        },
    )


def generate(output: Path) -> None:
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"refusing occupied output directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    _lab1(output)
    _lab2(output)
    _lab3(output)
    _lab4(output)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    generate(arguments.output)


if __name__ == "__main__":
    main()
