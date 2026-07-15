#!/usr/bin/env python3
"""Create the PA02 custom flattened LUT from the same deterministic formula."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

from generate_results import COURSE, ORACLE_PATH, warm_lut


def main() -> None:
    spec = importlib.util.spec_from_file_location("games104_oracles", ORACLE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {ORACLE_PATH}")
    oracles = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oracles)
    flattened = oracles.flatten_lut(warm_lut())
    pixels = np.rint(np.clip(flattened, 0.0, 1.0) * 255.0).astype(np.uint8)
    output = COURSE / "piccolo" / "pa02" / "engine" / "asset" / "texture" / "lut" / "custom_warm_lut.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, mode="RGB").save(output, format="PNG", optimize=False, compress_level=9)


if __name__ == "__main__":
    main()
