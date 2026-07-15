"""Generate byte-reproducible diagrams and metrics for GAMES301."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import parameterization as p


def _fixture(size: int = 9):
    vertices = []
    for row in range(size):
        for column in range(size):
            x = column / (size - 1)
            y = row / (size - 1)
            if 0 < row < size - 1 and 0 < column < size - 1:
                x += 0.018 * math.sin(row * 1.7 + column * 0.3)
                y += 0.015 * math.cos(column * 1.4 - row * 0.2)
            z = 0.18 * math.sin(math.pi * x) * math.sin(math.pi * y)
            vertices.append((1.6 * x, y, z))
    faces = []
    for row in range(size - 1):
        for column in range(size - 1):
            lower = row * size + column
            if (row + column) % 2:
                faces.extend(((lower, lower + 1, lower + size), (lower + 1, lower + size + 1, lower + size)))
            else:
                faces.extend(((lower, lower + 1, lower + size + 1), (lower, lower + size + 1, lower + size)))
    return np.asarray(vertices, dtype=float), np.asarray(faces, dtype=int)


def _background(seed: int, width=800, height=420):
    y, x = np.mgrid[0:height, 0:width]
    rng = np.random.default_rng(seed)
    noise = rng.integers(-8, 9, size=(height, width, 1), dtype=np.int16)
    base = np.stack((20 + 26 * x / width, 28 + 28 * y / height, 48 + 42 * x / width), axis=-1)
    return Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8), mode="RGB")


def _draw_map(draw: ImageDraw.ImageDraw, uv, faces, panel, label):
    left, top, right, bottom = panel
    coordinates = np.asarray(uv, dtype=float)
    low, high = coordinates.min(axis=0), coordinates.max(axis=0)
    span = np.maximum(high - low, 1e-12)
    scale = min((right - left - 38) / span[0], (bottom - top - 60) / span[1])
    center = 0.5 * (low + high)
    panel_center = np.array([(left + right) / 2, (top + bottom + 20) / 2])
    pixels = (coordinates - center) * np.array([scale, -scale]) + panel_center
    draw.rounded_rectangle(panel, radius=15, fill=(9, 17, 32), outline=(67, 167, 205), width=2)
    draw.text((left + 16, top + 12), label, fill=(235, 246, 255))
    for index, face in enumerate(faces):
        polygon = [tuple(pixels[vertex]) for vertex in face]
        color = (30 + (index * 23) % 70, 92 + (index * 17) % 100, 145 + (index * 11) % 90)
        draw.polygon(polygon, fill=color)
        draw.line(polygon + [polygon[0]], fill=(135, 218, 236), width=1)
    return pixels


def _areas(uv, faces):
    first = uv[faces[:, 1]] - uv[faces[:, 0]]
    second = uv[faces[:, 2]] - uv[faces[:, 0]]
    return 0.5 * (first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0])


def _save_pair(path, seed, left_uv, right_uv, faces, left_label, right_label, footer):
    image = _background(seed)
    draw = ImageDraw.Draw(image)
    _draw_map(draw, left_uv, faces, (20, 20, 390, 370), left_label)
    _draw_map(draw, right_uv, faces, (410, 20, 780, 370), right_label)
    draw.text((24, 392), footer, fill=(255, 204, 104))
    image.save(path, format="PNG", compress_level=9, optimize=False)


def generate(output: Path):
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"refusing non-empty output directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    vertices, faces = _fixture()
    boundary = np.asarray(p.boundary_loop(faces), dtype=int)
    metrics = {}

    uniform = p.tutte_parameterize(vertices, faces, weights="uniform", boundary_shape="circle")
    floater = p.tutte_parameterize(vertices, faces, weights="floater", boundary_shape="circle")
    metrics["hw1"] = {
        "boundary_vertices": int(len(boundary)),
        "uniform_min_area": float(_areas(uniform, faces).min()),
        "floater_min_area": float(_areas(floater, faces).min()),
        "uniform_residual": float(p.harmonic_residual(vertices, faces, uniform, boundary)),
        "floater_residual": float(p.harmonic_residual(vertices, faces, floater, boundary)),
        "map_difference": float(np.linalg.norm(uniform - floater)),
    }
    _save_pair(
        output / "hw1.png", 301, uniform, floater, faces, "Uniform Tutte", "Floater mean-value",
        f"positive areas {metrics['hw1']['uniform_min_area']:.3e} / {metrics['hw1']['floater_min_area']:.3e}",
    )

    perturbed = uniform.copy()
    center = (len(vertices) - 1) // 2
    perturbed[center] += [0.18, -0.13]
    optimized_result = p.optimize_symmetric_dirichlet(vertices, faces, perturbed, max_iterations=80, gradient_tolerance=1e-8)
    optimized = np.asarray(optimized_result["uv"])
    history = np.asarray(optimized_result["energy_history"])
    metrics["hw2"] = {
        "method": str(optimized_result["method"]),
        "initial_energy": float(history[0]),
        "final_energy": float(history[-1]),
        "accepted_steps": int(len(history) - 1),
        "newton_steps": int(optimized_result["newton_steps"]),
        "minimum_area": float(_areas(optimized, faces).min()),
    }
    _save_pair(
        output / "hw2.png", 302, perturbed, optimized, faces, "Perturbed initialization", "Flip-free SD optimum",
        f"symmetric Dirichlet {history[0]:.4f} -> {history[-1]:.4f}; {len(history)-1} monotone steps",
    )

    free_result = p.free_boundary_parameterize(vertices, faces)
    free = np.asarray(free_result["uv"])
    free_distortion = p.conformal_distortion(vertices, faces, free)
    tutte_distortion = p.conformal_distortion(vertices, faces, uniform)
    metrics["hw3"] = {
        "pinned_vertices": int(free_result["pinned_vertex_count"]),
        "lscm_optimality_residual": float(free_result["lscm_residual"]),
        "mvc_residual": float(free_result["mvc_residual"]),
        "free_p90_distortion": float(np.percentile(free_distortion, 90)),
        "tutte_p90_distortion": float(np.percentile(tutte_distortion, 90)),
        "minimum_area": float(_areas(free, faces).min()),
    }
    _save_pair(
        output / "hw3.png", 303, uniform, free, faces, "Fixed circular boundary", "LSCM boundary + MVC",
        f"90th conformal stretch {metrics['hw3']['tutte_p90_distortion']:.4f} -> {metrics['hw3']['free_p90_distortion']:.4f}",
    )

    circle_result = p.boundary_first_flattening(vertices, faces, boundary_shape="circle")
    rectangle_result = p.boundary_first_flattening(vertices, faces, boundary_shape="rectangle")
    circle, rectangle = np.asarray(circle_result["uv"]), np.asarray(rectangle_result["uv"])
    metrics["hw4"] = {
        "circle_extension": str(circle_result["extension_method"]),
        "rectangle_extension": str(rectangle_result["extension_method"]),
        "circle_yamabe_residual": float(circle_result["yamabe_residual"]),
        "circle_closure_residual": float(circle_result["closure_residual"]),
        "circle_conjugate_energy": float(circle_result["conjugate_energy"]),
        "circle_hilbert_neumann_residual": float(circle_result["hilbert_neumann_residual"]),
        "rectangle_yamabe_residual": float(rectangle_result["yamabe_residual"]),
        "rectangle_closure_residual": float(rectangle_result["closure_residual"]),
        "rectangle_conjugate_energy": float(rectangle_result["conjugate_energy"]),
        "rectangle_harmonic_residual": float(rectangle_result["harmonic_residual"]),
        "circle_minimum_area": float(_areas(circle, faces).min()),
        "rectangle_minimum_area": float(_areas(rectangle, faces).min()),
    }
    _save_pair(
        output / "hw4.png", 304, circle, rectangle, faces, "BFF circle target", "BFF rectangle target",
        f"Yamabe residuals {metrics['hw4']['circle_yamabe_residual']:.2e} / {metrics['hw4']['rectangle_yamabe_residual']:.2e}",
    )

    (output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    generate(arguments.output.resolve())


if __name__ == "__main__":
    main()
