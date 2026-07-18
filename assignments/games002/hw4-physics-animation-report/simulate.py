#!/usr/bin/env python3
"""Generate a deterministic rigid-ball simulation and portable artifacts.

The solver advances a sphere under constant gravity and resolves floor impacts at
their analytic time of impact.  Rendering and legacy VTK export use only the
Python standard library so the numerical lane is independent of a GUI package.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import struct
import sys
import zlib


WIDTH = 640
HEIGHT = 360
FPS = 24
FRAME_COUNT = 72
SUBSTEPS_PER_FRAME = 10
GROUND_PIXEL_Y = 310
PIXELS_PER_METRE = 55.0
PROJECT_DIR = Path(__file__).resolve().parent
CANONICAL_RESULTS_DIR = PROJECT_DIR / "results"
GENERATED_DIRECTORIES = ("frames", "vtk")
GENERATED_FILES = (
    "sequence.pvd",
    "metrics.json",
    "metrics.tex",
    "physics-animation.mp4",
)


@dataclass(frozen=True)
class Parameters:
    mass: float = 1.25
    radius: float = 0.34
    gravity: float = -9.81
    restitution: float = 0.82
    tangential_retention: float = 0.985


@dataclass
class State:
    time: float
    x: float
    y: float
    vx: float
    vy: float


FONT_5X7: dict[str, tuple[str, ...]] = {
    " ": ("00000",) * 7,
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "=": ("00000", "11111", "00000", "11111", "00000", "00000", "00000"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10000", "11110", "00001", "00001", "11110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
}


def mechanical_energy(state: State, parameters: Parameters) -> float:
    """Return kinetic plus gravitational potential energy above the floor."""

    speed_squared = state.vx * state.vx + state.vy * state.vy
    height_above_contact = max(0.0, state.y - parameters.radius)
    return (
        0.5 * parameters.mass * speed_squared
        + parameters.mass * (-parameters.gravity) * height_above_contact
    )


def _impact_time(state: State, duration: float, parameters: Parameters) -> float | None:
    """Find the first floor-contact root inside ``duration`` analytically."""

    a = 0.5 * parameters.gravity
    b = state.vy
    c = state.y - parameters.radius
    discriminant = b * b - 4.0 * a * c
    if discriminant < 0.0:
        return None
    root = math.sqrt(max(0.0, discriminant))
    roots = ((-b - root) / (2.0 * a), (-b + root) / (2.0 * a))
    candidates = [value for value in roots if -1.0e-13 <= value <= duration + 1.0e-13]
    if not candidates:
        return None
    return min(max(0.0, value) for value in candidates)


def advance(state: State, duration: float, parameters: Parameters) -> tuple[int, float]:
    """Advance one substep, resolving every impact without leaving penetration."""

    remaining = duration
    collisions = 0
    max_penetration = 0.0

    for _ in range(8):
        if remaining <= 1.0e-14:
            break

        predicted_y = (
            state.y + state.vy * remaining + 0.5 * parameters.gravity * remaining**2
        )
        if predicted_y >= parameters.radius:
            state.x += state.vx * remaining
            state.y = predicted_y
            state.vy += parameters.gravity * remaining
            state.time += remaining
            remaining = 0.0
            break

        impact_time = _impact_time(state, remaining, parameters)
        if impact_time is None:
            raise RuntimeError("floor crossing detected without a valid impact root")

        state.x += state.vx * impact_time
        state.y = parameters.radius
        state.vy += parameters.gravity * impact_time
        state.time += impact_time
        remaining -= impact_time

        if state.vy < 0.0:
            state.vy = -parameters.restitution * state.vy
            state.vx *= parameters.tangential_retention
            collisions += 1
        elif abs(state.vy) <= 1.0e-12:
            # Static contact is a valid terminal state for a sufficiently small bounce.
            state.vy = 0.0
            state.x += state.vx * remaining
            state.time += remaining
            remaining = 0.0

        max_penetration = max(max_penetration, max(0.0, parameters.radius - state.y))
    else:
        raise RuntimeError("too many impacts within a single fixed substep")

    if remaining > 1.0e-14:
        raise RuntimeError("substep ended with unconsumed simulation time")

    # Projection removes only round-off-sized error; it never masks a missed collision.
    if state.y < parameters.radius and parameters.radius - state.y <= 1.0e-12:
        state.y = parameters.radius
    residual = max(0.0, parameters.radius - state.y)
    max_penetration = max(max_penetration, residual)
    if residual > 1.0e-9:
        raise RuntimeError(f"contact projection invariant violated: {residual:.3e}")
    return collisions, max_penetration


def simulate(parameters: Parameters) -> tuple[list[State], dict[str, float | int]]:
    """Create fixed-rate snapshots and aggregate deterministic diagnostics."""

    state = State(time=0.0, x=-3.25, y=4.72, vx=1.72, vy=0.15)
    states = [State(**vars(state))]
    collision_count = 0
    max_penetration = 0.0
    substep = 1.0 / (FPS * SUBSTEPS_PER_FRAME)

    for _frame in range(1, FRAME_COUNT):
        for _ in range(SUBSTEPS_PER_FRAME):
            collisions, penetration = advance(state, substep, parameters)
            collision_count += collisions
            max_penetration = max(max_penetration, penetration)
        states.append(State(**vars(state)))

    energies = [mechanical_energy(snapshot, parameters) for snapshot in states]
    finite_values = [
        value
        for snapshot in states
        for value in (snapshot.time, snapshot.x, snapshot.y, snapshot.vx, snapshot.vy)
    ] + energies
    if not all(math.isfinite(value) for value in finite_values):
        raise RuntimeError("simulation produced a non-finite value")

    metrics: dict[str, float | int] = {
        "frames": len(states),
        "fps": FPS,
        "substeps_per_frame": SUBSTEPS_PER_FRAME,
        "time_step": substep,
        "duration": states[-1].time,
        "collision_count": collision_count,
        "initial_energy": energies[0],
        "max_energy": max(energies),
        "final_energy": energies[-1],
        "max_penetration": max_penetration,
    }
    return states, metrics


def _set_pixel(pixels: bytearray, x: int, y: int, colour: tuple[int, int, int]) -> None:
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        offset = (y * WIDTH + x) * 3
        pixels[offset : offset + 3] = bytes(colour)


def _blend_pixel(
    pixels: bytearray, x: int, y: int, colour: tuple[int, int, int], alpha: float
) -> None:
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        offset = (y * WIDTH + x) * 3
        inverse = 1.0 - alpha
        for channel in range(3):
            pixels[offset + channel] = round(
                pixels[offset + channel] * inverse + colour[channel] * alpha
            )


def _filled_rectangle(
    pixels: bytearray,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    colour: tuple[int, int, int],
) -> None:
    for y in range(max(0, y0), min(HEIGHT, y1)):
        start = (y * WIDTH + max(0, x0)) * 3
        stop = (y * WIDTH + min(WIDTH, x1)) * 3
        pixels[start:stop] = bytes(colour) * max(0, min(WIDTH, x1) - max(0, x0))


def _draw_text(
    pixels: bytearray,
    x: int,
    y: int,
    text: str,
    colour: tuple[int, int, int],
    scale: int = 1,
) -> None:
    cursor = x
    for character in text.upper():
        glyph = FONT_5X7.get(character, FONT_5X7[" "])
        for row, pattern in enumerate(glyph):
            for column, enabled in enumerate(pattern):
                if enabled == "1":
                    _filled_rectangle(
                        pixels,
                        cursor + column * scale,
                        y + row * scale,
                        cursor + (column + 1) * scale,
                        y + (row + 1) * scale,
                        colour,
                    )
        cursor += 6 * scale


def _world_to_pixel(x: float, y: float) -> tuple[int, int]:
    return (
        round(WIDTH / 2 + x * PIXELS_PER_METRE),
        round(GROUND_PIXEL_Y - y * PIXELS_PER_METRE),
    )


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )


def write_png(path: Path, pixels: bytearray) -> None:
    scanlines = bytearray()
    stride = WIDTH * 3
    for row in range(HEIGHT):
        scanlines.append(0)
        start = row * stride
        scanlines.extend(pixels[start : start + stride])
    payload = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(
            b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
        )
        + _png_chunk(b"IDAT", zlib.compress(bytes(scanlines), level=9))
        + _png_chunk(b"IEND", b"")
    )
    path.write_bytes(payload)


def render_frame(
    path: Path,
    state: State,
    history: list[State],
    parameters: Parameters,
    energy_fraction: float,
) -> None:
    pixels = bytearray()
    for y in range(HEIGHT):
        if y < GROUND_PIXEL_Y:
            blend = y / GROUND_PIXEL_Y
            colour = (
                round(20 + 36 * blend),
                round(32 + 45 * blend),
                round(60 + 56 * blend),
            )
        else:
            stripe = 3 if (y // 5) % 2 else 0
            colour = (39 + stripe, 45 + stripe, 51 + stripe)
        pixels.extend(bytes(colour) * WIDTH)

    # A world-space metre grid makes motion and scale legible.
    for world_x in range(-5, 6):
        pixel_x, _ = _world_to_pixel(float(world_x), 0.0)
        for pixel_y in range(65, GROUND_PIXEL_Y):
            if pixel_y % 3:
                _blend_pixel(pixels, pixel_x, pixel_y, (120, 143, 164), 0.18)
    for world_y in range(1, 5):
        _, pixel_y = _world_to_pixel(0.0, float(world_y))
        for pixel_x in range(WIDTH):
            if pixel_x % 3:
                _blend_pixel(pixels, pixel_x, pixel_y, (120, 143, 164), 0.18)

    # Contact plane and a height-dependent soft shadow.
    for pixel_x in range(WIDTH):
        _set_pixel(pixels, pixel_x, GROUND_PIXEL_Y, (160, 176, 184))
        _set_pixel(pixels, pixel_x, GROUND_PIXEL_Y + 1, (18, 24, 29))
    centre_x, centre_y = _world_to_pixel(state.x, state.y)
    shadow_radius = max(10, round(28 - min(18.0, state.y * 3.2)))
    for dy in range(-4, 5):
        for dx in range(-shadow_radius, shadow_radius + 1):
            ellipse = (dx / shadow_radius) ** 2 + (dy / 4.0) ** 2
            if ellipse <= 1.0:
                _blend_pixel(
                    pixels,
                    centre_x + dx,
                    GROUND_PIXEL_Y + 5 + dy,
                    (5, 8, 10),
                    0.34 * (1.0 - 0.45 * ellipse),
                )

    # Draw every third historic sample as a fading trajectory marker.
    visible_history = history[-45:]
    for index, snapshot in enumerate(visible_history[::3]):
        point_x, point_y = _world_to_pixel(snapshot.x, snapshot.y)
        alpha = 0.18 + 0.38 * (index + 1) / max(1, len(visible_history[::3]))
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if dx * dx + dy * dy <= 4:
                    _blend_pixel(pixels, point_x + dx, point_y + dy, (90, 205, 227), alpha)

    # Shaded rigid sphere.
    radius_pixels = round(parameters.radius * PIXELS_PER_METRE)
    for dy in range(-radius_pixels, radius_pixels + 1):
        for dx in range(-radius_pixels, radius_pixels + 1):
            radial_squared = dx * dx + dy * dy
            if radial_squared > radius_pixels * radius_pixels:
                continue
            nx = dx / radius_pixels
            ny = dy / radius_pixels
            nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
            diffuse = max(0.0, -0.42 * nx - 0.58 * ny + 0.70 * nz)
            intensity = 0.38 + 0.62 * min(1.0, diffuse)
            colour = (
                min(255, round(231 * intensity + 18)),
                min(255, round(87 * intensity + 12)),
                min(255, round(65 * intensity + 10)),
            )
            if radial_squared >= (radius_pixels - 1) ** 2:
                colour = (255, 190, 153)
            _set_pixel(pixels, centre_x + dx, centre_y + dy, colour)

    # Deterministic heads-up display.
    _draw_text(pixels, 18, 16, "GAMES002 RIGID BODY", (225, 234, 240), scale=2)
    _draw_text(pixels, 18, 38, f"T={state.time:0.2f} S", (157, 211, 229), scale=1)
    _draw_text(pixels, 18, 49, f"Y={state.y:0.2f} M", (157, 211, 229), scale=1)
    _filled_rectangle(pixels, 475, 18, 622, 42, (13, 20, 32))
    _filled_rectangle(pixels, 481, 24, 481 + round(135 * energy_fraction), 36, (78, 190, 154))
    _draw_text(pixels, 480, 47, "MECHANICAL ENERGY", (188, 208, 216), scale=1)

    write_png(path, pixels)


def sphere_mesh(parameters: Parameters) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    latitude_steps = 12
    longitude_steps = 20
    points: list[tuple[float, float, float]] = [(0.0, parameters.radius, 0.0)]
    for latitude in range(1, latitude_steps):
        theta = math.pi * latitude / latitude_steps
        for longitude in range(longitude_steps):
            phi = 2.0 * math.pi * longitude / longitude_steps
            points.append(
                (
                    parameters.radius * math.sin(theta) * math.cos(phi),
                    parameters.radius * math.cos(theta),
                    parameters.radius * math.sin(theta) * math.sin(phi),
                )
            )
    bottom = len(points)
    points.append((0.0, -parameters.radius, 0.0))

    faces: list[tuple[int, int, int]] = []
    for longitude in range(longitude_steps):
        current = 1 + longitude
        following = 1 + (longitude + 1) % longitude_steps
        faces.append((0, following, current))
    for ring in range(latitude_steps - 2):
        current_start = 1 + ring * longitude_steps
        next_start = current_start + longitude_steps
        for longitude in range(longitude_steps):
            following = (longitude + 1) % longitude_steps
            a = current_start + longitude
            b = current_start + following
            c = next_start + longitude
            d = next_start + following
            faces.extend(((a, b, d), (a, d, c)))
    last_start = 1 + (latitude_steps - 2) * longitude_steps
    for longitude in range(longitude_steps):
        current = last_start + longitude
        following = last_start + (longitude + 1) % longitude_steps
        faces.append((bottom, current, following))
    return points, faces


def write_vtk(path: Path, state: State, parameters: Parameters) -> None:
    local_points, faces = sphere_mesh(parameters)
    points = [(state.x + x, state.y + y, z) for x, y, z in local_points]
    floor_start = len(points)
    points.extend(((-5.8, 0.0, -2.4), (5.8, 0.0, -2.4), (5.8, 0.0, 2.4), (-5.8, 0.0, 2.4)))
    faces.extend(((floor_start, floor_start + 1, floor_start + 2), (floor_start, floor_start + 2, floor_start + 3)))
    speed = math.hypot(state.vx, state.vy)

    lines = [
        "# vtk DataFile Version 3.0",
        f"GAMES002 deterministic rigid ball t={state.time:.9f}",
        "ASCII",
        "DATASET POLYDATA",
        f"POINTS {len(points)} float",
    ]
    lines.extend(f"{x:.9f} {y:.9f} {z:.9f}" for x, y, z in points)
    lines.append(f"POLYGONS {len(faces)} {len(faces) * 4}")
    lines.extend(f"3 {a} {b} {c}" for a, b, c in faces)
    lines.extend((f"POINT_DATA {len(points)}", "SCALARS speed float 1", "LOOKUP_TABLE default"))
    lines.extend(f"{speed:.9f}" for _ in local_points)
    lines.extend("0.000000000" for _ in range(4))
    lines.append("VECTORS velocity float")
    lines.extend(f"{state.vx:.9f} {state.vy:.9f} 0.000000000" for _ in local_points)
    lines.extend("0.000000000 0.000000000 0.000000000" for _ in range(4))
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def write_pvd(path: Path, states: list[State]) -> None:
    lines = [
        '<?xml version="1.0"?>',
        '<VTKFile type="Collection" version="0.1" byte_order="LittleEndian">',
        "  <Collection>",
    ]
    for index, state in enumerate(states):
        lines.append(
            f'    <DataSet timestep="{state.time:.9f}" group="" part="0" '
            f'file="vtk/frame-{index:03d}.vtk"/>'
        )
    lines.extend(("  </Collection>", "</VTKFile>"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_metrics_tex(path: Path, metrics: dict[str, float | int]) -> None:
    commands = [
        ("FrameCount", str(metrics["frames"])),
        ("FrameRate", str(metrics["fps"])),
        ("SubstepsPerFrame", str(metrics["substeps_per_frame"])),
        ("TimeStep", f'{float(metrics["time_step"]):.7f}'),
        ("SimulationDuration", f'{float(metrics["duration"]):.3f}'),
        ("CollisionCount", str(metrics["collision_count"])),
        ("InitialEnergy", f'{float(metrics["initial_energy"]):.4f}'),
        ("MaximumEnergy", f'{float(metrics["max_energy"]):.4f}'),
        ("FinalEnergy", f'{float(metrics["final_energy"]):.4f}'),
        ("MaximumPenetration", f'{float(metrics["max_penetration"]):.3e}'),
    ]
    path.write_text(
        "\n".join(f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in commands)
        + "\n",
        encoding="ascii",
    )


def validate_output_path(requested: Path) -> Path:
    """Accept only this project's canonical, non-symlinked results directory."""

    requested_absolute = Path(os.path.abspath(requested.expanduser()))
    if requested_absolute != CANONICAL_RESULTS_DIR:
        raise ValueError(
            "refusing --output outside the canonical results directory: "
            f"{requested_absolute}"
        )
    if requested_absolute.is_symlink():
        raise ValueError(
            "refusing a symlink at the canonical results directory: "
            f"{requested_absolute}"
        )
    if requested_absolute.exists() and not requested_absolute.is_dir():
        raise ValueError(
            "the canonical results directory must be absent or a directory: "
            f"{requested_absolute}"
        )
    return requested_absolute


