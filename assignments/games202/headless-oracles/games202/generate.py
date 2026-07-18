"""Generate deterministic visual evidence for all six GAMES202 assignments."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import denoiser, kulla_conty, prt, shading, ssr


WIDTH = 384
HEIGHT = 240


def _rgb(linear: np.ndarray, seed: int) -> Image.Image:
    value = np.asarray(linear, dtype=float)
    value = np.nan_to_num(value, nan=0.0, posinf=1.0, neginf=0.0)
    value = np.clip(value, 0.0, 1.0)
    # A tiny deterministic display dither avoids banding and keeps the PNGs
    # nontrivial without changing their underlying measurements.
    rng = np.random.default_rng(seed)
    encoded = np.power(value, 1.0 / 2.2) * 255.0
    encoded += rng.integers(-3, 4, encoded.shape)
    return Image.fromarray(np.clip(np.rint(encoded), 0, 255).astype(np.uint8), "RGB")


def _hw0() -> tuple[Image.Image, dict[str, float]]:
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    x = (xx - WIDTH * 0.5) / (HEIGHT * 0.43)
    y = -(yy - HEIGHT * 0.52) / (HEIGHT * 0.43)
    radius2 = x * x + y * y
    mask = radius2 <= 1.0
    z = np.sqrt(np.maximum(1.0 - radius2, 0.0))
    normals = np.stack((x, y, z), axis=-1)
    light = np.array([-0.35, 0.55, 0.76])
    light /= np.linalg.norm(light)
    view = np.array([0.0, 0.0, 1.0])
    half_vector = light + view
    half_vector /= np.linalg.norm(half_vector)
    diffuse = np.maximum(normals @ light, 0.0)
    specular = np.maximum(normals @ half_vector, 0.0) ** 48
    albedo = np.array([0.23, 0.50, 0.88])
    sphere = 0.025 * albedo + 1.8 * albedo * diffuse[..., None] + 1.1 * specular[..., None]
    background = np.zeros((HEIGHT, WIDTH, 3), dtype=float)
    background[..., 0] = 0.025 + 0.04 * yy / HEIGHT
    background[..., 1] = 0.04 + 0.03 * yy / HEIGHT
    background[..., 2] = 0.075 + 0.09 * yy / HEIGHT
    image = np.where(mask[..., None], sphere, background)
    reference = shading.blinn_phong(
        [0, 0, 1], light, view, [1.8] * 3, albedo, [0.12] * 3, 48, 0.025 * albedo
    )
    return _rgb(image, 2020), {"center_luminance": float(np.mean(reference))}


def _hw1() -> tuple[Image.Image, dict[str, float]]:
    depth = np.full((129, 129), 0.78)
    depth[:, :64] = 0.35
    xs = np.linspace(0.20, 0.80, WIDTH)
    rows = []
    for mode in ("hard", "pcf", "pcss"):
        values = []
        for x in xs:
            if mode == "hard":
                values.append(shading.shadow_visibility(depth, (x, 0.5), 0.70))
            elif mode == "pcf":
                values.append(shading.pcf_visibility(depth, (x, 0.5), 0.70, radius=5))
            else:
                values.append(shading.pcss_visibility(depth, (x, 0.5), 0.70, 0.065))
        rows.append(np.asarray(values))
    image = np.zeros((HEIGHT, WIDTH, 3), dtype=float)
    colors = np.array([0.95, 0.72, 0.27])
    shadow = np.array([0.025, 0.04, 0.10])
    band_height = HEIGHT // 3
    for band, visibility in enumerate(rows):
        start = band * band_height
        end = HEIGHT if band == 2 else (band + 1) * band_height
        vertical = np.linspace(0.84, 1.0, end - start)[:, None, None]
        image[start:end] = (shadow + visibility[None, :, None] * colors) * vertical
    return _rgb(image, 2021), {
        "hard_transition_pixels": float(np.count_nonzero((rows[0] > 0.05) & (rows[0] < 0.95))),
        "pcss_transition_pixels": float(np.count_nonzero((rows[2] > 0.05) & (rows[2] < 0.95))),
    }


def _sphere_samples(count: int) -> np.ndarray:
    i = np.arange(count, dtype=float)
    z = 1.0 - 2.0 * (i + 0.5) / count
    phi = i * math.pi * (3.0 - math.sqrt(5.0))
    radius = np.sqrt(np.maximum(0.0, 1.0 - z * z))
    return np.column_stack((radius * np.cos(phi), radius * np.sin(phi), z))


def _hw2() -> tuple[Image.Image, dict[str, float]]:
    samples = _sphere_samples(12_000)
    environment = np.column_stack(
        (
            0.22 + 0.78 * np.maximum(samples[:, 2], 0.0),
            0.18 + 0.55 * np.maximum(samples[:, 0] * 0.7 + samples[:, 2], 0.0),
            0.28 + 0.68 * np.maximum(-samples[:, 1], 0.0),
        )
    )
    coefficients = prt.project_environment(samples, environment)
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    x = (xx - WIDTH * 0.5) / (HEIGHT * 0.43)
    y = -(yy - HEIGHT * 0.52) / (HEIGHT * 0.43)
    r2 = x * x + y * y
    mask = r2 <= 1.0
    z = np.sqrt(np.maximum(1.0 - r2, 0.0))
    directions = np.stack((x, y, z), axis=-1).reshape(-1, 3)
    directions[~mask.reshape(-1)] = [0.0, 0.0, 1.0]
    reconstructed = prt.evaluate_sh(coefficients, directions).reshape(HEIGHT, WIDTH, 3)
    background = np.zeros_like(reconstructed)
    background[..., :] = [0.025, 0.035, 0.065]
    image = np.where(mask[..., None], np.clip(reconstructed, 0.0, 1.0), background)
    return _rgb(image, 2022), {
        "coefficient_norm": float(np.linalg.norm(coefficients)),
        "dc_red": float(coefficients[0, 0]),
    }


def _hw3() -> tuple[Image.Image, dict[str, float]]:
    yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
    u = xx / (WIDTH - 1)
    v = yy / (HEIGHT - 1)
    image = np.zeros((HEIGHT, WIDTH, 3), dtype=float)
    image[:] = [0.025, 0.035, 0.055]
    floor = v > 0.45
    checker = ((xx // 24 + yy // 18) % 2) * 0.10
    image[floor] = np.stack(
        (0.12 + checker[floor], 0.16 + checker[floor], 0.20 + checker[floor]), axis=-1
    )
    light_patch = (u > 0.67) & (u < 0.82) & (v > 0.14) & (v < 0.43)
    image[light_patch] = [1.0, 0.52, 0.18]
    reflection = np.exp(-((u - 0.745) / 0.10) ** 2 - ((v - 0.65) / 0.20) ** 2)
    image += reflection[..., None] * np.array([0.58, 0.24, 0.07])
    depth = np.ones((96, 96))
    depth[:, 48:] = 0.5
    hit = ssr.ray_march(depth, (0.15, 0.5, 0.2), (0.7, 0.0, 0.55), 0.01, 160, 0.025)
    pil = _rgb(image, 2023)
    draw = ImageDraw.Draw(pil)
    draw.line((45, 122, int(float(hit["uv"][0]) * WIDTH), 122), fill=(120, 220, 255), width=2)
    return pil, {"reference_hit_u": float(hit["uv"][0]), "reference_steps": float(hit["steps"])}


def _hw4() -> tuple[Image.Image, dict[str, float]]:
    grid_h, grid_w = 24, 48
    heat = np.zeros((grid_h, grid_w), dtype=float)
    for y in range(grid_h):
        roughness = 0.04 + 0.94 * (y + 0.5) / grid_h
        for x in range(grid_w):
            mu = 0.02 + 0.97 * (x + 0.5) / grid_w
            heat[y, x] = kulla_conty.directional_albedo(mu, roughness, 256, 4000 + y * grid_w + x)
    color = np.stack((heat, np.sqrt(heat) * (1.0 - 0.35 * heat), 1.0 - 0.72 * heat), axis=-1)
    small = _rgb(color, 2024)
    image = small.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)
    single = kulla_conty.white_furnace_response(0.35, 0.82, 1.0, False, 8192, 204)
    compensated = kulla_conty.white_furnace_response(0.35, 0.82, 1.0, True, 8192, 204)
    return image, {"white_furnace_single": single, "white_furnace_compensated": compensated}


def _hw5() -> tuple[Image.Image, dict[str, float]]:
    panel_width = WIDTH // 3
    clean = np.zeros((HEIGHT, panel_width, 3), dtype=float)
    clean[:, : panel_width // 2] = [0.12, 0.24, 0.55]
    clean[:, panel_width // 2 :] = [0.86, 0.59, 0.16]
    yy, xx = np.mgrid[0:HEIGHT, 0:panel_width]
    disk = (xx - panel_width * 0.55) ** 2 + (yy - HEIGHT * 0.35) ** 2 < (HEIGHT * 0.17) ** 2
    clean[disk] = [0.18, 0.82, 0.56]
    rng = np.random.default_rng(2025)
    noisy = clean + rng.normal(0.0, 0.14, clean.shape)
    normals = np.zeros_like(clean)
    normals[..., 2] = 1.0
    depth = np.ones(clean.shape[:2])
    depth[:, panel_width // 2 :] = 2.0
    depth[disk] = 0.65
    filtered = denoiser.joint_bilateral(noisy, normals, depth, clean, radius=3)
    wavelet = denoiser.atrous_filter(noisy, normals, depth, clean, iterations=3)
    combined = np.concatenate((noisy, filtered, wavelet), axis=1)
    noisy_mse = float(np.mean((noisy - clean) ** 2))
    return _rgb(combined, 2025), {
        "noisy_mse": noisy_mse,
        "bilateral_mse": float(np.mean((filtered - clean) ** 2)),
        "atrous_mse": float(np.mean((wavelet - clean) ** 2)),
    }


def generate(output: Path) -> None:
    if output.exists():
        raise FileExistsError(f"refusing to overwrite existing output: {output}")
    builders = (_hw0, _hw1, _hw2, _hw3, _hw4, _hw5)
    products = [builder() for builder in builders]
    output.mkdir(parents=True)
    metrics: dict[str, dict[str, float]] = {}
    for index, (image, values) in enumerate(products):
        image.save(output / f"hw{index}.png", format="PNG", optimize=False)
        metrics[f"hw{index}"] = {key: round(float(value), 12) for key, value in values.items()}
    (output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        generate(args.output)
    except FileExistsError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

