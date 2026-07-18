"""Modern Taichi field/kernel implementation of the HW0 particle exercise."""

from __future__ import annotations

import argparse
import hashlib
import json

import numpy as np
import taichi as ti


N_PARTICLES = 1024
DT = 1.0 / 240.0


def _select_arch(name: str):
    if name == "cpu":
        return ti.cpu
    if name == "gpu":
        return ti.gpu
    return ti.gpu


def run(*, arch_name: str, steps: int) -> dict[str, object]:
    try:
        ti.init(arch=_select_arch(arch_name), offline_cache=False, random_seed=201)
    except Exception:
        if arch_name != "auto":
            raise
        ti.init(arch=ti.cpu, offline_cache=False, random_seed=201)

    position = ti.Vector.field(2, dtype=ti.f32, shape=N_PARTICLES)
    velocity = ti.Vector.field(2, dtype=ti.f32, shape=N_PARTICLES)
    kinetic_energy = ti.field(dtype=ti.f32, shape=N_PARTICLES)

    @ti.kernel
    def initialize():
        for i in range(N_PARTICLES):
            # Index-based initialization is bit-replayable and avoids backend-specific
            # scheduling of random-number calls.
            px = 0.04 + 0.92 * ti.cast((i * 37) % N_PARTICLES, ti.f32) / (N_PARTICLES - 1)
            py = 0.04 + 0.92 * ti.cast((i * 211) % N_PARTICLES, ti.f32) / (N_PARTICLES - 1)
            angle = 6.283185307179586 * ti.cast((i * 73) % N_PARTICLES, ti.f32) / N_PARTICLES
            speed = 0.35 + 0.8 * ti.cast((i * 29) % N_PARTICLES, ti.f32) / N_PARTICLES
            position[i] = ti.Vector([px, py])
            velocity[i] = speed * ti.Vector([ti.cos(angle), ti.sin(angle)])

    @ti.kernel
    def fixed_step():
        for i in position:
            p = position[i] + DT * velocity[i]
            v = velocity[i]
            for axis in ti.static(range(2)):
                if p[axis] < 0.0:
                    p[axis] = -p[axis]
                    v[axis] = -v[axis]
                if p[axis] > 1.0:
                    p[axis] = 2.0 - p[axis]
                    v[axis] = -v[axis]
            position[i] = p
            velocity[i] = v

    @ti.kernel
    def measure_energy():
        for i in velocity:
            # One writer per slot keeps this observable deterministic on Metal; the
            # host performs the fixed-order reduction.
            kinetic_energy[i] = 0.5 * velocity[i].dot(velocity[i])

    initialize()
    initial = position.to_numpy()
    measure_energy()
    energy0 = float(kinetic_energy.to_numpy().sum(dtype=np.float64))
    for _ in range(steps):
        fixed_step()
    measure_energy()
    final = position.to_numpy()
    return {
        "arch": str(ti.cfg.arch),
        "taichi_version": ".".join(str(part) for part in ti.__version__),
        "particles": N_PARTICLES,
        "steps": steps,
        "initial_energy": energy0,
        "final_energy": float(kinetic_energy.to_numpy().sum(dtype=np.float64)),
        "mean_displacement": float(np.mean(np.linalg.norm(final - initial, axis=1))),
        "frame_sha256": hashlib.sha256(final.tobytes()).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", choices=("auto", "gpu", "cpu"), default="auto")
    parser.add_argument("--steps", type=int, default=120)
    parser.add_argument("--headless", action="store_true", help="Retained for a uniform course CLI")
    parser.add_argument("--output")
    args = parser.parse_args()
    metrics = run(arch_name=args.arch, steps=args.steps)
    payload = json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    if args.output:
        with open(args.output, "x", encoding="utf-8") as stream:
            stream.write(payload)
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
