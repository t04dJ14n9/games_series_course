"""Run a deterministic stiff-oscillator comparison."""

from __future__ import annotations

import json
import numpy as np

from integrators import simulate_oscillator


def main() -> int:
    kwargs = dict(x0=1.0, v0=0.0, stiffness=2500.0, mass=1.0, dt=0.05, steps=24)
    explicit = simulate_oscillator(method="explicit", **kwargs)
    implicit = simulate_oscillator(method="backward_euler", **kwargs)
    print(json.dumps({
        "explicit_max_energy": float(np.max(explicit["energy"])),
        "implicit_final_energy": float(implicit["energy"][-1]),
        "implicit_max_position": float(np.max(np.abs(implicit["position"]))),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
