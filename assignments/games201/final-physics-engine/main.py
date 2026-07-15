"""Portable verification entry point for the GAMES201 final project."""

from __future__ import annotations

import argparse
import hashlib
import json

import numpy as np

from mpm import simulate_mls_mpm


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--steps", type=int, default=36)
    args = parser.parse_args()
    result = simulate_mls_mpm(
        seed=201,
        n_particles=192 if args.verify else 512,
        steps=args.steps,
        dt=2e-4,
        grid_resolution=32,
    )
    final = result["positions"][-1]
    payload = {
        "steps": args.steps,
        "mass_drift": float(np.max(np.abs(result["total_mass"] - result["total_mass"][0]))),
        "max_volume_change": float(
            np.max(np.abs(np.linalg.det(result["deformation_gradients"]) - 1.0))
        ),
        "frame_sha256": hashlib.sha256(final.tobytes()).hexdigest(),
    }
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
