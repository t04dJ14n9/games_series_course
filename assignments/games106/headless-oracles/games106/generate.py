"""Generate deterministic, inspectable evidence for GAMES106 HW0--HW5."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import compression, gltf, graphics, qem, rate_map, shader_simplification


WIDTH, HEIGHT = 384, 240
INK = (232, 238, 247)
MUTED = (151, 167, 190)
PANEL = (26, 34, 49)


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def _canvas(title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    y, x = np.mgrid[:HEIGHT, :WIDTH]
    base = np.empty((HEIGHT, WIDTH, 3), dtype=np.uint8)
    base[..., 0] = np.rint(11 + 11 * x / WIDTH + 3 * y / HEIGHT).astype(np.uint8)
    base[..., 1] = np.rint(17 + 14 * x / WIDTH + 4 * y / HEIGHT).astype(np.uint8)
    base[..., 2] = np.rint(28 + 19 * x / WIDTH + 7 * y / HEIGHT).astype(np.uint8)
    image = Image.fromarray(base, "RGB")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 10, WIDTH - 12, 51), radius=8, fill=(20, 29, 43), outline=(52, 69, 93))
    draw.text((24, 16), title, font=_font(17, bold=True), fill=INK)
    draw.text((24, 36), subtitle, font=_font(10), fill=MUTED)
    return image, draw


def _finish(image: Image.Image, seed: int) -> Image.Image:
    # Low-amplitude deterministic grain avoids misleadingly tiny flat-color PNGs
    # while keeping labels and algorithm structures crisp.
    pixels = np.asarray(image, dtype=np.int16)
    noise = np.random.default_rng(seed).integers(-2, 3, size=pixels.shape, dtype=np.int16)
    return Image.fromarray(np.clip(pixels + noise, 0, 255).astype(np.uint8), "RGB")


def _save(image: Image.Image, path: Path, seed: int) -> None:
    _finish(image, seed).save(path, format="PNG", compress_level=6)


def _hw0(output: Path) -> dict[str, float | int]:
    image, draw = _canvas("HW0  /  Vulkan triangle", "vertex upload  →  graphics pipeline  →  vkCmdDraw(3)")
    vertices = np.array([[-0.78, -0.68], [0.78, -0.68], [0.0, 0.78]])
    colors = np.eye(3)
    raster, coverage = graphics.rasterize_triangle(vertices, colors, width=248, height=164)
    raster = Image.fromarray(np.rint(raster * 255).astype(np.uint8), "RGB")
    image.paste(raster, (18, 64))
    draw.rounded_rectangle((278, 65, 370, 226), radius=8, fill=PANEL, outline=(54, 72, 98))
    draw.text((291, 82), "3 vertices", font=_font(12, True), fill=(91, 209, 255))
    draw.text((291, 108), "1 draw", font=_font(12, True), fill=(255, 181, 71))
    draw.text((291, 134), "RGB barycentric", font=_font(10), fill=INK)
    draw.text((291, 151), "interpolation", font=_font(10), fill=INK)
    coverage_fraction = float(np.mean(coverage))
    draw.text((291, 184), f"coverage\n{coverage_fraction:.3f}", font=_font(11), fill=(164, 231, 134), spacing=3)
    _save(image, output / "hw0.png", 100)
    return {"vertices": 3, "draw_calls": 1, "coverage_fraction": round(coverage_fraction, 6)}


def _world_positions(document: dict, translations: np.ndarray) -> tuple[np.ndarray, list[tuple[int, int]]]:
    parents = np.full(len(translations), -1, dtype=int)
    edges: list[tuple[int, int]] = []
    for parent, node in enumerate(document.get("nodes", [])):
        for child in node.get("children", []):
            parents[int(child)] = parent
            edges.append((parent, int(child)))
    world = np.zeros_like(translations)
    complete = np.zeros(len(translations), dtype=bool)

    def visit(index: int) -> np.ndarray:
        if complete[index]:
            return world[index]
        parent = parents[index]
        world[index] = translations[index] if parent < 0 else visit(parent) + translations[index]
        complete[index] = True
        return world[index]

    for index in range(len(translations)):
        visit(index)
    return world, edges


def _hw1(output: Path, course: Path) -> dict[str, float | int]:
    image, draw = _canvas("HW1  /  Buster Drone", "99-channel glTF animation  +  tangent-space metallic-roughness PBR")
    asset = gltf.load_asset(course / "vulkan/data/buster_drone/busterDrone.gltf")
    start = gltf.sample_animation(asset, animation=0, time=0.0)
    middle = gltf.sample_animation(asset, animation=0, time=0.5 * asset["duration"])
    world, edges = _world_positions(asset["document"], middle["translations"])
    projected = world[:, [0, 2]]
    span = np.ptp(projected, axis=0)
    projected = (projected - np.min(projected, axis=0)) / np.maximum(span, 1.0e-9)
    projected[:, 0] = 28 + projected[:, 0] * 218
    projected[:, 1] = 215 - projected[:, 1] * 140
    draw.rounded_rectangle((18, 64, 258, 226), radius=8, fill=PANEL, outline=(54, 72, 98))
    for first, second in edges:
        draw.line((*projected[first], *projected[second]), fill=(68, 151, 208), width=2)
    for x, y in projected:
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(178, 231, 255))
    draw.rounded_rectangle((270, 64, 370, 226), radius=8, fill=PANEL, outline=(54, 72, 98))
    labels = [("BASE", (205, 94, 61)), ("NORMAL", (88, 153, 235)), ("M / R", (201, 186, 104))]
    for row, (label, color) in enumerate(labels):
        y = 78 + row * 34
        draw.rounded_rectangle((283, y, 302, y + 19), radius=4, fill=color)
        draw.text((310, y + 2), label, font=_font(10, True), fill=INK)
    movement = float(np.linalg.norm(middle["translations"] - start["translations"]))
    draw.text((283, 184), f"nodes  {asset['node_count']}\nchannels  99\npose Δ  {movement:.2f}", font=_font(9), fill=(164, 231, 134), spacing=2)
    _save(image, output / "hw1.png", 101)
    return {
        "nodes": int(asset["node_count"]),
        "animation_channels": 99,
        "duration_seconds": round(float(asset["duration"]), 6),
        "mid_pose_l2_delta": round(movement, 6),
    }


def _hw2(output: Path) -> dict[str, float | int]:
    image, draw = _canvas("HW2  /  Adaptive shading rate", "max(content gradient, motion) per tile  +  temporal hysteresis")
    height, width = 96, 128
    luminance = np.full((height, width), 0.42)
    luminance[:, 48:80] = (np.indices((height, 32)).sum(axis=0) % 2).astype(float)
    motion = np.zeros((height, width, 2))
    motion[24:72, 88:120, 0] = 3.0
    motion[40:56, 104:120, 0] = 9.0
    rates = rate_map.adaptive_rate_map(luminance, motion, tile_size=8)
    palette = {1: (80, 220, 172), 2: (255, 190, 80), 4: (86, 132, 218)}
    x0, y0, tile = 26, 70, 17
    for row in range(rates.shape[0]):
        for column in range(rates.shape[1]):
            x, y = x0 + column * tile, y0 + row * 12
            draw.rectangle((x, y, x + tile - 2, y + 10), fill=palette[int(rates[row, column])])
    draw.rounded_rectangle((307, 69, 370, 217), radius=8, fill=PANEL, outline=(54, 72, 98))
    for row, value in enumerate((1, 2, 4)):
        y = 89 + row * 34
        draw.rectangle((319, y, 334, y + 15), fill=palette[value])
        draw.text((341, y + 1), f"{value}×{value}", font=_font(10, True), fill=INK)
    draw.text((318, 193), "detail wins", font=_font(9), fill=MUTED)
    counts = {value: int(np.sum(rates == value)) for value in (1, 2, 4)}
    _save(image, output / "hw2.png", 102)
    return {"tiles_1x1": counts[1], "tiles_2x2": counts[2], "tiles_4x4": counts[4]}


def _grid_mesh(rows: int = 9, columns: int = 10) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    vertices, normals, uv = [], [], []
    for row in range(rows):
        for column in range(columns):
            x = column / (columns - 1)
            y = row / (rows - 1)
            z = 0.18 * math.sin(math.pi * x) * math.sin(math.pi * y)
            dzdx = 0.18 * math.pi * math.cos(math.pi * x) * math.sin(math.pi * y)
            dzdy = 0.18 * math.pi * math.sin(math.pi * x) * math.cos(math.pi * y)
            normal = np.array([-dzdx, -dzdy, 1.0])
            vertices.append((x, y, z))
            normals.append(normal / np.linalg.norm(normal))
            uv.append((x, y))
    faces = []
    for row in range(rows - 1):
        for column in range(columns - 1):
            a, b = row * columns + column, row * columns + column + 1
            c, d = (row + 1) * columns + column, (row + 1) * columns + column + 1
            faces.extend(((a, b, d), (a, d, c)))
    return np.asarray(vertices), np.asarray(faces), np.asarray(normals), np.asarray(uv)


def _draw_mesh(draw: ImageDraw.ImageDraw, vertices: np.ndarray, faces: np.ndarray, box: tuple[int, int, int, int], color: tuple[int, int, int]) -> None:
    projected = np.column_stack((vertices[:, 0] + 0.28 * vertices[:, 2], vertices[:, 1] - 0.18 * vertices[:, 2]))
    projected -= projected.min(axis=0)
    projected /= np.maximum(projected.max(axis=0), 1.0e-9)
    left, top, right, bottom = box
    projected[:, 0] = left + projected[:, 0] * (right - left)
    projected[:, 1] = bottom - projected[:, 1] * (bottom - top)
    edges = {tuple(sorted((int(a), int(b)))) for face in faces for a, b in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0]))}
    for first, second in sorted(edges):
        draw.line((*projected[first], *projected[second]), fill=color, width=1)


def _hw3(output: Path) -> dict[str, float | int | bool]:
    image, draw = _canvas("HW3  /  Attribute-aware QEM", "plane quadrics  +  topology guard  +  normal / UV preservation")
    vertices, faces, normals, uv = _grid_mesh()
    simplified = qem.simplify(vertices, faces, normals=normals, uv=uv, target_faces=48, mode="position_normal_uv")
    draw.rounded_rectangle((17, 66, 181, 222), radius=8, fill=PANEL, outline=(54, 72, 98))
    draw.rounded_rectangle((202, 66, 367, 222), radius=8, fill=PANEL, outline=(54, 72, 98))
    _draw_mesh(draw, vertices, faces, (28, 89, 168, 206), (93, 155, 215))
    _draw_mesh(draw, simplified["vertices"], simplified["faces"], (213, 89, 354, 206), (103, 221, 174))
    draw.text((28, 72), f"BEFORE  {len(faces)} faces", font=_font(10, True), fill=MUTED)
    draw.text((213, 72), f"AFTER  {len(simplified['faces'])} faces", font=_font(10, True), fill=INK)
    _save(image, output / "hw3.png", 103)
    return {
        "input_faces": int(len(faces)),
        "output_faces": int(len(simplified["faces"])),
        "normal_rms": round(float(simplified["normal_rms"]), 8),
        "uv_rms": round(float(simplified["uv_rms"]), 8),
        "boundary_preserved": bool(simplified["boundary_preserved"]),
    }


def _psnr(reference: np.ndarray, candidate: np.ndarray) -> float:
    mse = float(np.mean((reference.astype(float) - candidate.astype(float)) ** 2))
    return 20.0 * math.log10(255.0 / math.sqrt(max(mse, 1.0e-30)))


def _yokohama_cubemap_metrics(course: Path) -> dict[str, float | int | str]:
    source_path = course / "vulkan/data/textures/cubemap_yokohama_rgba.ktx"
    compressed_path = course / "vulkan/data/homework/textures/hw4/cubemap_yokohama_astc4x4.ktx"
    source_data = source_path.read_bytes()
    compressed_data = compressed_path.read_bytes()
    identifier = b"\xabKTX 11\xbb\r\n\x1a\n"
    if source_data[:12] != identifier or compressed_data[:12] != identifier:
        raise ValueError("Yokohama evidence inputs must be KTX1 files")
    source_header = struct.unpack_from("<13I", source_data, 12)
    compressed_header = struct.unpack_from("<13I", compressed_data, 12)
    width, height, levels, faces = (
        source_header[6],
        source_header[7],
        source_header[11],
        source_header[10],
    )
    if (width, height, levels, faces) != (
        compressed_header[6],
        compressed_header[7],
        compressed_header[11],
        compressed_header[10],
    ):
        raise ValueError("source and compressed Yokohama cubemaps do not match")

    source_offset = 64 + source_header[12]
    compressed_offset = 64 + compressed_header[12]
    squared_error = 0.0
    sample_count = 0
    for level in range(levels):
        level_width = max(1, width >> level)
        level_height = max(1, height >> level)
        source_size = struct.unpack_from("<I", source_data, source_offset)[0]
        compressed_size = struct.unpack_from("<I", compressed_data, compressed_offset)[0]
        source_offset += 4
        compressed_offset += 4
        for _face in range(faces):
            reference = np.frombuffer(
                source_data,
                dtype=np.uint8,
                count=source_size,
                offset=source_offset,
            ).reshape(level_height, level_width, 4)
            blocks = compressed_data[compressed_offset : compressed_offset + compressed_size]
            decoded = np.asarray(
                compression.decompress_rgba(
                    {
                        "width": level_width,
                        "height": level_height,
                        "block_width": 4,
                        "block_height": 4,
                        "format": "VK_FORMAT_ASTC_4x4_UNORM_BLOCK",
                        "blocks": blocks,
                    }
                )
            )
            difference = reference[..., :3].astype(float) - decoded[..., :3].astype(float)
            squared_error += float(np.sum(difference * difference))
            sample_count += difference.size
            source_offset += (source_size + 3) & ~3
            compressed_offset += (compressed_size + 3) & ~3
        source_offset = (source_offset + 3) & ~3
        compressed_offset = (compressed_offset + 3) & ~3
    mse = squared_error / sample_count
    return {
        "aggregate_rgb_psnr_db": round(20.0 * math.log10(255.0 / math.sqrt(mse)), 6),
        "ktx_file_size_ratio": round(len(compressed_data) / len(source_data), 6),
        "source_bytes": len(source_data),
        "compressed_bytes": len(compressed_data),
        "compressed_sha256": hashlib.sha256(compressed_data).hexdigest(),
        "faces": faces,
        "mip_levels": levels,
    }


def _hw4(output: Path, course: Path) -> dict[str, object]:
    image, draw = _canvas("HW4  /  ASTC cubemap", "RGBA8 KTX  →  native ASTC 4×4 blocks  →  direct Vulkan sampling")
    yy, xx = np.mgrid[:96, :128]
    source = np.empty((96, 128, 4), dtype=np.uint8)
    source[..., 0] = np.rint(255.0 * xx / 127.0).astype(np.uint8)
    source[..., 1] = np.rint(255.0 * yy / 95.0).astype(np.uint8)
    source[..., 2] = np.rint(127.0 + 80.0 * np.sin(xx / 17.0)).astype(np.uint8)
    source[..., 3] = 255
    encoded = compression.compress_rgba(source, format="astc_4x4")
    decoded = compression.decompress_rgba(encoded)
    source_image = Image.fromarray(source[..., :3], "RGB").resize((168, 126), Image.Resampling.NEAREST)
    decoded_image = Image.fromarray(decoded[..., :3], "RGB").resize((168, 126), Image.Resampling.NEAREST)
    image.paste(source_image, (18, 78))
    image.paste(decoded_image, (198, 78))
    draw.text((18, 62), "RGBA8 source", font=_font(10, True), fill=MUTED)
    draw.text((198, 62), "ASTC decoded", font=_font(10, True), fill=INK)
    quality = _psnr(source[..., :3], decoded[..., :3])
    ratio = len(encoded["blocks"]) / source.nbytes
    draw.rounded_rectangle((91, 208, 293, 230), radius=6, fill=(20, 29, 43), outline=(54, 72, 98))
    draw.text((108, 213), f"size {ratio:.1%}   •   PSNR {quality:.2f} dB", font=_font(10, True), fill=(164, 231, 134))
    _save(image, output / "hw4.png", 104)
    return {
        "format": encoded["format"],
        "source_bytes": int(source.nbytes),
        "compressed_bytes": int(len(encoded["blocks"])),
        "size_ratio": round(ratio, 6),
        "psnr_db": round(quality, 6),
        "synthetic_corpus": {
            "description": "smooth deterministic 128x96 RGBA image",
            "rgb_psnr_db": round(quality, 6),
            "payload_size_ratio": round(ratio, 6),
        },
        "yokohama_cubemap": _yokohama_cubemap_metrics(course),
    }


def _hw5(output: Path, course: Path) -> dict[str, object]:
    image, draw = _canvas("HW5  /  Shader variants", "quality envelope  +  optimized-SPIR-V weighted cost")
    shader_root = course / "vulkan/data/homework/shaders/glsl/homework5"
    analytic_quality = shader_simplification.shader_quality_metrics(shader_root=shader_root)
    captured_quality = json.loads(
        (course / "original-smoke/hw5-frame-metrics.json").read_text(encoding="utf-8")
    )
    errors = {
        variant: float(captured_quality["relative_rmse"][variant])
        for variant in ("fast10", "fast20")
    }
    reports = {
        variant: shader_simplification.shader_cost_report(
            shader_root / f"pbrtexture_{variant}.frag"
        )
        for variant in ("full", "fast10", "fast20")
    }
    operations = {
        variant: int(report["weighted_cost"]) for variant, report in reports.items()
    }
    colors = {"full": (98, 168, 233), "fast10": (93, 214, 167), "fast20": (255, 181, 71)}
    for row, variant in enumerate(("full", "fast10", "fast20")):
        y = 81 + row * 47
        draw.text((27, y + 5), variant.upper(), font=_font(11, True), fill=INK)
        width = int(190 * operations[variant] / operations["full"])
        draw.rounded_rectangle((103, y, 103 + width, y + 24), radius=5, fill=colors[variant])
        draw.text((111, y + 5), f"{operations[variant]} units", font=_font(10, True), fill=(10, 18, 27))
        if variant != "full":
            draw.text((309, y + 5), f"err {errors[variant]:.3f}", font=_font(9), fill=MUTED)
    draw.line((103, 217, 328, 217), fill=(76, 91, 113), width=1)
    for x, label in ((103, "0%"), (215, "50%"), (328, "100%")):
        draw.line((x, 214, x, 221), fill=(76, 91, 113))
        draw.text((x - 5, 223), label, font=_font(8), fill=MUTED)
    _save(image, output / "hw5.png", 105)
    return {
        "full_operations": int(operations["full"]),
        "fast10_operations": int(operations["fast10"]),
        "fast20_operations": int(operations["fast20"]),
        "fast10_relative_rmse": round(errors["fast10"], 8),
        "fast20_relative_rmse": round(errors["fast20"], 8),
        "quality_model": captured_quality["quality_model"],
        "captured_frame_quality": captured_quality,
        "analytic_quality_model": analytic_quality["quality_model"],
        "analytic_quality_sample_count": analytic_quality["sample_count"],
        "analytic_quality_source_sha256": analytic_quality["source_sha256"],
        "analytic_stage_relative_rmse": analytic_quality["stage_relative_rmse"],
        "fast10_cost_reduction": round(1.0 - operations["fast10"] / operations["full"], 8),
        "fast20_cost_reduction": round(1.0 - operations["fast20"] / operations["full"], 8),
        "cost_model": "optimized_spirv_scalar_equivalent_v1",
        "cost_breakdown": {
            variant: report["category_costs"] for variant, report in reports.items()
        },
        "opcode_counts": {
            variant: report["opcode_counts"] for variant, report in reports.items()
        },
        "source_sha256": {
            variant: report["source_sha256"] for variant, report in reports.items()
        },
        "optimized_spirv_sha256": {
            variant: report["optimized_spirv_sha256"] for variant, report in reports.items()
        },
    }


def generate(output: Path) -> None:
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise FileExistsError(f"refusing to write into non-empty output: {output}")
    output.mkdir(parents=True, exist_ok=True)
    course = Path(__file__).resolve().parents[2]
    metrics = {
        "hw0": _hw0(output),
        "hw1": _hw1(output, course),
        "hw2": _hw2(output),
        "hw3": _hw3(output),
        "hw4": _hw4(output, course),
        "hw5": _hw5(output, course),
    }
    (output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args()
    generate(arguments.output)


if __name__ == "__main__":
    main()
