"""Run the portable Q4 topology optimizer and print verification metrics."""

from __future__ import annotations

import argparse
import json
import numpy as np

from optimizer import solve_topology


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--boundary", choices=("mbb", "cantilever", "bridge"), default="cantilever")
    parser.add_argument("--iterations", type=int, default=20)
    args = parser.parse_args()
    result = solve_topology(
        nx=24,
        ny=12,
        volume_fraction=0.4,
        penalty=3.0,
        filter_radius=1.5,
        iterations=args.iterations,
        boundary=args.boundary,
    )
    print(json.dumps({
        "boundary": args.boundary,
        "initial_compliance": float(result["objective_history"][0]),
        "final_compliance": float(result["objective_history"][-1]),
        "volume": float(np.mean(result["density"])),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