def _remove_generated_path(path: Path) -> None:
    """Remove one allowlisted generated child without following symlinks."""

    if path.is_symlink():
        path.unlink()
        return
    if not path.exists():
        return
    if path.is_dir():
        if path.is_mount():
            raise ValueError(
                "refusing to clean a mount beneath the canonical results directory: "
                f"{path}"
            )
        for child in path.iterdir():
            _remove_generated_path(child)
        path.rmdir()
        return
    path.unlink()


def prepare_output(requested: Path) -> Path:
    """Create the canonical output and clear only known generated children."""

    output = validate_output_path(requested)
    output.mkdir(parents=True, exist_ok=True)
    for name in (*GENERATED_DIRECTORIES, *GENERATED_FILES):
        _remove_generated_path(output / name)
    return output


def build(output: Path) -> None:
    output = prepare_output(output)
    parameters = Parameters()
    states, metrics = simulate(parameters)
    frames = output / "frames"
    vtk = output / "vtk"
    frames.mkdir()
    vtk.mkdir()

    initial_energy = float(metrics["initial_energy"])
    for index, state in enumerate(states):
        render_frame(
            frames / f"frame-{index:03d}.png",
            state,
            states[: index + 1],
            parameters,
            mechanical_energy(state, parameters) / initial_energy,
        )
        write_vtk(vtk / f"frame-{index:03d}.vtk", state, parameters)

    write_pvd(output / "sequence.pvd", states)
    (output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    write_metrics_tex(output / "metrics.tex", metrics)

    if len(list(frames.glob("frame-*.png"))) != len(states):
        raise RuntimeError("PNG frame count does not match simulation state count")
    if len(list(vtk.glob("frame-*.vtk"))) != len(states):
        raise RuntimeError("VTK frame count does not match simulation state count")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=CANONICAL_RESULTS_DIR,
        help="artifact directory; only this project's canonical results/ is accepted",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_args()
    try:
        build(arguments.output)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(
        f"generated {FRAME_COUNT} deterministic simulation frames in "
        f"{CANONICAL_RESULTS_DIR}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
