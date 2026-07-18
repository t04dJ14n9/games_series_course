"""ASTC 4x4 void-extent encoder and minimal KTX2 writer."""

from __future__ import annotations

import struct
from typing import Any

import numpy as np


_ASTC_FORMAT = "VK_FORMAT_ASTC_4x4_UNORM_BLOCK"
_ASTC_VOID_EXTENT = bytes((0xFC, 0xFD, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF))


def compress_rgba(image: np.ndarray, *, format: str = "astc_4x4") -> dict[str, Any]:
    """Encode each 4x4 tile as a standards-compliant ASTC LDR constant block.

    Constant (void-extent) blocks are a deliberately small reference encoder,
    useful for runtime fallback and validation.  Every physical block is the
    native 128-bit ASTC representation accepted directly by Vulkan.
    """

    image = np.asarray(image)
    if format != "astc_4x4":
        raise ValueError("the reference encoder supports only astc_4x4")
    if image.ndim != 3 or image.shape[2] != 4 or image.dtype != np.uint8:
        raise ValueError("image must be an HxWx4 uint8 array")
    height, width = image.shape[:2]
    blocks = bytearray()
    for y in range(0, height, 4):
        for x in range(0, width, 4):
            tile = image[y : min(y + 4, height), x : min(x + 4, width)]
            color = np.rint(np.mean(tile.astype(np.float64), axis=(0, 1))).astype(np.uint16)
            unorm16 = color * 257
            blocks.extend(_ASTC_VOID_EXTENT)
            blocks.extend(struct.pack("<4H", *(int(value) for value in unorm16)))
    return {
        "format": _ASTC_FORMAT,
        "width": width,
        "height": height,
        "block_width": 4,
        "block_height": 4,
        "blocks": bytes(blocks),
    }


def decompress_rgba(encoded: dict[str, Any]) -> np.ndarray:
    if encoded.get("format") != _ASTC_FORMAT:
        raise ValueError("not an ASTC 4x4 UNORM image")
    width, height = int(encoded["width"]), int(encoded["height"])
    blocks = memoryview(encoded["blocks"])
    expected = ((width + 3) // 4) * ((height + 3) // 4) * 16
    if len(blocks) != expected:
        raise ValueError("ASTC block payload length does not match dimensions")
    result = np.empty((height, width, 4), dtype=np.uint8)
    offset = 0
    for y in range(0, height, 4):
        for x in range(0, width, 4):
            block = blocks[offset : offset + 16]
            if bytes(block[:8]) != _ASTC_VOID_EXTENT:
                raise ValueError("reference decoder accepts only LDR void-extent blocks")
            color16 = struct.unpack("<4H", block[8:16])
            color8 = np.rint(np.asarray(color16) / 257.0).astype(np.uint8)
            result[y : min(y + 4, height), x : min(x + 4, width)] = color8
            offset += 16
    return result


def _dfd_astc_4x4() -> bytes:
    # Khronos Basic DFD: one ASTC compressed-data sample in a 4x4x1 block.
    sample = struct.pack("<HBB4BII", 0, 127, 0, 0, 0, 0, 0, 0, 0xFFFFFFFF)
    descriptor = (
        struct.pack("<I", 0)
        + struct.pack("<HH", 2, 40)
        + bytes((162, 1, 1, 0))
        + bytes((3, 3, 0, 0))
        + bytes((16, 0, 0, 0, 0, 0, 0, 0))
        + sample
    )
    return struct.pack("<I", 4 + len(descriptor)) + descriptor


def write_ktx2(encoded: dict[str, Any]) -> bytes:
    """Wrap native ASTC blocks in a single-level, non-supercompressed KTX2."""

    if encoded.get("format") != _ASTC_FORMAT:
        raise ValueError("not an ASTC 4x4 UNORM image")
    identifier = b"\xabKTX 20\xbb\r\n\x1a\n"
    payload = bytes(encoded["blocks"])
    dfd = _dfd_astc_4x4()
    dfd_offset = 104
    data_offset = (dfd_offset + len(dfd) + 15) & ~15
    header = identifier + struct.pack(
        "<9I4I2Q",
        157,  # VK_FORMAT_ASTC_4x4_UNORM_BLOCK
        1,
        int(encoded["width"]),
        int(encoded["height"]),
        0,
        0,
        1,
        1,
        0,
        dfd_offset,
        len(dfd),
        0,
        0,
        0,
        0,
    )
    level_index = struct.pack("<3Q", data_offset, len(payload), len(payload))
    padding = bytes(data_offset - (len(header) + len(level_index) + len(dfd)))
    return header + level_index + dfd + padding + payload
