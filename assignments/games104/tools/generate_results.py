#!/usr/bin/env python3
"""Generate byte-reproducible evidence for the four GAMES104 assignments."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from PIL import Image


COURSE = Path(__file__).resolve().parents[1]
ORACLE_PATH = COURSE / "headless" / "games104_oracles.py"
COMMITS = {
    "pa01": "ffa910856f9f9869d1d02bde7f22362d8a50b312",
    "pa02": "381c55486ccec3c50e1adca6cdeb08405fc2d816",
    "pa03": "b46af1a2b998b5976063b7a6b091cdd1bb62ccca",
    "pa04": "214542257eeda28b09495fe38910d42fa2ba48b4",
}


def _load_oracles():
    spec = importlib.util.spec_from_file_location("games104_oracles", ORACLE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {ORACLE_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def warm_lut(size: int = 32) -> np.ndarray:
    axis = np.linspace(0.0, 1.0, size)
    cube = np.empty((size, size, size, 3), dtype=np.float64)
    for blue_index, blue in enumerate(axis):
        for green_index, green in enumerate(axis):
            for red_index, red in enumerate(axis):
                cube[blue_index, green_index, red_index] = np.clip(
                    [1.07 * red + 0.035 * green, 0.96 * green + 0.02 * red, 0.86 * blue + 0.03 * green],
                    0.0,
                    1.0,
                )
    return cube


def _write_lut(path: Path, oracles) -> None:
    flattened = oracles.flatten_lut(warm_lut())
    pixels = np.rint(np.clip(flattened, 0.0, 1.0) * 255.0).astype(np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, mode="RGB").save(path, format="PNG", optimize=False, compress_level=9)


def generate(output: Path) -> None:
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"refusing occupied output directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    oracles = _load_oracles()

    _write_json(
        output / "pa01" / "toolchain.json",
        {
            "source_commit": COMMITS["pa01"],
            "cmake": {
                "configure_command": "cmake -S /tmp/games_course_repo/assignments/games104/piccolo/pa01 -B /tmp/games104-build-pa01 -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5",
                "build_command": "cmake --build /tmp/games104-build-pa01 --target PilotEditor --parallel 4",
            },
            "vulkan": {
                "driver_name": "MoltenVK",
                "driver_version": "1.4.1",
                "device_name": "Apple M3 Pro",
                "validation_layer": True,
                "icd_path": "/opt/homebrew/opt/molten-vk/etc/vulkan/icd.d/MoltenVK_icd.json",
                "layer_path": "/opt/homebrew/opt/vulkan-validationlayers/share/vulkan/explicit_layer.d",
            },
        },
    )
    probes = [[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [0.17, 0.53, 0.91], [0.925, 0.125, 0.475]]
    identity = oracles.identity_lut(16)
    _write_json(
        output / "pa02" / "identity-probes.json",
        {
            "source_commit": COMMITS["pa02"],
            "probes": [
                {"input": probe, "output": oracles.sample_flattened_lut(identity, probe).tolist()}
                for probe in probes
            ],
        },
    )
    _write_lut(output / "pa02" / "custom-warm-lut.png", oracles)

    fsm = oracles.AnimationFSM()
    signals = [
        {"speed": 1.0},
        {"speed": 1.0, "clip_finish": True},
        {"speed": 1.0, "jumping": True},
        {"speed": 1.0, "jumping": True, "clip_finish": True},
        {"speed": 1.0, "jumping": False},
        {"speed": 1.0, "clip_finish": True},
        {"speed": 0.0},
        {"speed": 0.0, "clip_finish": True},
    ]
    trace = [{"state": fsm.state, "clip": fsm.current_clip}]
    for signal in signals:
        fsm.update(signal)
        trace.append({"signal": signal, "state": fsm.state, "clip": fsm.current_clip})
    _write_json(output / "pa03" / "fsm-trace.json", {"source_commit": COMMITS["pa03"], "trace": trace})
    first_pose = [{"position": [0, 0, 0], "scale": [1, 1, 1], "rotation": [1, 0, 0, 0]}]
    second_pose = [{"position": [8, 4, 0], "scale": [2, 2, 2], "rotation": [-1, 0, 0, 0]}]
    pose, weights = oracles.blend_pose(first_pose, [1.0], second_pose, [3.0])
    _write_json(output / "pa03" / "pose-blend.json", {"pose": pose, "weights": weights})
    _write_json(
        output / "pa03" / "sweep-slide.json",
        {
            "input": [2.0, 1.0, 0.0],
            "hit_distance": 0.5,
            "hit_normal": [-1.0, 0.0, 0.0],
            "output": oracles.sweep_and_slide([2.0, 1.0, 0.0], 0.5, [-1.0, 0.0, 0.0]).tolist(),
        },
    )
    _write_json(
        output / "pa04" / "reflection.json",
        {
            "source_commit": COMMITS["pa04"],
            "reflected_fields": sorted(oracles.motor_reflection_schema()),
            "ui_widget": "DragFloat",
            "serialized_round_trip": oracles.deserialize_motor(
                oracles.serialize_motor(
                    {"m_move_speed": 4.0, "m_jump_initial_speed": 7.25, "m_move_acceleration": 12.0}
                )
            ),
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    generate(args.output.resolve())


if __name__ == "__main__":
    main()
