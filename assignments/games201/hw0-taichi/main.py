"""Command-line entry point for the portable HW0 replay."""

from __future__ import annotations

import argparse
import json

import numpy as np

from simulation import simulate_bouncing_particles


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=201)
    parser.add_argument("--particles", type=int, default=1024)
    parser.add_argument("--steps", type=int, default=240)
    args = parser.parse_args()
    result = simulate_bouncing_particles(
        seed=args.seed,
        n_particles=args.particles,
        steps=args.steps,
        dt=1.0 / 240.0,
    )
    summary = {
        "particles": args.particles,
        "steps": args.steps,
        "energy_drift": float(np.max(np.abs(result["kinetic_energy"] - result["kinetic_energy"][0]))),
        "mean_displacement": float(
            np.mean(np.linalg.norm(result["positions"][-1] - result["positions"][0], axis=1))
        ),
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
