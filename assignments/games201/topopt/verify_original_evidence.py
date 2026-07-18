"""Validate the legacy TopOpt binary's FEM transcript and rendered PNG."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import zlib


ITERATION_PATTERN = re.compile(
    r"VERIFY iteration=(\d+) objective=([0-9eE+.-]+) "
    r"change=([0-9eE+.-]+) density_mean=([0-9eE+.-]+)"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _paeth(left: int, up: int, upper_left: int) -> int:
    estimate = left + up - upper_left
    distances = (abs(estimate - left), abs(estimate - up), abs(estimate - upper_left))
    return (left, up, upper_left)[distances.index(min(distances))]


def inspect_rgb_png(path: Path) -> tuple[int, int, int]:
    """Decode the non-interlaced RGB8 PNG emitted by the supplied stb writer."""

    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("render is not a PNG")
    cursor = 8
    compressed = bytearray()
    width = height = 0
    while cursor < len(data):
        length = struct.unpack(">I", data[cursor : cursor + 4])[0]
        kind = data[cursor + 4 : cursor + 8]
        payload = data[cursor + 8 : cursor + 8 + length]
        cursor += 12 + length
        if kind == b"IHDR":
            width, height, depth, color, compression, filtering, interlace = struct.unpack(
                ">IIBBBBB", payload
            )
            if (depth, color, compression, filtering, interlace) != (8, 2, 0, 0, 0):
                raise ValueError("expected a non-interlaced RGB8 PNG")
        elif kind == b"IDAT":
            compressed.extend(payload)
        elif kind == b"IEND":
            break
    if width <= 0 or height <= 0:
        raise ValueError("PNG has no valid dimensions")
    raw = zlib.decompress(bytes(compressed))
    stride, bytes_per_pixel = width * 3, 3
    if len(raw) != height * (stride + 1):
        raise ValueError("unexpected PNG scanline size")
    previous = bytearray(stride)
    unique: set[bytes] = set()
    cursor = 0
    for _ in range(height):
        filter_type = raw[cursor]
        encoded = raw[cursor + 1 : cursor + stride + 1]
        cursor += stride + 1
        decoded = bytearray(stride)
        for index, value in enumerate(encoded):
            left = decoded[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            up = previous[index]
            upper_left = previous[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            if filter_type == 0:
                prediction = 0
            elif filter_type == 1:
                prediction = left
            elif filter_type == 2:
                prediction = up
            elif filter_type == 3:
                prediction = (left + up) // 2
            elif filter_type == 4:
                prediction = _paeth(left, up, upper_left)
            else:
                raise ValueError(f"unsupported PNG filter {filter_type}")
            decoded[index] = (value + prediction) & 0xFF
        unique.update(bytes(decoded[index : index + 3]) for index in range(0, stride, 3))
        previous = decoded
    return width, height, len(unique)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--build-log", type=Path, required=True)
    parser.add_argument("--runtime-log", type=Path, required=True)
    parser.add_argument("--render", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--iterations", type=int, required=True)
    args = parser.parse_args()

    file_description = subprocess.run(
        ["file", str(args.binary)], capture_output=True, text=True, check=True
    ).stdout.strip()
    if "Mach-O 64-bit executable x86_64" not in file_description:
        raise RuntimeError(f"unexpected binary architecture: {file_description}")
    # `file` prefixes its description with the input path. Evidence checked into
    # a public repository must be host-independent and must not disclose the
    # builder's absolute workspace path.
    portable_file_description = file_description.split(": ", 1)[-1]
    runtime_text = args.runtime_log.read_text(encoding="utf-8")
    matches = ITERATION_PATTERN.findall(runtime_text)
    if [int(item[0]) for item in matches] != list(range(1, args.iterations + 1)):
        raise RuntimeError(f"missing ordered verification iterations: {matches}")
    objectives = [float(item[1]) for item in matches]
    changes = [float(item[2]) for item in matches]
    volumes = [float(item[3]) for item in matches]
    if not all(math.isfinite(value) and value > 0.0 for value in objectives):
        raise RuntimeError("objective history is not positive and finite")
    if objectives[-1] >= objectives[0]:
        raise RuntimeError("original FEM compliance did not improve")
    if abs(volumes[-1] - 0.4) >= 2e-8:
        raise RuntimeError("original OC update did not preserve target volume")
    convergence_count = runtime_text.count("CG converged in")
    if convergence_count < args.iterations:
        raise RuntimeError("not every original FEM iteration produced a converged CG solve")
    if "VERIFY_RESULT" not in runtime_text or "exit_status: 0" not in runtime_text:
        raise RuntimeError("runtime transcript lacks a successful result marker")
    width, height, unique_colors = inspect_rgb_png(args.render)
    if width < 128 or height < 128 or unique_colors < 8:
        raise RuntimeError("original render is empty or insufficiently resolved")

    payload = {
        "binary_file_description": portable_file_description,
        "binary_sha256": _sha256(args.binary),
        "build_log_sha256": _sha256(args.build_log),
        "cg_convergence_count": convergence_count,
        "execution": "arch -x86_64",
        "final_change": changes[-1],
        "final_objective": objectives[-1],
        "final_volume_fraction": volumes[-1],
        "initial_objective": objectives[0],
        "iterations_completed": len(matches),
        "render_height": height,
        "render_sha256": _sha256(args.render),
        "render_unique_colors": unique_colors,
        "render_width": width,
        "runtime_log_sha256": _sha256(args.runtime_log),
        "schema_version": 1,
        "status": "passed",
        "target_arch": "x86_64",
    }
    temporary = args.output.with_suffix(args.output.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(args.output)
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
