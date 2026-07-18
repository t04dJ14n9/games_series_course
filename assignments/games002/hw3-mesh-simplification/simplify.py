#!/usr/bin/env python3
"""Deterministically simplify and render the Stanford bunny.

The implementation deliberately uses only the Python standard library.  It
reads the archived ASCII PLY directly, applies uniform vertex clustering at
two resolutions, writes compact triangle-only OBJ files, and software-renders
the results to PNG.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import struct
import tarfile
import zlib


BUNNY_MEMBER = "bunny/reconstruction/bun_zipper.ply"
LOW_GRID = 9
HIGH_GRID = 26
LOW_BAND = (100, 1_000)
HIGH_BAND = (1_000, 10_000)
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class Mesh:
    vertices: tuple[tuple[float, float, float], ...]
    faces: tuple[tuple[int, int, int], ...]


def read_bunny(source: Path) -> Mesh:
    """Read the canonical Stanford bunny reconstruction without extracting it."""

    if not source.is_file():
        raise FileNotFoundError(f"bunny archive not found: {source}")
    with tarfile.open(source, "r:gz") as archive:
        member = archive.getmember(BUNNY_MEMBER)
        extracted = archive.extractfile(member)
        if extracted is None:
            raise ValueError(f"archive member is not a regular file: {BUNNY_MEMBER}")
        lines = extracted.read().decode("ascii").splitlines()

    vertex_count = 0
    face_count = 0
    header_end = None
    for index, line in enumerate(lines):
        if line == "format ascii 1.0":
            continue
        if line.startswith("element vertex "):
            vertex_count = int(line.rsplit(" ", 1)[1])
        elif line.startswith("element face "):
            face_count = int(line.rsplit(" ", 1)[1])
        elif line == "end_header":
            header_end = index + 1
            break
    if header_end is None or vertex_count <= 0 or face_count <= 0:
        raise ValueError("invalid or unsupported PLY header")

    vertices = tuple(
        tuple(map(float, lines[header_end + index].split()[:3]))
        for index in range(vertex_count)
    )
    face_start = header_end + vertex_count
    faces: list[tuple[int, int, int]] = []
    for index in range(face_count):
        fields = [int(value) for value in lines[face_start + index].split()]
        size, polygon = fields[0], fields[1:]
        if len(polygon) != size or size < 3:
            raise ValueError(f"invalid PLY face {index}")
        for corner in range(1, size - 1):
            faces.append((polygon[0], polygon[corner], polygon[corner + 1]))
    mesh = Mesh(vertices, tuple(faces))
    validate_mesh(mesh)
    return mesh


def read_obj(source: Path) -> Mesh:
    """Read a triangle/polygon OBJ used as the public-clone fallback input."""

    if not source.is_file():
        raise FileNotFoundError(f"OBJ source not found: {source}")
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    for line_number, raw_line in enumerate(
        source.read_text(encoding="utf-8").splitlines(), start=1
    ):
        fields = raw_line.split()
        if not fields or fields[0].startswith("#"):
            continue
        if fields[0] == "v":
            if len(fields) < 4:
                raise ValueError(f"invalid OBJ vertex at line {line_number}")
            vertices.append(tuple(float(value) for value in fields[1:4]))
        elif fields[0] == "f":
            if len(fields) < 4:
                raise ValueError(f"invalid OBJ face at line {line_number}")
            polygon: list[int] = []
            for token in fields[1:]:
                raw_index = int(token.split("/", 1)[0])
                index = raw_index - 1 if raw_index > 0 else len(vertices) + raw_index
                if not 0 <= index < len(vertices):
                    raise ValueError(f"OBJ index out of range at line {line_number}")
                polygon.append(index)
            for corner in range(1, len(polygon) - 1):
                faces.append((polygon[0], polygon[corner], polygon[corner + 1]))
    mesh = Mesh(tuple(vertices), tuple(faces))
    validate_mesh(mesh)
    return mesh


def read_source(source: Path) -> Mesh:
    """Read either the canonical raw archive or the bundled OBJ fallback."""

    return read_obj(source) if source.suffix.lower() == ".obj" else read_bunny(source)


def validate_mesh(mesh: Mesh) -> None:
    if not mesh.vertices or not mesh.faces:
        raise ValueError("mesh must contain vertices and faces")
    vertex_count = len(mesh.vertices)
    for face in mesh.faces:
        if len(set(face)) != 3 or any(index < 0 or index >= vertex_count for index in face):
            raise ValueError(f"invalid triangle: {face}")


def _triangle_area_squared(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    c: tuple[float, float, float],
) -> float:
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    return sum(component * component for component in cross)


def vertex_cluster(mesh: Mesh, resolution: int) -> Mesh:
    """Simplify *mesh* by averaging vertices in a uniform 3-D grid."""

    if resolution < 2:
        raise ValueError("grid resolution must be at least two")
    minimum = tuple(min(vertex[axis] for vertex in mesh.vertices) for axis in range(3))
    maximum = tuple(max(vertex[axis] for vertex in mesh.vertices) for axis in range(3))
    span = tuple(maximum[axis] - minimum[axis] for axis in range(3))
    if any(length <= 0 for length in span):
        raise ValueError("mesh bounding box must have positive volume")

    keys: list[tuple[int, int, int]] = []
    accumulators: dict[tuple[int, int, int], list[float]] = {}
    for vertex in mesh.vertices:
        key = tuple(
            min(
                resolution - 1,
                int((vertex[axis] - minimum[axis]) / span[axis] * resolution),
            )
            for axis in range(3)
        )
        keys.append(key)
        accumulator = accumulators.setdefault(key, [0.0, 0.0, 0.0, 0.0])
        accumulator[0] += vertex[0]
        accumulator[1] += vertex[1]
        accumulator[2] += vertex[2]
        accumulator[3] += 1.0

    ordered_keys = sorted(accumulators)
    cluster_index = {key: index for index, key in enumerate(ordered_keys)}
    clustered_vertices = tuple(
        (
            accumulators[key][0] / accumulators[key][3],
            accumulators[key][1] / accumulators[key][3],
            accumulators[key][2] / accumulators[key][3],
        )
        for key in ordered_keys
    )
    old_to_cluster = tuple(cluster_index[key] for key in keys)

    faces: list[tuple[int, int, int]] = []
    seen: set[tuple[int, int, int]] = set()
    for source_face in mesh.faces:
        face = tuple(old_to_cluster[index] for index in source_face)
        canonical = tuple(sorted(face))
        if len(set(face)) != 3 or canonical in seen:
            continue
        a, b, c = (clustered_vertices[index] for index in face)
        if _triangle_area_squared(a, b, c) <= 1e-24:
            continue
        seen.add(canonical)
        faces.append(face)

    used = sorted({index for face in faces for index in face})
    compact_index = {old: new for new, old in enumerate(used)}
    simplified = Mesh(
        tuple(clustered_vertices[index] for index in used),
        tuple(tuple(compact_index[index] for index in face) for face in faces),
    )
    validate_mesh(simplified)
    return simplified


def write_obj(mesh: Mesh, destination: Path, label: str) -> None:
    lines = [
        "# Stanford bunny simplified by deterministic vertex clustering",
        f"# {label}: {len(mesh.vertices)} vertices, {len(mesh.faces)} faces",
    ]
    lines.extend(f"v {x:.9g} {y:.9g} {z:.9g}" for x, y, z in mesh.vertices)
    lines.extend(f"f {a + 1} {b + 1} {c + 1}" for a, b, c in mesh.faces)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _rotated_vertices(mesh: Mesh) -> list[tuple[float, float, float]]:
    center = tuple(
        (min(vertex[axis] for vertex in mesh.vertices)
         + max(vertex[axis] for vertex in mesh.vertices))
        / 2.0
        for axis in range(3)
    )
    yaw = math.radians(-24.0)
    pitch = math.radians(12.0)
    rotated = []
    for vertex in mesh.vertices:
        x, y, z = (vertex[axis] - center[axis] for axis in range(3))
        x1 = math.cos(yaw) * x + math.sin(yaw) * z
        z1 = -math.sin(yaw) * x + math.cos(yaw) * z
        y2 = math.cos(pitch) * y - math.sin(pitch) * z1
        z2 = math.sin(pitch) * y + math.cos(pitch) * z1
        rotated.append((x1, y2, z2))
    return rotated


def _paint_triangle(
    pixels: bytearray,
    width: int,
    height: int,
    points: tuple[tuple[float, float], tuple[float, float], tuple[float, float]],
    color: tuple[int, int, int],
) -> None:
    (x0, y0), (x1, y1), (x2, y2) = points
    minimum_x = max(0, math.floor(min(x0, x1, x2)))
    maximum_x = min(width - 1, math.ceil(max(x0, x1, x2)))
    minimum_y = max(0, math.floor(min(y0, y1, y2)))
    maximum_y = min(height - 1, math.ceil(max(y0, y1, y2)))
    area = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
    if abs(area) < 1e-12:
        return
    positive = area > 0
    for y in range(minimum_y, maximum_y + 1):
        py = y + 0.5
        for x in range(minimum_x, maximum_x + 1):
            px = x + 0.5
            edge0 = (x1 - x0) * (py - y0) - (y1 - y0) * (px - x0)
            edge1 = (x2 - x1) * (py - y1) - (y2 - y1) * (px - x1)
            edge2 = (x0 - x2) * (py - y2) - (y0 - y2) * (px - x2)
            inside = edge0 >= 0 and edge1 >= 0 and edge2 >= 0
            if not positive:
                inside = edge0 <= 0 and edge1 <= 0 and edge2 <= 0
            if inside:
                offset = (y * width + x) * 3
                pixels[offset : offset + 3] = bytes(color)


def _draw_line(
    pixels: bytearray,
    width: int,
    height: int,
    start: tuple[float, float],
    end: tuple[float, float],
    color: tuple[int, int, int],
) -> None:
    x0, y0 = map(round, start)
    x1, y1 = map(round, end)
    delta_x = abs(x1 - x0)
    delta_y = -abs(y1 - y0)
    step_x = 1 if x0 < x1 else -1
    step_y = 1 if y0 < y1 else -1
    error = delta_x + delta_y
    while True:
        if 0 <= x0 < width and 0 <= y0 < height:
            offset = (y0 * width + x0) * 3
            pixels[offset : offset + 3] = bytes(color)
        if x0 == x1 and y0 == y1:
            break
        doubled = 2 * error
        if doubled >= delta_y:
            error += delta_y
            x0 += step_x
        if doubled <= delta_x:
            error += delta_x
            y0 += step_y


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )


def render_png(mesh: Mesh, destination: Path, width: int = 900, height: int = 700) -> None:
    transformed = _rotated_vertices(mesh)
    minimum_x = min(vertex[0] for vertex in transformed)
    maximum_x = max(vertex[0] for vertex in transformed)
    minimum_y = min(vertex[1] for vertex in transformed)
    maximum_y = max(vertex[1] for vertex in transformed)
    scale = min(0.76 * width / (maximum_x - minimum_x), 0.82 * height / (maximum_y - minimum_y))
    projected = [
        (
            width / 2 + (vertex[0] - (minimum_x + maximum_x) / 2) * scale,
            height / 2 - (vertex[1] - (minimum_y + maximum_y) / 2) * scale,
        )
        for vertex in transformed
    ]

    pixels = bytearray(width * height * 3)
    for y in range(height):
        shade = 248 - (12 * y // max(1, height - 1))
        row_color = bytes((shade, min(255, shade + 3), 252))
        for x in range(width):
            offset = (y * width + x) * 3
            pixels[offset : offset + 3] = row_color

    light = (-0.25, 0.55, 0.80)
    length = math.sqrt(sum(component * component for component in light))
    light = tuple(component / length for component in light)
    draw_faces = []
    for face in mesh.faces:
        a, b, c = (transformed[index] for index in face)
        ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        normal = (
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        )
        normal_length = math.sqrt(sum(component * component for component in normal))
        if normal_length == 0:
            continue
        diffuse = max(0.0, sum(normal[index] / normal_length * light[index] for index in range(3)))
        intensity = 0.34 + 0.66 * diffuse
        color = (
            round(58 * intensity),
            round(144 * intensity),
            round(201 * intensity),
        )
        depth = sum(transformed[index][2] for index in face) / 3.0
        draw_faces.append((depth, face, color))

    for _, face, color in sorted(draw_faces):
        points = tuple(projected[index] for index in face)
        _paint_triangle(pixels, width, height, points, color)
    edge_color = (25, 54, 75)
    for _, face, _ in sorted(draw_faces):
        for first, second in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            _draw_line(pixels, width, height, projected[first], projected[second], edge_color)

    scanlines = b"".join(
        b"\x00" + bytes(pixels[row * width * 3 : (row + 1) * width * 3])
        for row in range(height)
    )
    payload = (
        PNG_SIGNATURE
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + _png_chunk(b"IDAT", zlib.compress(scanlines, level=9))
        + _png_chunk(b"IEND", b"")
    )
    destination.write_bytes(payload)


def read_obj_counts(path: Path) -> tuple[int, int]:
    vertices = 0
    faces: list[tuple[int, int, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            vertices += 1
        elif line.startswith("f "):
            indices = tuple(int(field.split("/", 1)[0]) for field in line.split()[1:])
            if len(indices) != 3:
                raise ValueError(f"non-triangle OBJ face in {path}")
            faces.append(indices)
    if vertices <= 0 or not faces:
        raise ValueError(f"empty OBJ: {path}")
    if any(index < 1 or index > vertices for face in faces for index in face):
        raise ValueError(f"out-of-range OBJ index in {path}")
    return vertices, len(faces)


def verify_outputs(output: Path) -> dict[str, int]:
    low_vertices, low_faces = read_obj_counts(output / "bunny-low.obj")
    high_vertices, high_faces = read_obj_counts(output / "bunny-high.obj")
    if not LOW_BAND[0] <= low_faces <= LOW_BAND[1]:
        raise ValueError(f"low-resolution face count outside {LOW_BAND}: {low_faces}")
    if not HIGH_BAND[0] <= high_faces <= HIGH_BAND[1]:
        raise ValueError(f"high-resolution face count outside {HIGH_BAND}: {high_faces}")
    if low_faces >= high_faces:
        raise ValueError("low-resolution result must have fewer faces")
    for name in ("bunny-low.png", "bunny-high.png"):
        payload = (output / name).read_bytes()
        if not payload.startswith(PNG_SIGNATURE) or len(payload) <= 10_000:
            raise ValueError(f"invalid render: {name}")
    return {
        "low_vertices": low_vertices,
        "low_faces": low_faces,
        "high_vertices": high_vertices,
        "high_faces": high_faces,
    }


def parse_args() -> argparse.Namespace:
    project = Path(__file__).resolve().parent
    root = project.parents[2]
    archive = root / "raw/games-courses/assets/games002/assignments/bunny.tar.gz"
    bundled_fallback = project / "results" / "bunny-high.obj"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=archive if archive.is_file() else bundled_fallback,
        help=(
            "canonical bunny.tar.gz or an OBJ input; defaults to the verified raw "
            "archive when present and otherwise the bundled high-detail OBJ"
        ),
    )
    parser.add_argument("--output", type=Path, default=project / "results")
    parser.add_argument("--verify", action="store_true")
    return parser.parse_args()


def main() -> int:
    options = parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    source = read_source(options.source)
    low = vertex_cluster(source, LOW_GRID)
    high = vertex_cluster(source, HIGH_GRID)

    write_obj(low, options.output / "bunny-low.obj", f"grid={LOW_GRID}")
    write_obj(high, options.output / "bunny-high.obj", f"grid={HIGH_GRID}")
    render_png(low, options.output / "bunny-low.png")
    render_png(high, options.output / "bunny-high.png")

    summary = {
        "algorithm": "uniform vertex clustering",
        "source_vertices": len(source.vertices),
        "source_faces": len(source.faces),
        "low_grid": LOW_GRID,
        "high_grid": HIGH_GRID,
        **verify_outputs(options.output),
    }
    (options.output / "metrics.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    if options.verify:
        verify_outputs(options.output)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
