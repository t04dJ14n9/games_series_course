#!/usr/bin/env python3
"""Convert an uncompressed RGBA8 KTX1 cubemap to ASTC 4x4 KTX1."""

from __future__ import annotations

import argparse
from pathlib import Path
import struct
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "headless-oracles"))
from games106.compression import compress_rgba  # noqa: E402


IDENTIFIER = b"\xabKTX 11\xbb\r\n\x1a\n"


def convert(source: Path, destination: Path) -> None:
    data = source.read_bytes()
    if data[:12] != IDENTIFIER:
        raise ValueError("input is not a KTX1 file")
    fields = list(struct.unpack_from("<13I", data, 12))
    (
        endianness,
        gl_type,
        gl_type_size,
        gl_format,
        _gl_internal,
        gl_base,
        width,
        height,
        depth,
        layers,
        faces,
        levels,
        key_value_bytes,
    ) = fields
    if (endianness, gl_type, gl_type_size, gl_format, gl_base, depth, layers, faces) != (
        0x04030201,
        0x1401,
        1,
        0x1908,
        0x1908,
        0,
        0,
        6,
    ):
        raise ValueError("expected an RGBA8, non-array KTX1 cubemap")

    offset = 64 + key_value_bytes
    encoded_levels: list[list[bytes]] = []
    for level in range(levels):
        image_size = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        level_width = max(1, width >> level)
        level_height = max(1, height >> level)
        expected = level_width * level_height * 4
        if image_size != expected:
            raise ValueError(f"level {level} has {image_size} bytes, expected {expected}")
        encoded_faces = []
        for _face in range(6):
            image = np.frombuffer(data, dtype=np.uint8, count=image_size, offset=offset)
            image = image.reshape(level_height, level_width, 4)
            encoded_faces.append(compress_rgba(image)["blocks"])
            offset += (image_size + 3) & ~3
        offset = (offset + 3) & ~3
        encoded_levels.append(encoded_faces)

    # KTX1 compressed texture header. GL_COMPRESSED_RGBA_ASTC_4x4_KHR is 0x93B0.
    output = bytearray(IDENTIFIER)
    output.extend(
        struct.pack(
            "<13I",
            0x04030201,
            0,
            1,
            0,
            0x93B0,
            0x1908,
            width,
            height,
            0,
            0,
            6,
            levels,
            key_value_bytes,
        )
    )
    output.extend(data[64 : 64 + key_value_bytes])
    for encoded_faces in encoded_levels:
        image_size = len(encoded_faces[0])
        output.extend(struct.pack("<I", image_size))
        for face in encoded_faces:
            output.extend(face)
            output.extend(bytes((-len(face)) % 4))
        output.extend(bytes((-len(output)) % 4))

    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(output)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"refusing to replace existing output: {args.output}")
    convert(args.input, args.output)


if __name__ == "__main__":
    main()
